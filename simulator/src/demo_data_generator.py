"""
Synthetic demo data generator for testing and demonstrations.

Generates realistic-looking test data matching input CSV schemas.
"""

import random
from typing import List, Tuple, Dict
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from .logger import setup_logger

logger = setup_logger(__name__)


def generate_factual_paid_impressions(
    num_users: int,
    num_categories: int,
    num_buckets: int,
    start_date: datetime,
    bucket_duration_minutes: int = 60,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic factual_paid_impressions.csv data.
    
    Creates realistic impression distribution across users, categories, and time.
    
    Args:
        num_users: Number of ad placers
        num_categories: Number of categories
        num_buckets: Number of time buckets
        start_date: Start datetime
        bucket_duration_minutes: Duration of each bucket
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with factual paid impressions data
    """
    logger.info(f"Generating factual paid impressions: {num_users} users, {num_categories} categories, {num_buckets} buckets")
    
    random.seed(seed)
    np.random.seed(seed)
    
    # Generate user IDs
    user_ids = [f"user_{i:03d}" for i in range(1, num_users + 1)]
    
    # Generate category IDs (simulating leaf nodes in category tree)
    category_types = ["transport", "jobs", "realestate", "electronics", "clothing"]
    category_ids = []
    for i in range(num_categories):
        cat_type = category_types[i % len(category_types)]
        category_ids.append(f"cat_{cat_type}_{i:02d}")
    
    # Generate time buckets
    time_buckets = []
    current_time = pd.Timestamp(start_date)
    for _ in range(num_buckets):
        time_buckets.append(current_time)
        current_time += timedelta(minutes=bucket_duration_minutes)
    
    # Generate rows with realistic distribution
    rows = []
    
    # Each user has varying activity across categories and time
    for user_id in user_ids:
        # User "popularity" factor (some users are more active)
        user_activity = random.uniform(0.3, 1.5)
        
        # Each user is active in a subset of categories
        num_active_categories = random.randint(1, min(5, num_categories))
        active_categories = random.sample(category_ids, num_active_categories)
        
        for category_id in active_categories:
            # Category "popularity" factor
            category_activity = random.uniform(0.5, 2.0)
            
            # Determine price for this category
            if "transport" in category_id or "realestate" in category_id:
                price_per_impression = random.uniform(0.80, 1.50)  # Higher price categories
            elif "jobs" in category_id:
                price_per_impression = random.uniform(0.60, 1.00)
            else:
                price_per_impression = random.uniform(0.30, 0.70)  # Lower price categories
            
            # Generate activity across time buckets (not all users active in all buckets)
            active_buckets = random.sample(time_buckets, random.randint(1, len(time_buckets)))
            
            for time_bucket in active_buckets:
                # Base impressions with variation
                base_impressions = 50 * user_activity * category_activity
                
                # Add time-of-day effect (some buckets busier)
                hour = time_bucket.hour
                if 8 <= hour <= 20:  # Business hours
                    time_multiplier = random.uniform(1.0, 1.5)
                else:
                    time_multiplier = random.uniform(0.5, 1.0)
                
                # Final impression count (integer)
                impressions = int(base_impressions * time_multiplier * random.uniform(0.7, 1.3))
                
                # Skip if impressions too low
                if impressions < 10:
                    continue
                
                # Calculate spend
                spend = round(impressions * price_per_impression, 2)
                
                rows.append({
                    "time_bucket": time_bucket,
                    "category_id": category_id,
                    "user_id": user_id,
                    "paid_impressions": impressions,
                    "spend": spend,
                })
    
    # Create DataFrame
    df = pd.DataFrame(rows)
    
    # Sort for determinism
    df = df.sort_values(by=["time_bucket", "category_id", "user_id"]).reset_index(drop=True)
    
    logger.info(f"✓ Generated {len(df)} impression records")
    
    return df


def generate_ad_placer_budgets(
    user_ids: List[str],
    factual_spend_by_user: Dict[str, float] = None,
    budget_multiplier: float = 1.5,
    budget_range: Tuple[float, float] = (100.0, 2000.0),
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic ad_placer_budgets.csv data.
    
    Creates varied budget distribution across users, ensuring sufficient
    budget to allocate all factual impressions.
    
    Args:
        user_ids: List of user IDs
        factual_spend_by_user: Dict of factual spend per user (for budget sizing)
        budget_multiplier: Multiplier on factual spend for budget (default 1.5 = 150%)
        budget_range: Min and max budget values
        seed: Random seed for reproducibility
        
    Returns:
        DataFrame with ad placer budgets
    """
    logger.info(f"Generating ad placer budgets for {len(user_ids)} users")
    
    random.seed(seed)
    np.random.seed(seed)
    
    rows = []
    for user_id in user_ids:
        # If we have factual spend data, use it to size budgets appropriately
        if factual_spend_by_user and user_id in factual_spend_by_user:
            factual_spend = factual_spend_by_user[user_id]
            # Budget should be at least factual spend * multiplier
            base_budget = factual_spend * budget_multiplier
            # Add some random variation
            budget = base_budget * random.uniform(0.9, 1.2)
        else:
            # Fallback to random budget in range
            budget_mean = (budget_range[0] + budget_range[1]) / 2
            budget = np.random.lognormal(
                mean=np.log(budget_mean),
                sigma=0.5,
            )
        
        # Clamp to range
        budget = max(budget_range[0], min(budget_range[1], budget))
        
        # Round to 2 decimal places
        budget = round(budget, 2)
        
        # Randomly assign plan_reached (80% reached, 20% not reached)
        plan_reached = random.random() < 0.8
        
        rows.append({
            "user_id": user_id,
            "budget_planned": budget,
            "budget_spent_start": 0.0,  # Starting fresh
            "plan_reached": plan_reached,  # Whether user reached their impression plan
        })
    
    # Create DataFrame
    df = pd.DataFrame(rows)
    
    # Sort for determinism
    df = df.sort_values(by=["user_id"]).reset_index(drop=True)
    
    total_budget = df["budget_planned"].sum()
    logger.info(f"✓ Generated budgets (range: ${df['budget_planned'].min():.2f} - ${df['budget_planned'].max():.2f}, total: ${total_budget:.2f})")
    
    return df


def generate_time_bucket_config(
    start_date: datetime,
    end_date: datetime,
    bucket_duration_minutes: int = 60,
) -> Dict:
    """
    Generate synthetic time_bucket_config data.
    
    Args:
        start_date: Simulation start datetime
        end_date: Simulation end datetime
        bucket_duration_minutes: Duration of each bucket in minutes
        
    Returns:
        Dict with time bucket configuration
    """
    logger.info(f"Generating time bucket config: {start_date} to {end_date}")
    
    config = {
        "simulation_start": start_date.isoformat(),
        "simulation_end": end_date.isoformat(),
        "bucket_duration_minutes": bucket_duration_minutes,
    }
    
    # Calculate number of buckets
    duration = end_date - start_date
    num_buckets = int(duration.total_seconds() / 60 / bucket_duration_minutes)
    
    logger.info(f"✓ Generated config ({num_buckets} buckets, {bucket_duration_minutes} min each)")
    
    return config


def generate_category_metadata(
    category_ids: List[str],
) -> Dict:
    """
    Generate synthetic category_metadata data.
    
    Args:
        category_ids: List of category IDs
        
    Returns:
        Dict with category metadata
    """
    logger.info(f"Generating category metadata for {len(category_ids)} categories")
    
    metadata = {}
    for category_id in category_ids:
        # Extract category type from ID
        if "transport" in category_id:
            name = f"Transport Category {category_id.split('_')[-1]}"
        elif "jobs" in category_id:
            name = f"Jobs Category {category_id.split('_')[-1]}"
        elif "realestate" in category_id:
            name = f"Real Estate Category {category_id.split('_')[-1]}"
        elif "electronics" in category_id:
            name = f"Electronics Category {category_id.split('_')[-1]}"
        elif "clothing" in category_id:
            name = f"Clothing Category {category_id.split('_')[-1]}"
        else:
            name = f"Category {category_id}"
        
        metadata[category_id] = {
            "name": name,
            "description": f"Demo category for testing"
        }
    
    logger.info(f"✓ Generated metadata for {len(metadata)} categories")
    
    return metadata


def generate_full_demo_dataset(
    output_dir: str,
    num_users: int = 20,
    num_categories: int = 5,
    num_buckets: int = 24,
    start_date: str = "2025-01-06T00:00:00Z",
    bucket_duration_minutes: int = 60,
    budget_range: Tuple[float, float] = (100.0, 1000.0),
    seed: int = 42,
) -> Dict[str, str]:
    """
    Generate full demo dataset with all 4 input CSV files.
    
    Args:
        output_dir: Directory to write CSV files
        num_users: Number of ad placers
        num_categories: Number of categories
        num_buckets: Number of time buckets
        start_date: Start datetime (ISO format)
        bucket_duration_minutes: Duration of each bucket
        budget_range: Budget range (min, max)
        seed: Random seed for reproducibility
        
    Returns:
        Dict mapping file name to file path
    """
    import os
    
    logger.info("=" * 70)
    logger.info("GENERATING FULL DEMO DATASET")
    logger.info("=" * 70)
    logger.info(f"Configuration:")
    logger.info(f"  Users: {num_users}")
    logger.info(f"  Categories: {num_categories}")
    logger.info(f"  Time buckets: {num_buckets}")
    logger.info(f"  Start date: {start_date}")
    logger.info(f"  Bucket duration: {bucket_duration_minutes} minutes")
    logger.info(f"  Budget range: ${budget_range[0]:.2f} - ${budget_range[1]:.2f}")
    logger.info(f"  Random seed: {seed}")
    logger.info("")
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Parse start date
    start_dt = pd.Timestamp(start_date)
    end_dt = start_dt + timedelta(minutes=bucket_duration_minutes * num_buckets)
    
    # Generate factual paid impressions
    logger.info("Step 1: Generating factual_paid_impressions.csv...")
    factual_df = generate_factual_paid_impressions(
        num_users=num_users,
        num_categories=num_categories,
        num_buckets=num_buckets,
        start_date=start_dt,
        bucket_duration_minutes=bucket_duration_minutes,
        seed=seed,
    )
    factual_path = os.path.join(output_dir, "factual_paid_impressions.csv")
    factual_df.to_csv(factual_path, index=False, encoding="utf-8")
    logger.info(f"  ✓ Wrote {factual_path}")
    logger.info("")
    
    # Extract user IDs from factual data
    user_ids = sorted(factual_df["user_id"].unique())
    
    # Calculate factual spend per user to size budgets appropriately
    factual_spend_by_user = factual_df.groupby("user_id")["spend"].sum().to_dict()
    total_factual_spend = sum(factual_spend_by_user.values())
    logger.info(f"  Total factual spend: ${total_factual_spend:.2f}")
    
    # Generate ad placer budgets
    logger.info("Step 2: Generating ad_placer_budgets.csv...")
    budgets_df = generate_ad_placer_budgets(
        user_ids=user_ids,
        factual_spend_by_user=factual_spend_by_user,
        budget_multiplier=2.5,  # 250% of factual spend to ensure sufficient capacity
        budget_range=budget_range,
        seed=seed,
    )
    budgets_path = os.path.join(output_dir, "ad_placer_budgets.csv")
    budgets_df.to_csv(budgets_path, index=False, encoding="utf-8")
    logger.info(f"  ✓ Wrote {budgets_path}")
    logger.info("")
    
    # Generate time bucket config
    logger.info("Step 3: Generating time_bucket_config (dict)...")
    time_config = generate_time_bucket_config(
        start_date=start_dt,
        end_date=end_dt,
        bucket_duration_minutes=bucket_duration_minutes,
    )
    logger.info(f"  ✓ Config ready (not written to file)")
    logger.info("")
    
    # Extract category IDs from factual data
    category_ids = sorted(factual_df["category_id"].unique())
    
    # Generate category metadata
    logger.info("Step 4: Generating category_metadata (dict)...")
    category_metadata = generate_category_metadata(category_ids=category_ids)
    logger.info(f"  ✓ Metadata ready (not written to file)")
    logger.info("")
    
    logger.info("=" * 70)
    logger.info("DEMO DATASET GENERATION COMPLETE")
    logger.info("=" * 70)
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Files generated:")
    logger.info(f"  - factual_paid_impressions.csv ({len(factual_df)} rows)")
    logger.info(f"  - ad_placer_budgets.csv ({len(budgets_df)} rows)")
    logger.info(f"Configs prepared:")
    logger.info(f"  - time_bucket_config (dict)")
    logger.info(f"  - category_metadata (dict)")
    logger.info("=" * 70)
    
    return {
        "factual_paid_impressions": factual_path,
        "ad_placer_budgets": budgets_path,
        "time_bucket_config": time_config,
        "category_metadata": category_metadata,
    }

