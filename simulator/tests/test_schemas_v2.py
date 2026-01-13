"""
Tests for Campaign-Level Auction Simulator V2 Schemas.

Tests schema definitions, validation helpers, and migration logic.
"""

import pytest
from src.schemas_v2 import (
    FACTUAL_IMPRESSIONS_V2_SCHEMA,
    CAMPAIGN_BUDGETS_SCHEMA,
    TIME_BUCKET_CONFIG_SCHEMA,
    CATEGORY_METADATA_SCHEMA,
    COMPARISON_PER_USER_OUTPUT_SCHEMA,
    COMPARISON_PER_AD_OUTPUT_SCHEMA,
    SUPPLY_CONSERVATION_OUTPUT_SCHEMA,
    AGGREGATE_METRICS_OUTPUT_SCHEMA,
    BUDGET_VALIDATION_OUTPUT_SCHEMA,
    get_v2_input_schemas,
    get_v2_output_schemas,
    validate_ppv_label,
    validate_variant,
    validate_country_id,
)


# ============================================================================
# INPUT SCHEMA TESTS
# ============================================================================

class TestFactualImpressionsV2Schema:
    """Test impression-level data schema."""
    
    def test_required_columns(self):
        """Test all required columns are defined."""
        required = FACTUAL_IMPRESSIONS_V2_SCHEMA.required_columns
        
        assert "campaign_id" in required
        assert "ad_id" in required
        assert "user_id" in required
        assert "category_id" in required
        assert "country_id" in required
        assert "feed_id" in required
        assert "hour" in required
        assert "ppv_label" in required
        
        # Total: 8 required columns
        assert len(required) == 8
    
    def test_column_types(self):
        """Test column type definitions."""
        types = FACTUAL_IMPRESSIONS_V2_SCHEMA.column_types
        
        assert types["campaign_id"] == "string"
        assert types["ad_id"] == "integer"
        assert types["user_id"] == "integer"
        assert types["category_id"] == "integer"
        assert types["country_id"] == "integer"
        assert types["feed_id"] == "integer"
        assert types["hour"] == "datetime"
        assert types["ppv_label"] == "string"
    
    def test_no_optional_columns(self):
        """Test no optional columns (all required)."""
        assert len(FACTUAL_IMPRESSIONS_V2_SCHEMA.optional_columns) == 0


class TestCampaignBudgetsSchema:
    """Test campaign-level budget schema."""
    
    def test_required_columns(self):
        """Test all required columns are defined."""
        required = CAMPAIGN_BUDGETS_SCHEMA.required_columns
        
        assert "campaign_id" in required
        assert "ad_id" in required
        assert "user_id" in required
        assert "operationdate" in required
        assert "end_day" in required
        assert "price_per_day" in required
        assert "spending" in required
        
        # Total: 7 required columns
        assert len(required) == 7
    
    def test_column_types(self):
        """Test column type definitions."""
        types = CAMPAIGN_BUDGETS_SCHEMA.column_types
        
        assert types["campaign_id"] == "string"
        assert types["ad_id"] == "integer"
        assert types["user_id"] == "integer"
        assert types["operationdate"] == "date"
        assert types["end_day"] == "datetime"
        assert types["price_per_day"] == "decimal"
        assert types["spending"] == "decimal"
    
    def test_end_day_is_datetime(self):
        """Test end_day is datetime (for precise time window calculation)."""
        assert CAMPAIGN_BUDGETS_SCHEMA.column_types["end_day"] == "datetime"


class TestTimeConfigAndCategorySchemas:
    """Test unchanged schemas from V1."""
    
    def test_time_bucket_config_unchanged(self):
        """Test time bucket config schema is compatible with V1."""
        required = TIME_BUCKET_CONFIG_SCHEMA.required_columns
        
        assert "simulation_start" in required
        assert "simulation_end" in required
        assert "bucket_duration_minutes" in required
    
    def test_category_metadata_unchanged(self):
        """Test category metadata schema is compatible with V1."""
        required = CATEGORY_METADATA_SCHEMA.required_columns
        
        assert "category_id" in required
        assert "category_name" in required


# ============================================================================
# OUTPUT SCHEMA TESTS
# ============================================================================

class TestComparisonPerUserOutputSchema:
    """Test user-level aggregation output schema."""
    
    def test_has_country_and_variant(self):
        """Test schema includes country and variant dimensions."""
        schema = COMPARISON_PER_USER_OUTPUT_SCHEMA
        
        assert "country_id" in schema
        assert "variant" in schema
    
    def test_has_campaign_counts(self):
        """Test schema includes campaign counts."""
        schema = COMPARISON_PER_USER_OUTPUT_SCHEMA
        
        assert "factual_campaigns" in schema
        assert "simulated_campaigns" in schema
    
    def test_has_core_metrics(self):
        """Test schema has impressions and spend metrics."""
        schema = COMPARISON_PER_USER_OUTPUT_SCHEMA
        
        assert "factual_impressions" in schema
        assert "simulated_impressions" in schema
        assert "delta_impressions" in schema
        assert "factual_spend" in schema
        assert "simulated_spend" in schema
        assert "delta_spend" in schema


class TestComparisonPerAdOutputSchema:
    """Test ad-level aggregation output schema (NEW in V2)."""
    
    def test_ad_level_schema_exists(self):
        """Test ad-level schema is defined."""
        schema = COMPARISON_PER_AD_OUTPUT_SCHEMA
        
        assert schema is not None
        assert "ad_id" in schema
    
    def test_has_user_id(self):
        """Test schema links ad to user."""
        assert "user_id" in COMPARISON_PER_AD_OUTPUT_SCHEMA
    
    def test_has_country_and_variant(self):
        """Test schema includes segmentation dimensions."""
        schema = COMPARISON_PER_AD_OUTPUT_SCHEMA
        
        assert "country_id" in schema
        assert "variant" in schema
    
    def test_has_campaign_counts(self):
        """Test schema tracks campaigns per ad."""
        schema = COMPARISON_PER_AD_OUTPUT_SCHEMA
        
        assert "factual_campaigns" in schema
        assert "simulated_campaigns" in schema


class TestSupplyConservationOutputSchema:
    """Test supply conservation validation schema."""
    
    def test_uses_hour_not_time_bucket(self):
        """Test schema uses 'hour' (V2) not 'time_bucket' (V1)."""
        schema = SUPPLY_CONSERVATION_OUTPUT_SCHEMA
        
        assert "hour" in schema
        assert "time_bucket" not in schema
    
    def test_has_country_and_variant(self):
        """Test schema includes segmentation dimensions."""
        schema = SUPPLY_CONSERVATION_OUTPUT_SCHEMA
        
        assert "country_id" in schema
        assert "variant" in schema


class TestBudgetValidationOutputSchema:
    """Test budget validation schema."""
    
    def test_uses_campaign_id_not_user_id(self):
        """Test schema validates at campaign level (V2) not user level (V1)."""
        schema = BUDGET_VALIDATION_OUTPUT_SCHEMA
        
        assert "campaign_id" in schema
        assert "ad_id" in schema
        assert "user_id" in schema  # Still track user for reference
    
    def test_has_country_and_variant(self):
        """Test schema includes segmentation dimensions."""
        schema = BUDGET_VALIDATION_OUTPUT_SCHEMA
        
        assert "country_id" in schema
        assert "variant" in schema


# ============================================================================
# VALIDATION HELPER TESTS
# ============================================================================

class TestValidationHelpers:
    """Test validation helper functions."""
    
    def test_validate_ppv_label_valid(self):
        """Test ppv_label validation for valid values."""
        assert validate_ppv_label("ppv") is True
        assert validate_ppv_label("default") is True
    
    def test_validate_ppv_label_invalid(self):
        """Test ppv_label validation for invalid values."""
        assert validate_ppv_label("paid") is False
        assert validate_ppv_label("free") is False
        assert validate_ppv_label("PPV") is False  # Case-sensitive
        assert validate_ppv_label("") is False
    
    def test_validate_variant_valid(self):
        """Test variant validation for valid values."""
        assert validate_variant("default") is True
        assert validate_variant("cap2") is True
    
    def test_validate_variant_invalid(self):
        """Test variant validation for invalid values."""
        assert validate_variant("cap-2") is False
        assert validate_variant("nocap") is False
        assert validate_variant("") is False
    
    def test_validate_country_id_valid(self):
        """Test country_id validation for current countries."""
        assert validate_country_id(12) is True
        assert validate_country_id(13) is True
    
    def test_validate_country_id_invalid(self):
        """Test country_id validation for invalid countries."""
        assert validate_country_id(1) is False
        assert validate_country_id(99) is False
        assert validate_country_id(0) is False


# ============================================================================
# SCHEMA COLLECTION TESTS
# ============================================================================

class TestSchemaCollections:
    """Test schema collection helper functions."""
    
    def test_get_v2_input_schemas(self):
        """Test get all input schemas."""
        schemas = get_v2_input_schemas()
        
        assert "factual_impressions" in schemas
        assert "campaign_budgets" in schemas
        assert "time_bucket_config" in schemas
        assert "category_metadata" in schemas
        
        assert len(schemas) == 4
    
    def test_get_v2_output_schemas(self):
        """Test get all output schemas."""
        schemas = get_v2_output_schemas()
        
        assert "comparison_per_user" in schemas
        assert "comparison_per_ad" in schemas  # NEW!
        assert "supply_conservation" in schemas
        assert "aggregate_metrics" in schemas
        assert "budget_validation" in schemas
        
        # 5 output types (was 4 in V1)
        assert len(schemas) == 5


# ============================================================================
# MIGRATION COMPATIBILITY TESTS
# ============================================================================

class TestV1ToV2Migration:
    """Test V1 to V2 schema migration compatibility."""
    
    def test_time_bucket_config_backward_compatible(self):
        """Test time config can still be used from V1."""
        # V1 files should work without changes
        assert TIME_BUCKET_CONFIG_SCHEMA.name == "time_bucket_config.csv"
        assert len(TIME_BUCKET_CONFIG_SCHEMA.required_columns) == 3
    
    def test_category_metadata_backward_compatible(self):
        """Test category metadata can still be used from V1."""
        # V1 files should work without changes
        assert CATEGORY_METADATA_SCHEMA.name == "category_metadata.csv"
        assert len(CATEGORY_METADATA_SCHEMA.required_columns) == 2
    
    def test_impressions_schema_not_backward_compatible(self):
        """Test impressions schema has breaking changes (expected)."""
        # V2 requires impression-level data (breaking change)
        required = FACTUAL_IMPRESSIONS_V2_SCHEMA.required_columns
        
        # New required columns not in V1
        assert "campaign_id" in required
        assert "country_id" in required
        assert "feed_id" in required
        assert "ppv_label" in required
    
    def test_budgets_schema_not_backward_compatible(self):
        """Test budgets schema has breaking changes (expected)."""
        # V2 uses campaign-level budgets (breaking change)
        required = CAMPAIGN_BUDGETS_SCHEMA.required_columns
        
        # New required columns not in V1
        assert "campaign_id" in required
        assert "ad_id" in required
        assert "end_day" in required


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

class TestSchemaIntegration:
    """Test schema integration and consistency."""
    
    def test_all_schemas_have_names(self):
        """Test all input schemas have names."""
        schemas = get_v2_input_schemas()
        
        for key, schema in schemas.items():
            assert schema.name is not None
            assert schema.name.endswith(".csv")
    
    def test_output_schemas_match_variant_count(self):
        """Test output schemas support 2 variants."""
        # Each variant needs all 5 output types
        # 2 countries × 2 variants × 5 outputs = 20 files
        output_schemas = get_v2_output_schemas()
        
        assert len(output_schemas) == 5
        
        # All should have variant field
        for name, schema in output_schemas.items():
            assert "variant" in schema, f"{name} missing variant field"
    
    def test_output_schemas_match_country_count(self):
        """Test output schemas support country segmentation."""
        output_schemas = get_v2_output_schemas()
        
        # All should have country_id field
        for name, schema in output_schemas.items():
            assert "country_id" in schema, f"{name} missing country_id field"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

