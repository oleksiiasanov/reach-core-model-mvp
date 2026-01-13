"""
Impression-Level Data Loader for Campaign-Level Auction Simulator V2.

This module handles efficient loading of impression-level CSV data where
each row represents a single impression (not aggregated).

Key optimizations:
- Chunked reading for large files
- Optimized dtypes (category, int8/16/32)
- Memory-efficient operations
- Strict validation
"""

import pandas as pd
from pathlib import Path
from typing import Optional, Dict
from src.schemas_v2 import (
    FACTUAL_IMPRESSIONS_V2_SCHEMA,
    validate_ppv_label,
    validate_country_id,
)
from src.validators import validate_schema, validate_no_missing_required
from src.logger import setup_logger
from src.errors import ValidationError

logger = setup_logger(__name__)


# ============================================================================
# OPTIMIZED DTYPES FOR IMPRESSION-LEVEL DATA
# ============================================================================

IMPRESSION_DTYPES = {
    "campaign_id": "category",  # String-like, many repeats
    "ad_id": "int32",           # Can be large, but not huge
    "user_id": "int32",         # Can be large, but not huge
    "category_id": "int16",     # Limited range
    "country_id": "int8",       # Only 2 countries (12, 13)
    "feed_id": "int16",         # Limited range
    "ppv_label": "category",    # Only 'ppv' or 'default'
}

# Columns that should be parsed as datetime
DATETIME_COLUMNS = ["hour"]


# ============================================================================
# DATA LOADING
# ============================================================================

def load_impression_level_data(
    path: str,
    chunk_size: Optional[int] = None,
    validate: bool = True,
) -> pd.DataFrame:
    """
    Load impression-level data from CSV.
    
    Each row = 1 impression (not aggregated!)
    
    Args:
        path: Path to factual_paid_impressions.csv
        chunk_size: Optional chunk size for large files (None = load all)
        validate: Whether to validate schema and data
        
    Returns:
        DataFrame with columns:
            - campaign_id (category)
            - ad_id (int32)
            - user_id (int32)
            - category_id (int16)
            - country_id (int8)
            - feed_id (int16)
            - hour (datetime)
            - ppv_label (category)
            
    Raises:
        ValidationError: If schema validation fails
        FileNotFoundError: If file doesn't exist
    """
    path_obj = Path(path)
    
    if not path_obj.exists():
        raise FileNotFoundError(f"Impression data file not found: {path}")
    
    logger.info(f"Loading impression-level data from {path}...")
    
    # Check file size to decide on chunking
    file_size_mb = path_obj.stat().st_size / (1024 * 1024)
    
    if chunk_size is None and file_size_mb > 100:
        logger.warning(
            f"File is {file_size_mb:.1f}MB. Consider using chunk_size for large files."
        )
    
    # Load data
    if chunk_size is not None:
        logger.info(f"Loading in chunks of {chunk_size:,} rows...")
        chunks = []
        
        for chunk in pd.read_csv(
            path,
            dtype=IMPRESSION_DTYPES,
            parse_dates=DATETIME_COLUMNS,
            chunksize=chunk_size,
            encoding="utf-8",
        ):
            chunks.append(chunk)
        
        df = pd.concat(chunks, ignore_index=True)
        logger.info(f"Loaded {len(chunks)} chunks")
    else:
        df = pd.read_csv(
            path,
            dtype=IMPRESSION_DTYPES,
            parse_dates=DATETIME_COLUMNS,
            encoding="utf-8",
        )
    
    logger.info(f"✅ Loaded {len(df):,} impressions")
    
    # Validate schema
    if validate:
        validate_impression_data(df)
    
    # Log statistics
    log_impression_statistics(df)
    
    return df


def validate_impression_data(df: pd.DataFrame) -> None:
    """
    Validate impression-level data against schema.
    
    Args:
        df: DataFrame to validate
        
    Raises:
        ValidationError: If validation fails
    """
    schema = FACTUAL_IMPRESSIONS_V2_SCHEMA
    
    # Check required columns
    missing = set(schema.required_columns) - set(df.columns)
    if missing:
        raise ValidationError(
            f"Missing required columns: {sorted(missing)}. "
            f"Found columns: {sorted(df.columns)}"
        )
    
    # Check for missing values in required columns
    validate_no_missing_required(df, schema.required_columns)
    
    # Validate ppv_label values
    invalid_ppv = df[~df["ppv_label"].isin(["ppv", "default"])]
    if len(invalid_ppv) > 0:
        unique_invalid = invalid_ppv["ppv_label"].unique()
        raise ValidationError(
            f"Invalid ppv_label values: {sorted(unique_invalid)}. "
            f"Expected: 'ppv' or 'default'"
        )
    
    # Validate country_id values
    invalid_countries = df[~df["country_id"].isin([12, 13])]
    if len(invalid_countries) > 0:
        unique_invalid = invalid_countries["country_id"].unique()
        raise ValidationError(
            f"Invalid country_id values: {sorted(unique_invalid)}. "
            f"Expected: 12 or 13"
        )
    
    # Validate hour is datetime
    if not pd.api.types.is_datetime64_any_dtype(df["hour"]):
        raise ValidationError(
            f"Column 'hour' must be datetime, got {df['hour'].dtype}"
        )
    
    logger.info("✅ Impression data validation passed")


def log_impression_statistics(df: pd.DataFrame) -> None:
    """Log statistics about loaded impression data."""
    logger.info("Impression Statistics:")
    logger.info(f"  Total impressions: {len(df):,}")
    logger.info(f"  Unique campaigns: {df['campaign_id'].nunique():,}")
    logger.info(f"  Unique ads: {df['ad_id'].nunique():,}")
    logger.info(f"  Unique users: {df['user_id'].nunique():,}")
    logger.info(f"  Unique categories: {df['category_id'].nunique():,}")
    logger.info(f"  Countries: {sorted(df['country_id'].unique())}")
    logger.info(f"  Feeds: {sorted(df['feed_id'].unique())}")
    
    # PPV breakdown
    ppv_count = len(df[df["ppv_label"] == "ppv"])
    default_count = len(df[df["ppv_label"] == "default"])
    logger.info(f"  PPV impressions: {ppv_count:,} ({ppv_count/len(df)*100:.1f}%)")
    logger.info(f"  Default impressions: {default_count:,} ({default_count/len(df)*100:.1f}%)")
    
    # Time range
    min_hour = df["hour"].min()
    max_hour = df["hour"].max()
    logger.info(f"  Time range: {min_hour} → {max_hour}")


# ============================================================================
# DATA FILTERING & AGGREGATION
# ============================================================================

def filter_impressions_by_country(
    df: pd.DataFrame,
    country_id: int,
) -> pd.DataFrame:
    """
    Filter impressions by country_id.
    
    Args:
        df: Impression DataFrame
        country_id: Country to filter (12 or 13)
        
    Returns:
        Filtered DataFrame
    """
    if country_id not in [12, 13]:
        raise ValueError(f"Invalid country_id: {country_id}. Expected 12 or 13")
    
    filtered = df[df["country_id"] == country_id].copy()
    logger.info(f"Filtered to country {country_id}: {len(filtered):,} impressions")
    
    return filtered


def filter_impressions_by_category(
    df: pd.DataFrame,
    category_id: int,
) -> pd.DataFrame:
    """
    Filter impressions by category_id.
    
    Args:
        df: Impression DataFrame
        category_id: Category to filter
        
    Returns:
        Filtered DataFrame
    """
    filtered = df[df["category_id"] == category_id].copy()
    logger.info(f"Filtered to category {category_id}: {len(filtered):,} impressions")
    
    return filtered


def extract_supply_all_impressions(
    df: pd.DataFrame,
) -> Dict[tuple, int]:
    """
    Extract supply per (hour, category_id, country_id).
    
    Supply = ALL impressions (ppv + default), not just ppv!
    
    Args:
        df: Impression DataFrame
        
    Returns:
        Dict mapping (hour, category_id, country_id) -> count
    """
    supply = (
        df
        .groupby(["hour", "category_id", "country_id"], sort=True)
        .size()
        .to_dict()
    )
    
    logger.info(f"Extracted supply for {len(supply)} hour-category-country combinations")
    
    return supply


def extract_ppv_impressions_only(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Extract only PPV impressions (for price calculation).
    
    Args:
        df: Impression DataFrame
        
    Returns:
        DataFrame with only ppv_label='ppv' rows
    """
    ppv_df = df[df["ppv_label"] == "ppv"].copy()
    logger.info(f"Extracted {len(ppv_df):,} PPV impressions (for price calculation)")
    
    return ppv_df


def get_impressions_by_campaign(
    df: pd.DataFrame,
    campaign_id: str,
) -> pd.DataFrame:
    """
    Get all impressions for a specific campaign.
    
    Args:
        df: Impression DataFrame
        campaign_id: Campaign to filter
        
    Returns:
        Filtered DataFrame
    """
    return df[df["campaign_id"] == campaign_id].copy()


def get_impressions_by_hour(
    df: pd.DataFrame,
    hour: pd.Timestamp,
) -> pd.DataFrame:
    """
    Get all impressions for a specific hour.
    
    Args:
        df: Impression DataFrame
        hour: Hour to filter
        
    Returns:
        Filtered DataFrame
    """
    return df[df["hour"] == hour].copy()


# ============================================================================
# MEMORY OPTIMIZATION
# ============================================================================

def optimize_impression_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Optimize DataFrame memory usage.
    
    Args:
        df: DataFrame to optimize
        
    Returns:
        Optimized DataFrame
    """
    original_size = df.memory_usage(deep=True).sum() / (1024 * 1024)
    
    # Convert to optimized dtypes
    df = df.astype(IMPRESSION_DTYPES)
    
    # Parse datetime if not already
    if "hour" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["hour"]):
        df["hour"] = pd.to_datetime(df["hour"])
    
    optimized_size = df.memory_usage(deep=True).sum() / (1024 * 1024)
    reduction = (1 - optimized_size / original_size) * 100
    
    logger.info(
        f"Memory optimization: {original_size:.1f}MB → {optimized_size:.1f}MB "
        f"({reduction:.1f}% reduction)"
    )
    
    return df


# ============================================================================
# VALIDATION HELPERS
# ============================================================================

def validate_impression_file_exists(path: str) -> None:
    """Validate that impression file exists."""
    if not Path(path).exists():
        raise FileNotFoundError(f"Impression file not found: {path}")


def get_impression_file_size_mb(path: str) -> float:
    """Get file size in MB."""
    return Path(path).stat().st_size / (1024 * 1024)


def estimate_memory_usage(num_impressions: int) -> float:
    """
    Estimate memory usage for given number of impressions.
    
    Args:
        num_impressions: Number of impressions
        
    Returns:
        Estimated memory in MB
    """
    # Rough estimate: ~200 bytes per impression with optimized dtypes
    bytes_per_impression = 200
    return (num_impressions * bytes_per_impression) / (1024 * 1024)

