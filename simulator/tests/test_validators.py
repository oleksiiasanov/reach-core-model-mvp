"""
Tests for validation functions.
"""

import pytest
import pandas as pd
from pathlib import Path

from src.errors import ValidationError
from src.schemas import FACTUAL_IMPRESSIONS_SCHEMA, TIME_BUCKET_CONFIG_SCHEMA
from src.validators import (
    validate_file_exists,
    validate_schema,
    validate_no_missing_required,
    validate_datetime_format,
    validate_single_row,
)


class TestValidateFileExists:
    """Test file existence validation."""

    def test_valid_file_exists(self, tmp_path):
        """Test validation passes for existing file."""
        test_file = tmp_path / "test.csv"
        test_file.write_text("test")
        
        # Should not raise
        validate_file_exists(str(test_file))

    def test_missing_file_raises_error(self):
        """Test validation fails for missing file."""
        with pytest.raises(ValidationError, match="File not found"):
            validate_file_exists("nonexistent_file.csv")

    def test_directory_raises_error(self, tmp_path):
        """Test validation fails for directory instead of file."""
        with pytest.raises(ValidationError, match="not a file"):
            validate_file_exists(str(tmp_path))


class TestValidateSchema:
    """Test schema validation."""

    def test_valid_schema(self):
        """Test validation passes for correct schema."""
        df = pd.DataFrame({
            "time_bucket": pd.to_datetime(["2025-01-06T10:00:00Z"]),
            "category_id": ["transport.used_cars.bmw"],
            "user_id": ["user_001"],
            "ad_id": ["ad_101"],
            "impressions": [100],
            "spend": [50.0],
            "ppv_flag": [True],
        })
        
        # Should not raise
        validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, "test.csv")

    def test_missing_required_column_raises_error(self):
        """Test validation fails for missing required column."""
        df = pd.DataFrame({
            "time_bucket": pd.to_datetime(["2025-01-06T10:00:00Z"]),
            "category_id": ["transport.used_cars.bmw"],
            # Missing: user_id, ad_id, impressions, spend, ppv_flag
        })
        
        with pytest.raises(ValidationError, match="missing required columns"):
            validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, "test.csv")

    def test_wrong_type_raises_error(self):
        """Test validation fails for wrong column type."""
        df = pd.DataFrame({
            "time_bucket": pd.to_datetime(["2025-01-06T10:00:00Z"]),
            "category_id": ["transport.used_cars.bmw"],
            "user_id": ["user_001"],
            "ad_id": ["ad_101"],
            "impressions": ["not_a_number"],  # Should be integer
            "spend": [50.0],
            "ppv_flag": [True],
        })
        
        with pytest.raises(ValidationError, match="expected type integer"):
            validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, "test.csv")


class TestValidateNoMissingRequired:
    """Test missing value validation."""

    def test_no_missing_values(self):
        """Test validation passes when no missing values."""
        df = pd.DataFrame({
            "user_id": ["user_001", "user_002"],
            "value": [100, 200],
        })
        
        # Should not raise
        validate_no_missing_required(df, ["user_id", "value"], "test.csv")

    def test_missing_values_raises_error(self):
        """Test validation fails when required column has missing values."""
        df = pd.DataFrame({
            "user_id": ["user_001", None, "user_003"],
            "value": [100, 200, 300],
        })
        
        with pytest.raises(ValidationError, match="missing values in required column"):
            validate_no_missing_required(df, ["user_id"], "test.csv")

    def test_all_missing_values_raises_error(self):
        """Test validation fails when all values missing."""
        df = pd.DataFrame({
            "user_id": [None, None, None],
        })
        
        with pytest.raises(ValidationError, match="3 missing values"):
            validate_no_missing_required(df, ["user_id"], "test.csv")


class TestValidateDatetimeFormat:
    """Test datetime format validation."""

    def test_valid_datetime(self):
        """Test validation passes for valid datetime."""
        series = pd.to_datetime(["2025-01-06T10:00:00Z", "2025-01-06T11:00:00Z"])
        
        # Should not raise
        validate_datetime_format(series, "time_bucket", "test.csv")

    def test_invalid_datetime_type_raises_error(self):
        """Test validation fails for non-datetime type."""
        series = pd.Series(["not_a_datetime", "also_not_datetime"])
        
        with pytest.raises(ValidationError, match="datetime validation failed"):
            validate_datetime_format(series, "time_bucket", "test.csv")

    def test_nat_values_raise_error(self):
        """Test validation fails for NaT (Not a Time) values."""
        series = pd.Series([pd.Timestamp("2025-01-06T10:00:00Z"), pd.NaT])
        
        with pytest.raises(ValidationError, match="invalid datetime values"):
            validate_datetime_format(series, "time_bucket", "test.csv")


class TestValidateSingleRow:
    """Test single-row validation."""

    def test_single_row_passes(self):
        """Test validation passes for exactly one row."""
        df = pd.DataFrame({"col": [1]})
        
        # Should not raise
        validate_single_row(df, "test.csv")

    def test_empty_dataframe_raises_error(self):
        """Test validation fails for empty DataFrame."""
        df = pd.DataFrame()
        
        with pytest.raises(ValidationError, match="found 0 rows"):
            validate_single_row(df, "test.csv")

    def test_multiple_rows_raise_error(self):
        """Test validation fails for multiple rows."""
        df = pd.DataFrame({"col": [1, 2, 3]})
        
        with pytest.raises(ValidationError, match="expected exactly 1 row, found 3"):
            validate_single_row(df, "test.csv")


class TestValidationErrorMessages:
    """Test that validation errors have clear, actionable messages."""

    def test_missing_columns_message_includes_column_names(self):
        """Test error message includes which columns are missing."""
        df = pd.DataFrame({"only_one_col": [1]})
        
        try:
            validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, "test.csv")
            pytest.fail("Should have raised ValidationError")
        except ValidationError as e:
            msg = str(e)
            assert "missing required columns" in msg
            assert "user_id" in msg or "ad_id" in msg  # At least one missing column mentioned

    def test_wrong_type_message_includes_expected_and_actual(self):
        """Test error message includes expected and actual types."""
        df = pd.DataFrame({
            "time_bucket": pd.to_datetime(["2025-01-06T10:00:00Z"]),
            "category_id": ["cat"],
            "user_id": ["user"],
            "ad_id": ["ad"],
            "impressions": ["string_not_int"],  # Wrong type
            "spend": [50.0],
            "ppv_flag": [True],
        })
        
        try:
            validate_schema(df, FACTUAL_IMPRESSIONS_SCHEMA, "test.csv")
            pytest.fail("Should have raised ValidationError")
        except ValidationError as e:
            msg = str(e)
            assert "impressions" in msg
            assert "integer" in msg or "int" in msg

    def test_missing_values_message_includes_count(self):
        """Test error message includes count of missing values."""
        df = pd.DataFrame({"user_id": ["user_001", None, None]})
        
        try:
            validate_no_missing_required(df, ["user_id"], "test.csv")
            pytest.fail("Should have raised ValidationError")
        except ValidationError as e:
            msg = str(e)
            assert "2 missing values" in msg
            assert "user_id" in msg

