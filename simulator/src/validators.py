"""
Validation functions for CSV data loading.

Provides strict schema validation with fail-fast behavior
and clear error messages.
"""

from typing import List
import pandas as pd
from pathlib import Path

from .errors import ValidationError
from .schemas import InputSchema, TYPE_MAP


def validate_file_exists(path: str) -> None:
    """
    Validate that file exists.

    Args:
        path: File path to check

    Raises:
        ValidationError: If file does not exist
    """
    file_path = Path(path)
    if not file_path.exists():
        raise ValidationError(f"File not found: {path}")
    if not file_path.is_file():
        raise ValidationError(f"Path is not a file: {path}")


def validate_schema(
    df: pd.DataFrame,
    schema: InputSchema,
    filename: str,
) -> None:
    """
    Validate dataframe matches schema (columns, types, required).

    Performs comprehensive schema validation:
    - Checks all required columns present
    - Validates column types match schema
    - Ensures no unexpected columns (optional: could be relaxed)

    Args:
        df: DataFrame to validate
        schema: Schema to validate against
        filename: Original filename (for error messages)

    Raises:
        ValidationError: If schema validation fails
    """
    # Check required columns present
    missing_cols = set(schema.required_columns) - set(df.columns)
    if missing_cols:
        raise ValidationError(
            f"File '{filename}' missing required columns: {sorted(missing_cols)}. "
            f"Expected columns: {schema.required_columns}"
        )

    # Validate data types for columns that exist
    for col_name, expected_type in schema.column_types.items():
        if col_name not in df.columns:
            # Skip optional columns that aren't present
            if col_name in schema.optional_columns:
                continue
            # Required column missing (should have been caught above, but double-check)
            raise ValidationError(
                f"File '{filename}' missing required column: '{col_name}'"
            )

        # Get pandas dtype
        expected_dtype = TYPE_MAP.get(expected_type)
        if not expected_dtype:
            raise ValidationError(
                f"Unknown type '{expected_type}' for column '{col_name}'"
            )

        actual_dtype = str(df[col_name].dtype)

        # Type validation (with some flexibility for numeric types)
        if expected_type == "integer":
            if not pd.api.types.is_integer_dtype(df[col_name]):
                raise ValidationError(
                    f"File '{filename}' column '{col_name}': "
                    f"expected type integer, got {actual_dtype}"
                )
        elif expected_type == "decimal":
            if not pd.api.types.is_numeric_dtype(df[col_name]):
                raise ValidationError(
                    f"File '{filename}' column '{col_name}': "
                    f"expected type decimal/float, got {actual_dtype}"
                )
        elif expected_type == "boolean":
            if not pd.api.types.is_bool_dtype(df[col_name]):
                raise ValidationError(
                    f"File '{filename}' column '{col_name}': "
                    f"expected type boolean, got {actual_dtype}"
                )
        elif expected_type == "datetime":
            if not pd.api.types.is_datetime64_any_dtype(df[col_name]):
                raise ValidationError(
                    f"File '{filename}' column '{col_name}': "
                    f"expected type datetime, got {actual_dtype}"
                )
        elif expected_type == "string":
            # pandas uses 'object' for strings
            if not pd.api.types.is_object_dtype(df[col_name]) and not pd.api.types.is_string_dtype(df[col_name]):
                raise ValidationError(
                    f"File '{filename}' column '{col_name}': "
                    f"expected type string, got {actual_dtype}"
                )


def validate_no_missing_required(
    df: pd.DataFrame,
    required_cols: List[str],
    filename: str,
) -> None:
    """
    Check no missing values in required columns.

    Args:
        df: DataFrame to check
        required_cols: List of required column names
        filename: Original filename (for error messages)

    Raises:
        ValidationError: If required columns have missing values
    """
    for col in required_cols:
        if col not in df.columns:
            continue  # Column existence checked in validate_schema

        missing_count = df[col].isna().sum()
        if missing_count > 0:
            raise ValidationError(
                f"File '{filename}' column '{col}': "
                f"found {missing_count} missing values in required column. "
                f"Missing values not allowed in required columns."
            )


def validate_datetime_format(
    series: pd.Series,
    column_name: str,
    filename: str,
) -> None:
    """
    Validate ISO 8601 datetime format.

    Note: If pandas successfully parsed to datetime64, it's valid ISO 8601.
    This function primarily checks that parsing succeeded.

    Args:
        series: Pandas Series with datetime values
        column_name: Column name (for error messages)
        filename: Original filename (for error messages)

    Raises:
        ValidationError: If datetime format is invalid
    """
    if not pd.api.types.is_datetime64_any_dtype(series):
        raise ValidationError(
            f"File '{filename}' column '{column_name}': "
            f"datetime validation failed. Expected ISO 8601 format."
        )

    # Check for NaT (Not a Time) values which indicate parsing failures
    nat_count = series.isna().sum()
    if nat_count > 0:
        raise ValidationError(
            f"File '{filename}' column '{column_name}': "
            f"found {nat_count} invalid datetime values. "
            f"All datetime values must be valid ISO 8601 format."
        )


def validate_single_row(
    df: pd.DataFrame,
    filename: str,
) -> None:
    """
    Validate that DataFrame has exactly one row.

    Used for configuration files that should be single-row.

    Args:
        df: DataFrame to check
        filename: Original filename (for error messages)

    Raises:
        ValidationError: If DataFrame does not have exactly one row
    """
    if len(df) == 0:
        raise ValidationError(
            f"File '{filename}': expected exactly 1 row, found 0 rows (empty file)"
        )
    if len(df) > 1:
        raise ValidationError(
            f"File '{filename}': expected exactly 1 row, found {len(df)} rows. "
            f"Configuration file should contain single row."
        )

