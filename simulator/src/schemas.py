"""
Schema definitions for input CSV files.

Defines the exact structure, types, and validation rules
for all input files per frozen requirements.md specification.
"""

from typing import Dict, List, Any


# Type mapping: spec type -> pandas dtype
TYPE_MAP = {
    "string": "object",  # pandas uses 'object' for strings
    "integer": "int64",
    "decimal": "float64",
    "boolean": "bool",
    "datetime": "datetime64[ns]",  # ISO 8601 datetime
}


class InputSchema:
    """Base class for input schemas."""

    def __init__(
        self,
        name: str,
        required_columns: List[str],
        column_types: Dict[str, str],
        optional_columns: List[str] = None,
    ):
        """
        Initialize schema.

        Args:
            name: Schema name (for error messages)
            required_columns: List of required column names
            column_types: Dict mapping column names to types
            optional_columns: List of optional column names
        """
        self.name = name
        self.required_columns = required_columns
        self.column_types = column_types
        self.optional_columns = optional_columns or []
        self.all_columns = required_columns + self.optional_columns


# Schema 1: Factual Paid Impressions
FACTUAL_IMPRESSIONS_SCHEMA = InputSchema(
    name="factual_paid_impressions.csv",
    required_columns=[
        "time_bucket",
        "category_id",
        "user_id",
        "paid_impressions",
    ],
    column_types={
        "time_bucket": "datetime",
        "category_id": "string",
        "user_id": "string",
        "paid_impressions": "integer",
        "spend": "decimal",
    },
    optional_columns=[
        "spend",  # Optional: auto-calculated from budgets if missing
    ],
)

# Schema 2: Ad Placer Budgets
AD_PLACER_BUDGETS_SCHEMA = InputSchema(
    name="ad_placer_budgets.csv",
    required_columns=[
        "user_id",
        "budget_planned",
    ],
    column_types={
        "user_id": "string",
        "budget_planned": "decimal",
        "budget_spent_start": "decimal",
        "plan_reached": "boolean",
    },
    optional_columns=[
        "budget_spent_start",  # Optional: defaults to 0
        "plan_reached",  # Optional: defaults to true (100% budget utilized if not specified)
    ],
)

# Schema 3: Time Bucket Configuration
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
)

# Schema 4: Category Metadata
CATEGORY_METADATA_SCHEMA = InputSchema(
    name="category_metadata.csv",
    required_columns=[
        "category_id",
    ],
    column_types={
        "category_id": "string",
        "category_name": "string",
        "parent_category": "string",
    },
    optional_columns=[
        "category_name",
        "parent_category",
    ],
)

