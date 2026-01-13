"""
CSV data loading with strict schema validation.

Loads all input CSV files, validates against frozen schemas,
and returns validated DataFrames with correct types.
"""

from typing import Dict
from pathlib import Path
import pandas as pd

from .errors import ValidationError
from .schemas import (
    FACTUAL_IMPRESSIONS_SCHEMA,
    AD_PLACER_BUDGETS_SCHEMA,
    TIME_BUCKET_CONFIG_SCHEMA,
    CATEGORY_METADATA_SCHEMA,
)
from .validators import (
    validate_file_exists,
    validate_schema,
    validate_no_missing_required,
    validate_datetime_format,
    validate_single_row,
)
from .logger import setup_logger

logger = setup_logger(__name__)


def load_factual_impressions(path: str) -> pd.DataFrame:
    """
    Load and validate factual_paid_impressions.csv.

    Args:
        path: Path to factual_paid_impressions.csv

    Returns:
        Validated DataFrame with correct types

    Raises:
        ValidationError: If file missing, invalid schema, or validation fails
    """
    filename = Path(path).name
    logger.info(f"Loading {filename}")

    # Validate file exists
    validate_file_exists(path)

    # Load CSV with UTF-8 encoding, preserve row order
    try:
        df = pd.read_csv(
            path,
            encoding="utf-8",
            # Parse datetime columns
            parse_dates=["time_bucket"],
            # Preserve row order (no sorting)
            keep_default_na=True,
        )
    except Exception as e:
        raise ValidationError(f"Failed to load '{filename}': {str(e)}")

    # Validate schema
    validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, filename)

    # Validate no missing required values
    validate_no_missing_required(
        df,
        FACTUAL_IMPRESSIONS_SCHEMA.required_columns,
        filename,
    )

    # Validate datetime format
    validate_datetime_format(df["time_bucket"], "time_bucket", filename)

    # Check if spend column is missing
    if "spend" not in df.columns:
        logger.info("⚠️  Column 'spend' not found - will be auto-calculated from budgets")
        df["spend"] = None  # Add placeholder column

    # Type enforcement
    type_dict = {
        "category_id": "object",
        "user_id": "object",
        "paid_impressions": "int64",
    }
    
    # Only convert spend if it's present and not all None
    if "spend" in df.columns and df["spend"].notna().any():
        type_dict["spend"] = "float64"

    df = df.astype(type_dict)

    logger.info(f"✓ Loaded {filename}: {len(df)} rows")
    return df


def load_ad_placer_budgets(path: str) -> pd.DataFrame:
    """
    Load and validate ad_placer_budgets.csv.

    Args:
        path: Path to ad_placer_budgets.csv

    Returns:
        Validated DataFrame with correct types

    Raises:
        ValidationError: If file missing, invalid schema, or validation fails
    """
    filename = Path(path).name
    logger.info(f"Loading {filename}")

    validate_file_exists(path)

    try:
        df = pd.read_csv(
            path,
            encoding="utf-8",
            keep_default_na=True,
        )
    except Exception as e:
        raise ValidationError(f"Failed to load '{filename}': {str(e)}")

    validate_schema(df, AD_PLACER_BUDGETS_SCHEMA, filename)
    validate_no_missing_required(
        df,
        AD_PLACER_BUDGETS_SCHEMA.required_columns,
        filename,
    )

    # Add default values for optional columns
    if "budget_spent_start" not in df.columns:
        logger.info("⚠️  Column 'budget_spent_start' not found - defaulting to 0.0")
        df["budget_spent_start"] = 0.0
    
    if "plan_reached" not in df.columns:
        logger.info("⚠️  Column 'plan_reached' not found - defaulting to True (100% budget utilized)")
        df["plan_reached"] = True

    # Type enforcement
    df = df.astype({
        "user_id": "object",
        "budget_planned": "float64",
        "budget_spent_start": "float64",
        "plan_reached": "bool",
    })

    logger.info(f"✓ Loaded {filename}: {len(df)} rows")
    return df


def load_time_bucket_config(path: str) -> Dict:
    """
    Load and validate time_bucket_config.csv (single row → dict).

    Args:
        path: Path to time_bucket_config.csv

    Returns:
        Dictionary with configuration parameters

    Raises:
        ValidationError: If file missing, invalid schema, or validation fails
    """
    filename = Path(path).name
    logger.info(f"Loading {filename}")

    validate_file_exists(path)

    try:
        df = pd.read_csv(
            path,
            encoding="utf-8",
            parse_dates=["simulation_start", "simulation_end"],
            keep_default_na=True,
        )
    except Exception as e:
        raise ValidationError(f"Failed to load '{filename}': {str(e)}")

    validate_schema(df, TIME_BUCKET_CONFIG_SCHEMA, filename)
    validate_single_row(df, filename)
    validate_no_missing_required(
        df,
        TIME_BUCKET_CONFIG_SCHEMA.required_columns,
        filename,
    )

    # Validate datetime columns
    validate_datetime_format(df["simulation_start"], "simulation_start", filename)
    validate_datetime_format(df["simulation_end"], "simulation_end", filename)

    # Convert single row to dict
    config_dict = df.iloc[0].to_dict()

    logger.info(f"✓ Loaded {filename}: {config_dict}")
    return config_dict


def load_category_metadata(path: str) -> pd.DataFrame:
    """
    Load and validate category_metadata.csv.

    Args:
        path: Path to category_metadata.csv

    Returns:
        Validated DataFrame with correct types

    Raises:
        ValidationError: If file missing, invalid schema, or validation fails
    """
    filename = Path(path).name
    logger.info(f"Loading {filename}")

    validate_file_exists(path)

    try:
        df = pd.read_csv(
            path,
            encoding="utf-8",
            keep_default_na=True,
        )
    except Exception as e:
        raise ValidationError(f"Failed to load '{filename}': {str(e)}")

    validate_schema(df, CATEGORY_METADATA_SCHEMA, filename)
    validate_no_missing_required(
        df,
        CATEGORY_METADATA_SCHEMA.required_columns,
        filename,
    )

    # Type enforcement (optional columns may not exist)
    type_map = {"category_id": "object"}
    if "category_name" in df.columns:
        type_map["category_name"] = "object"
    if "parent_category" in df.columns:
        type_map["parent_category"] = "object"

    df = df.astype(type_map)

    logger.info(f"✓ Loaded {filename}: {len(df)} rows")
    return df


def auto_calculate_spend(
    factual_df: pd.DataFrame,
    budgets_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Auto-calculate spend if not provided in factual data.
    
    Uses budget_planned and plan_reached to derive daily spend,
    then calculates price_per_impression and applies to each row.
    
    Logic:
    - If plan_reached == True: spend_daily = budget_planned (100%)
    - If plan_reached == False: spend_daily = budget_planned * 0.8 (80%)
    - price_per_impression = spend_daily / total_impressions_for_user
    - spend_per_row = impressions * price_per_impression
    
    Args:
        factual_df: Factual impressions DataFrame (may have spend=None)
        budgets_df: Budgets DataFrame with plan_reached column
        
    Returns:
        factual_df with spend column calculated
    """
    # Check if spend calculation is needed
    if "spend" in factual_df.columns and factual_df["spend"].notna().all():
        logger.info("✓ Spend already provided in data - skipping auto-calculation")
        return factual_df
    
    logger.info("🔄 Auto-calculating spend from budgets...")
    
    # Step 1: Calculate total impressions per user
    user_totals = (
        factual_df
        .groupby("user_id", sort=True)["paid_impressions"]
        .sum()
        .reset_index()
    )
    user_totals.columns = ["user_id", "total_impressions"]
    
    # Step 2: Join with budgets
    user_totals = user_totals.merge(
        budgets_df[["user_id", "budget_planned", "plan_reached"]],
        on="user_id",
        how="left",
    )
    
    # Handle missing users (shouldn't happen with valid data)
    if user_totals["budget_planned"].isna().any():
        missing_users = user_totals[user_totals["budget_planned"].isna()]["user_id"].tolist()
        logger.warning(
            f"⚠️  Users in factual data missing from budgets: {missing_users}. "
            f"These will be assigned default budget of $0."
        )
        user_totals["budget_planned"] = user_totals["budget_planned"].fillna(0.0)
        user_totals["plan_reached"] = user_totals["plan_reached"].fillna(True)
    
    # Step 3: Calculate actual daily spend based on plan_reached
    user_totals["spend_daily"] = user_totals.apply(
        lambda row: (
            float(row["budget_planned"]) if row["plan_reached"]
            else float(row["budget_planned"]) * 0.8  # 80% if plan not reached
        ),
        axis=1,
    )
    
    # Step 4: Calculate price per impression
    user_totals["price_per_impression"] = (
        user_totals["spend_daily"] / user_totals["total_impressions"]
    )
    
    # Handle division by zero (users with 0 impressions)
    user_totals["price_per_impression"] = user_totals["price_per_impression"].fillna(0.5)
    
    # Log summary
    total_spend = user_totals["spend_daily"].sum()
    total_budget = user_totals["budget_planned"].sum()
    avg_price = user_totals["price_per_impression"].mean()
    
    logger.info(f"  Total daily spend: ${total_spend:,.2f}")
    logger.info(f"  Total planned budget: ${total_budget:,.2f}")
    logger.info(f"  Overall utilization: {total_spend/total_budget*100:.1f}%")
    logger.info(f"  Average price per impression: ${avg_price:.4f}")
    
    # Step 5: Add price to factual_df
    factual_df = factual_df.merge(
        user_totals[["user_id", "price_per_impression"]],
        on="user_id",
        how="left",
    )
    
    # Step 6: Calculate spend for each row
    factual_df["spend"] = (
        factual_df["paid_impressions"] * factual_df["price_per_impression"]
    ).round(2)
    
    # Cleanup temporary column
    factual_df = factual_df.drop(columns=["price_per_impression"])
    
    logger.info(f"✓ Auto-calculated spend for {len(factual_df)} rows")
    
    return factual_df

