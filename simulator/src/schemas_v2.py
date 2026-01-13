"""
Schema definitions for Campaign-Level Auction Simulator V2.

This module defines input/output schemas for impression-level data processing.
Version 2 introduces:
- Impression-level granularity (each row = 1 impression)
- Campaign-level tracking (campaign_id)
- Country segmentation (country_id)
- Dynamic PPV handling (ppv_label)
- Multi-feed support (feed_id)
"""

from dataclasses import dataclass
from typing import List, Dict, Any


@dataclass
class InputSchema:
    """Schema definition for input CSV files."""
    name: str
    required_columns: List[str]
    column_types: Dict[str, str]
    optional_columns: List[str]


# ============================================================================
# INPUT SCHEMAS
# ============================================================================

# Schema 1: Factual Paid Impressions (IMPRESSION-LEVEL)
# Each row = 1 impression (not aggregated!)
FACTUAL_IMPRESSIONS_V2_SCHEMA = InputSchema(
    name="factual_paid_impressions.csv",
    required_columns=[
        "campaign_id",      # NEW: Unique campaign identifier
        "ad_id",           # Ad identifier
        "user_id",         # Ad placer user ID
        "category_id",     # Category identifier
        "country_id",      # NEW: Country identifier (12, 13)
        "feed_id",         # NEW: Feed identifier (6500)
        "hour",            # Hour when impression received
        "ppv_label",       # NEW: 'ppv' or 'default'
    ],
    column_types={
        "campaign_id": "string",
        "ad_id": "integer",
        "user_id": "integer",
        "category_id": "integer",
        "country_id": "integer",
        "feed_id": "integer",
        "hour": "datetime",
        "ppv_label": "string",
    },
    optional_columns=[]
)

# Schema 2: Campaign Budgets (CAMPAIGN-LEVEL)
# Renamed from ad_placer_budgets.csv
CAMPAIGN_BUDGETS_SCHEMA = InputSchema(
    name="campaign_budgets.csv",
    required_columns=[
        "campaign_id",      # NEW: Unique campaign identifier
        "ad_id",           # NEW: Ad identifier
        "user_id",         # NEW: Ad placer user ID
        "operationdate",   # Operation date
        "end_day",         # NEW: Predicted campaign end time (YYYY-MM-DD HH:MM:SS)
        "price_per_day",   # Budget for this campaign
        "spending",        # Actual amount spent
    ],
    column_types={
        "campaign_id": "string",
        "ad_id": "integer",
        "user_id": "integer",
        "operationdate": "date",
        "end_day": "datetime",
        "price_per_day": "decimal",
        "spending": "decimal",
    },
    optional_columns=[]
)

# Schema 3: Time Bucket Config (unchanged from V1)
TIME_BUCKET_CONFIG_SCHEMA = InputSchema(
    name="time_bucket_config.csv",
    required_columns=[
        "simulation_start",
        "simulation_end",
        "bucket_duration_minutes",
    ],
    column_types={
        "simulation_start": "datetime",
        "simulation_end": "datetime",
        "bucket_duration_minutes": "integer",
    },
    optional_columns=[]
)

# Schema 4: Category Metadata (unchanged from V1)
CATEGORY_METADATA_SCHEMA = InputSchema(
    name="category_metadata.csv",
    required_columns=[
        "category_id",
        "category_name",
    ],
    column_types={
        "category_id": "string",
        "category_name": "string",
    },
    optional_columns=[]
)


# ============================================================================
# OUTPUT SCHEMAS
# ============================================================================

# Output Schema 1: Comparison Per User (UPDATED)
COMPARISON_PER_USER_OUTPUT_SCHEMA = {
    "user_id": "string",
    "country_id": "integer",           # NEW
    "variant": "string",               # NEW: 'default' or 'cap2'
    "factual_campaigns": "integer",    # NEW: count of campaigns
    "simulated_campaigns": "integer",  # NEW: count of campaigns
    "factual_impressions": "integer",
    "simulated_impressions": "integer",
    "delta_impressions": "integer",
    "factual_spend": "decimal",
    "simulated_spend": "decimal",
    "delta_spend": "decimal",
    "budget_utilization_factual": "float",
    "budget_utilization_simulated": "float",
}

# Output Schema 2: Comparison Per Ad (NEW!)
COMPARISON_PER_AD_OUTPUT_SCHEMA = {
    "ad_id": "integer",
    "user_id": "integer",
    "country_id": "integer",
    "variant": "string",
    "factual_campaigns": "integer",    # Count of campaigns for this ad
    "simulated_campaigns": "integer",  # Count of campaigns for this ad
    "factual_impressions": "integer",
    "simulated_impressions": "integer",
    "delta_impressions": "integer",
    "factual_spend": "decimal",
    "simulated_spend": "decimal",
    "delta_spend": "decimal",
}

# Output Schema 3: Supply Conservation (UPDATED)
SUPPLY_CONSERVATION_OUTPUT_SCHEMA = {
    "hour": "datetime",
    "category_id": "string",
    "country_id": "integer",          # NEW
    "variant": "string",              # NEW
    "factual_supply": "integer",
    "simulated_supply": "integer",
    "delta": "integer",
    "conservation_rate": "float",
}

# Output Schema 4: Aggregate Metrics (UPDATED)
AGGREGATE_METRICS_OUTPUT_SCHEMA = {
    "country_id": "integer",          # NEW
    "variant": "string",              # NEW
    "total_impressions_factual": "integer",
    "total_impressions_simulated": "integer",
    "total_spend_factual": "decimal",
    "total_spend_simulated": "decimal",
    "avg_budget_utilization_factual": "float",
    "avg_budget_utilization_simulated": "float",
    "campaigns_count": "integer",     # NEW
    "active_users_count": "integer",
    "gini_coefficient": "float",
}

# Output Schema 5: Budget Validation (UPDATED - campaign-level)
BUDGET_VALIDATION_OUTPUT_SCHEMA = {
    "campaign_id": "string",          # NEW: was user_id
    "ad_id": "integer",               # NEW
    "user_id": "integer",
    "country_id": "integer",          # NEW
    "variant": "string",              # NEW
    "budget_planned": "decimal",
    "budget_spent_simulated": "decimal",
    "budget_remaining": "decimal",
    "utilization": "float",
    "violated": "boolean",
}


# ============================================================================
# VALIDATION HELPERS
# ============================================================================

def get_v2_input_schemas() -> Dict[str, InputSchema]:
    """Get all V2 input schemas."""
    return {
        "factual_impressions": FACTUAL_IMPRESSIONS_V2_SCHEMA,
        "campaign_budgets": CAMPAIGN_BUDGETS_SCHEMA,
        "time_bucket_config": TIME_BUCKET_CONFIG_SCHEMA,
        "category_metadata": CATEGORY_METADATA_SCHEMA,
    }


def get_v2_output_schemas() -> Dict[str, Dict[str, str]]:
    """Get all V2 output schemas."""
    return {
        "comparison_per_user": COMPARISON_PER_USER_OUTPUT_SCHEMA,
        "comparison_per_ad": COMPARISON_PER_AD_OUTPUT_SCHEMA,
        "supply_conservation": SUPPLY_CONSERVATION_OUTPUT_SCHEMA,
        "aggregate_metrics": AGGREGATE_METRICS_OUTPUT_SCHEMA,
        "budget_validation": BUDGET_VALIDATION_OUTPUT_SCHEMA,
    }


def validate_ppv_label(value: str) -> bool:
    """Validate ppv_label is either 'ppv' or 'default'."""
    return value in ("ppv", "default")


def validate_variant(value: str) -> bool:
    """Validate variant is either 'default' or 'cap2'."""
    return value in ("default", "cap2")


def validate_country_id(value: int) -> bool:
    """Validate country_id is in expected range."""
    return value in (12, 13)  # Current countries


# ============================================================================
# MIGRATION NOTES
# ============================================================================

"""
CHANGES FROM V1 (Lite MVP) TO V2 (Campaign-Level):

INPUT CHANGES:
--------------
1. factual_paid_impressions.csv:
   - WAS: Aggregated (time_bucket, category_id, user_id, paid_impressions, spend)
   - NOW: Impression-level (campaign_id, ad_id, user_id, category_id, country_id, 
          feed_id, hour, ppv_label)
   - KEY: Each row = 1 impression!

2. ad_placer_budgets.csv → campaign_budgets.csv:
   - ADDED: campaign_id, ad_id, end_day
   - REMOVED: budget_spent_start, plan_reached
   - KEY: Budget per campaign (not per user)

OUTPUT CHANGES:
---------------
1. comparison_per_user.csv:
   - ADDED: country_id, variant, factual_campaigns, simulated_campaigns

2. comparison_per_ad.csv:
   - COMPLETELY NEW! Ad-level aggregation

3. supply_conservation.csv:
   - ADDED: country_id, variant
   - CHANGED: hour (not time_bucket)

4. aggregate_metrics.csv:
   - ADDED: country_id, variant, campaigns_count

5. budget_validation.csv:
   - CHANGED: campaign_id (was user_id)
   - ADDED: ad_id, country_id, variant

FILE STRUCTURE:
---------------
V1: 4 files total
V2: 20 files (2 countries × 2 variants × 5 reports)
"""

