"""
Tests for simulation state management.
"""

import pytest
import pandas as pd
from decimal import Decimal
from pathlib import Path

from src.sim_state import SimulationState
from src.data_loader import load_factual_impressions, load_ad_placer_budgets


# Path to test fixtures
FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestSimulationStateInit:
    """Test SimulationState initialization."""

    def test_init_creates_empty_state(self):
        """Test initialization creates empty state containers."""
        config = {"simulation_start": pd.Timestamp("2025-01-06T00:00:00Z")}
        state = SimulationState(config)
        
        assert state.config == config
        assert state.fixed_supply == {}
        assert state.price_per_impression == {}
        assert state.factual_baseline == {}
        assert state.remaining_budget == {}
        assert state.budget_spent_to_date == {}


class TestExtractFixedSupply:
    """Test fixed supply extraction."""

    def test_extract_fixed_supply_simple(self):
        """Test supply extraction with simple data."""
        # Load simple test data
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        config = {}
        state = SimulationState(config)
        state.extract_fixed_supply(df)
        
        # Check supply extracted
        assert len(state.fixed_supply) > 0
        
        # Check specific bucket-category combinations
        bucket_10 = pd.Timestamp("2025-01-06T10:00:00Z")
        bucket_11 = pd.Timestamp("2025-01-06T11:00:00Z")
        
        # cat_a at 10:00 should have 100 + 200 = 300
        assert state.fixed_supply[(bucket_10, "cat_a")] == 300
        
        # cat_b at 10:00 should have 50
        assert state.fixed_supply[(bucket_10, "cat_b")] == 50
        
        # cat_a at 11:00 should have 150
        assert state.fixed_supply[(bucket_11, "cat_a")] == 150
        
        # cat_b at 11:00 should have 100
        assert state.fixed_supply[(bucket_11, "cat_b")] == 100

    def test_extract_fixed_supply_aggregates_correctly(self):
        """Test that supply aggregation sums impressions correctly."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.extract_fixed_supply(df)
        
        # Total supply should equal total impressions from input
        total_supply = sum(state.fixed_supply.values())
        total_impressions = df["impressions"].sum()
        
        assert total_supply == total_impressions

    def test_extract_fixed_supply_deterministic(self):
        """Test that supply extraction is deterministic."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state1 = SimulationState({})
        state1.extract_fixed_supply(df)
        
        state2 = SimulationState({})
        state2.extract_fixed_supply(df)
        
        # Should produce identical results
        assert state1.fixed_supply == state2.fixed_supply
        
        # Keys should be in same order (sorted)
        assert list(state1.fixed_supply.keys()) == list(state2.fixed_supply.keys())


class TestCalculatePrices:
    """Test price calculation."""

    def test_calculate_prices_simple(self):
        """Test price calculation with simple data."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.calculate_prices(df)
        
        # Check prices calculated
        assert len(state.price_per_impression) > 0
        assert "cat_a" in state.price_per_impression
        assert "cat_b" in state.price_per_impression

    def test_calculate_prices_formula(self):
        """Test price calculation uses correct formula: spend / impressions."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.calculate_prices(df)
        
        # cat_a: 
        #   10:00 - 100 impr @ 50, 200 impr @ 100 = 300 impr, 150 spend
        #   11:00 - 150 impr @ 75 = 150 impr, 75 spend
        #   Total: 450 impr, 225 spend
        #   Price: 225 / 450 = 0.50
        assert abs(state.price_per_impression["cat_a"] - 0.50) < 0.01
        
        # cat_b:
        #   10:00 - 50 impr @ 30 = 50 impr, 30 spend
        #   11:00 - 100 impr @ 60 = 100 impr, 60 spend
        #   Total: 150 impr, 90 spend
        #   Price: 90 / 150 = 0.60
        assert abs(state.price_per_impression["cat_b"] - 0.60) < 0.01

    def test_calculate_prices_handles_zero_impressions(self):
        """Test price calculation handles edge case of zero impressions."""
        # Create df with zero impressions for one category
        df = pd.DataFrame({
            "time_bucket": pd.to_datetime(["2025-01-06T10:00:00Z"] * 2),
            "category_id": ["cat_a", "cat_b"],
            "user_id": ["user_1", "user_2"],
            "ad_id": ["ad_1", "ad_2"],
            "impressions": [100, 0],  # cat_b has 0
            "spend": [50.0, 0.0],
            "ppv_flag": [True, True],
        })
        
        state = SimulationState({})
        state.calculate_prices(df)
        
        # cat_a should have price
        assert "cat_a" in state.price_per_impression
        
        # cat_b should be skipped (not in dict)
        assert "cat_b" not in state.price_per_impression

    def test_calculate_prices_deterministic(self):
        """Test that price calculation is deterministic."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state1 = SimulationState({})
        state1.calculate_prices(df)
        
        state2 = SimulationState({})
        state2.calculate_prices(df)
        
        assert state1.price_per_impression == state2.price_per_impression


class TestComputeFactualBaseline:
    """Test factual baseline computation."""

    def test_compute_factual_baseline_simple(self):
        """Test baseline computation with simple data."""
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.calculate_prices(factual_df)  # Need prices first
        state.compute_factual_baseline(factual_df, budgets_df)
        
        # Check baseline computed for both users
        assert "user_1" in state.factual_baseline
        assert "user_2" in state.factual_baseline

    def test_compute_factual_baseline_totals(self):
        """Test baseline computes total impressions and spend correctly."""
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.calculate_prices(factual_df)
        state.compute_factual_baseline(factual_df, budgets_df)
        
        # user_1: 100 + 50 + 150 = 300 impressions
        assert state.factual_baseline["user_1"]["total_impressions"] == 300
        
        # user_2: 200 + 100 = 300 impressions
        assert state.factual_baseline["user_2"]["total_impressions"] == 300

    def test_compute_factual_baseline_spend_calculation(self):
        """Test baseline calculates spend using price_per_impression."""
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.calculate_prices(factual_df)
        state.compute_factual_baseline(factual_df, budgets_df)
        
        # user_1:
        #   cat_a: (100 + 150) * 0.50 = 125.00
        #   cat_b: 50 * 0.60 = 30.00
        #   Total: 155.00
        assert abs(state.factual_baseline["user_1"]["total_spend"] - 155.00) < 0.01
        
        # user_2:
        #   cat_a: 200 * 0.50 = 100.00
        #   cat_b: 100 * 0.60 = 60.00
        #   Total: 160.00
        assert abs(state.factual_baseline["user_2"]["total_spend"] - 160.00) < 0.01

    def test_compute_factual_baseline_budget_utilization(self):
        """Test baseline calculates budget utilization correctly."""
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.calculate_prices(factual_df)
        state.compute_factual_baseline(factual_df, budgets_df)
        
        # user_1: spend=155, budget=1000, utilization=0.155
        assert abs(state.factual_baseline["user_1"]["budget_utilization"] - 0.155) < 0.01
        
        # user_2: spend=160, budget=800, utilization=0.20
        assert abs(state.factual_baseline["user_2"]["budget_utilization"] - 0.20) < 0.01


class TestInitializeBudgets:
    """Test budget initialization."""

    def test_initialize_budgets_simple(self):
        """Test budget initialization with simple data."""
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.initialize_budgets(budgets_df)
        
        # Check budgets initialized for both users
        assert "user_1" in state.remaining_budget
        assert "user_2" in state.remaining_budget

    def test_initialize_budgets_calculation(self):
        """Test budget calculation: remaining = planned - spent_start."""
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state = SimulationState({})
        state.initialize_budgets(budgets_df)
        
        # user_1: planned=1000, spent_start=200, remaining=800
        assert state.budget_planned["user_1"] == Decimal("1000.00")
        assert state.budget_spent_to_date["user_1"] == Decimal("200.00")
        assert state.remaining_budget["user_1"] == Decimal("800.00")
        
        # user_2: planned=800, spent_start=100, remaining=700
        assert state.budget_planned["user_2"] == Decimal("800.00")
        assert state.budget_spent_to_date["user_2"] == Decimal("100.00")
        assert state.remaining_budget["user_2"] == Decimal("700.00")

    def test_initialize_budgets_deterministic(self):
        """Test that budget initialization is deterministic."""
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        state1 = SimulationState({})
        state1.initialize_budgets(budgets_df)
        
        state2 = SimulationState({})
        state2.initialize_budgets(budgets_df)
        
        assert state1.remaining_budget == state2.remaining_budget
        assert state1.budget_spent_to_date == state2.budget_spent_to_date


class TestHelperMethods:
    """Test helper methods."""

    def test_get_time_buckets(self):
        """Test get_time_buckets returns sorted unique buckets."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.extract_fixed_supply(df)
        
        buckets = state.get_time_buckets()
        
        # Should have 2 unique buckets
        assert len(buckets) == 2
        
        # Should be sorted
        assert buckets[0] < buckets[1]
        
        # Check actual timestamps
        assert buckets[0] == pd.Timestamp("2025-01-06T10:00:00Z")
        assert buckets[1] == pd.Timestamp("2025-01-06T11:00:00Z")

    def test_get_categories_for_bucket(self):
        """Test get_categories_for_bucket returns categories for specific bucket."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.extract_fixed_supply(df)
        
        bucket = pd.Timestamp("2025-01-06T10:00:00Z")
        categories = state.get_categories_for_bucket(bucket)
        
        # Should have 2 categories for this bucket
        assert len(categories) == 2
        assert "cat_a" in categories
        assert "cat_b" in categories
        
        # Should be sorted
        assert categories == sorted(categories)

    def test_get_supply(self):
        """Test get_supply returns correct supply for bucket-category."""
        df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        
        state = SimulationState({})
        state.extract_fixed_supply(df)
        
        bucket = pd.Timestamp("2025-01-06T10:00:00Z")
        
        # Get supply for specific combinations
        assert state.get_supply(bucket, "cat_a") == 300
        assert state.get_supply(bucket, "cat_b") == 50
        
        # Non-existent combination returns 0
        assert state.get_supply(bucket, "cat_c") == 0


class TestIntegrationFullStateInitialization:
    """Integration test for full state initialization."""

    def test_full_state_initialization(self):
        """Test initializing all state components together."""
        # Load all data
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        
        config = {
            "simulation_start": pd.Timestamp("2025-01-06T00:00:00Z"),
            "simulation_end": pd.Timestamp("2025-01-07T00:00:00Z"),
            "bucket_duration_minutes": 60,
        }
        
        # Initialize state
        state = SimulationState(config)
        
        # Run all initialization steps in order
        state.extract_fixed_supply(factual_df)
        state.calculate_prices(factual_df)
        state.compute_factual_baseline(factual_df, budgets_df)
        state.initialize_budgets(budgets_df)
        
        # Verify all components initialized
        assert len(state.fixed_supply) > 0
        assert len(state.price_per_impression) > 0
        assert len(state.factual_baseline) > 0
        assert len(state.remaining_budget) > 0
        assert len(state.budget_spent_to_date) > 0
        
        # Verify consistency
        assert set(state.factual_baseline.keys()) == set(state.remaining_budget.keys())

    def test_full_state_deterministic(self):
        """Test that full state initialization is deterministic."""
        factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
        budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
        config = {}
        
        # Initialize state twice
        state1 = SimulationState(config)
        state1.extract_fixed_supply(factual_df)
        state1.calculate_prices(factual_df)
        state1.compute_factual_baseline(factual_df, budgets_df)
        state1.initialize_budgets(budgets_df)
        
        state2 = SimulationState(config)
        state2.extract_fixed_supply(factual_df)
        state2.calculate_prices(factual_df)
        state2.compute_factual_baseline(factual_df, budgets_df)
        state2.initialize_budgets(budgets_df)
        
        # Should produce identical results
        assert state1.fixed_supply == state2.fixed_supply
        assert state1.price_per_impression == state2.price_per_impression
        assert state1.remaining_budget == state2.remaining_budget

