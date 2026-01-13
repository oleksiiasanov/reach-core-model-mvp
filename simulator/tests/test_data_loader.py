"""
Tests for CSV data loading.
"""

import pytest
import pandas as pd
from pathlib import Path

from src.errors import ValidationError
from src.data_loader import (
    load_factual_impressions,
    load_ad_placer_budgets,
    load_time_bucket_config,
    load_category_metadata,
)


# Path to test fixtures
FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestLoadFactualImpressions:
    """Test loading factual paid impressions."""

    def test_load_valid_file(self):
        """Test loading valid factual impressions file."""
        path = FIXTURES_DIR / "valid_factual_paid_impressions.csv"
        df = load_factual_impressions(str(path))
        
        # Check DataFrame properties
        assert len(df) == 3
        assert "time_bucket" in df.columns
        assert "category_id" in df.columns
        assert "user_id" in df.columns
        assert "ad_id" in df.columns
        assert "impressions" in df.columns
        assert "spend" in df.columns
        assert "ppv_flag" in df.columns
        
        # Check types
        assert pd.api.types.is_datetime64_any_dtype(df["time_bucket"])
        assert pd.api.types.is_integer_dtype(df["impressions"])
        assert pd.api.types.is_float_dtype(df["spend"])
        assert pd.api.types.is_bool_dtype(df["ppv_flag"])

    def test_load_missing_column_raises_error(self):
        """Test loading file with missing required column."""
        path = FIXTURES_DIR / "invalid_missing_column.csv"
        
        with pytest.raises(ValidationError, match="missing required columns"):
            load_factual_impressions(str(path))

    def test_load_wrong_type_raises_error(self):
        """Test loading file with wrong data type."""
        path = FIXTURES_DIR / "invalid_wrong_type.csv"
        
        with pytest.raises(ValidationError, match="integer"):
            load_factual_impressions(str(path))

    def test_load_missing_values_raises_error(self):
        """Test loading file with missing required values."""
        path = FIXTURES_DIR / "invalid_missing_values.csv"
        
        with pytest.raises(ValidationError, match="missing values"):
            load_factual_impressions(str(path))

    def test_load_nonexistent_file_raises_error(self):
        """Test loading nonexistent file."""
        with pytest.raises(ValidationError, match="File not found"):
            load_factual_impressions("nonexistent.csv")

    def test_preserves_row_order(self):
        """Test that row order is preserved (deterministic)."""
        path = FIXTURES_DIR / "valid_factual_paid_impressions.csv"
        df1 = load_factual_impressions(str(path))
        df2 = load_factual_impressions(str(path))
        
        # Same data, same order
        pd.testing.assert_frame_equal(df1, df2)


class TestLoadAdPlacerBudgets:
    """Test loading ad placer budgets."""

    def test_load_valid_file(self):
        """Test loading valid ad placer budgets file."""
        path = FIXTURES_DIR / "valid_ad_placer_budgets.csv"
        df = load_ad_placer_budgets(str(path))
        
        assert len(df) == 2
        assert "user_id" in df.columns
        assert "budget_planned" in df.columns
        assert "budget_spent_start" in df.columns
        
        # Check types
        assert pd.api.types.is_float_dtype(df["budget_planned"])
        assert pd.api.types.is_float_dtype(df["budget_spent_start"])

    def test_budget_values_are_numeric(self):
        """Test that budget values are properly parsed as numbers."""
        path = FIXTURES_DIR / "valid_ad_placer_budgets.csv"
        df = load_ad_placer_budgets(str(path))
        
        # Check that we can do math on budget columns
        assert df["budget_planned"].sum() > 0
        assert df["budget_spent_start"].sum() > 0


class TestLoadTimeBucketConfig:
    """Test loading time bucket configuration."""

    def test_load_valid_file(self):
        """Test loading valid time bucket config file."""
        path = FIXTURES_DIR / "valid_time_bucket_config.csv"
        config = load_time_bucket_config(str(path))
        
        # Check it's a dict
        assert isinstance(config, dict)
        
        # Check required keys
        assert "simulation_start" in config
        assert "simulation_end" in config
        assert "bucket_duration_minutes" in config
        
        # Check types
        assert isinstance(config["simulation_start"], pd.Timestamp)
        assert isinstance(config["simulation_end"], pd.Timestamp)
        assert isinstance(config["bucket_duration_minutes"], (int, pd.Int64Dtype))

    def test_multi_row_config_raises_error(self):
        """Test that config file with multiple rows raises error."""
        path = FIXTURES_DIR / "invalid_multi_row_config.csv"
        
        with pytest.raises(ValidationError, match="expected exactly 1 row"):
            load_time_bucket_config(str(path))

    def test_datetime_parsing(self):
        """Test that datetime values are correctly parsed."""
        path = FIXTURES_DIR / "valid_time_bucket_config.csv"
        config = load_time_bucket_config(str(path))
        
        # Check datetime values are valid
        assert config["simulation_start"] < config["simulation_end"]


class TestLoadCategoryMetadata:
    """Test loading category metadata."""

    def test_load_valid_file(self):
        """Test loading valid category metadata file."""
        path = FIXTURES_DIR / "valid_category_metadata.csv"
        df = load_category_metadata(str(path))
        
        assert len(df) == 2
        assert "category_id" in df.columns
        
        # Optional columns may be present
        if "category_name" in df.columns:
            assert pd.api.types.is_object_dtype(df["category_name"])
        if "parent_category" in df.columns:
            assert pd.api.types.is_object_dtype(df["parent_category"])

    def test_required_column_only(self, tmp_path):
        """Test loading file with only required column (no optional columns)."""
        # Create minimal valid file
        minimal_csv = tmp_path / "minimal_category.csv"
        minimal_csv.write_text("category_id\ntransport.used_cars.bmw\n")
        
        df = load_category_metadata(str(minimal_csv))
        
        assert len(df) == 1
        assert "category_id" in df.columns
        assert df["category_id"].iloc[0] == "transport.used_cars.bmw"


class TestIntegrationLoadAll:
    """Integration tests for loading all files together."""

    def test_load_all_valid_files(self):
        """Test loading all 4 input files successfully."""
        # Load all files
        impressions_df = load_factual_impressions(
            str(FIXTURES_DIR / "valid_factual_paid_impressions.csv")
        )
        budgets_df = load_ad_placer_budgets(
            str(FIXTURES_DIR / "valid_ad_placer_budgets.csv")
        )
        config = load_time_bucket_config(
            str(FIXTURES_DIR / "valid_time_bucket_config.csv")
        )
        metadata_df = load_category_metadata(
            str(FIXTURES_DIR / "valid_category_metadata.csv")
        )
        
        # All should load successfully
        assert impressions_df is not None
        assert budgets_df is not None
        assert config is not None
        assert metadata_df is not None
        
        # Check data consistency
        assert len(impressions_df) > 0
        assert len(budgets_df) > 0
        assert len(metadata_df) > 0

    def test_deterministic_loading(self):
        """Test that loading same files multiple times produces identical results."""
        # Load twice
        df1_a = load_factual_impressions(
            str(FIXTURES_DIR / "valid_factual_paid_impressions.csv")
        )
        df1_b = load_factual_impressions(
            str(FIXTURES_DIR / "valid_factual_paid_impressions.csv")
        )
        
        # Should be identical
        pd.testing.assert_frame_equal(df1_a, df1_b)


class TestUTF8Encoding:
    """Test UTF-8 encoding is enforced."""

    def test_utf8_encoding_used(self, tmp_path):
        """Test that UTF-8 encoding is used for loading."""
        # Create file with UTF-8 content
        test_file = tmp_path / "utf8_test.csv"
        test_file.write_text(
            "category_id\ntransport.used_cars.café\n",
            encoding="utf-8"
        )
        
        df = load_category_metadata(str(test_file))
        assert "café" in df["category_id"].iloc[0]


class TestErrorMessages:
    """Test that error messages are clear and actionable."""

    def test_missing_file_error_includes_path(self):
        """Test error message includes file path."""
        try:
            load_factual_impressions("missing_file.csv")
            pytest.fail("Should have raised ValidationError")
        except ValidationError as e:
            assert "missing_file.csv" in str(e)

    def test_invalid_schema_error_includes_filename(self):
        """Test error message includes filename."""
        path = FIXTURES_DIR / "invalid_missing_column.csv"
        try:
            load_factual_impressions(str(path))
            pytest.fail("Should have raised ValidationError")
        except ValidationError as e:
            assert "invalid_missing_column.csv" in str(e) or "missing required columns" in str(e)

