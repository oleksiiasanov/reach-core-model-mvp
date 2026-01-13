"""
Tests for simulation orchestrator.
"""

import pytest
import pandas as pd
from datetime import datetime
from decimal import Decimal

from src.simulator import AuctionSimulator, SimulationResults
from src.errors import SimulationError


class TestAuctionSimulator:
    """Test main simulator orchestrator."""

    def test_simulator_initialization(self):
        """Test simulator can be initialized."""
        config = {"test_mode": True}
        simulator = AuctionSimulator(config)
        
        assert simulator.config == config
        assert simulator.state is None
        assert simulator.results == []
        assert simulator.budget_snapshots == []

    def test_get_time_buckets_sorted(self):
        """Test time buckets are extracted and sorted."""
        factual_df = pd.DataFrame([
            {
                "time_bucket": pd.Timestamp("2025-01-06T12:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 100,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 50,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T11:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 75,
            },
        ])
        
        simulator = AuctionSimulator({})
        buckets = simulator._get_time_buckets(factual_df)
        
        # Should be sorted chronologically
        assert len(buckets) == 3
        assert buckets[0] == pd.Timestamp("2025-01-06T10:00:00Z")
        assert buckets[1] == pd.Timestamp("2025-01-06T11:00:00Z")
        assert buckets[2] == pd.Timestamp("2025-01-06T12:00:00Z")

    def test_get_categories_sorted(self):
        """Test categories are extracted and sorted."""
        factual_df = pd.DataFrame([
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_zebra",
                "user_id": "user_1",
                "paid_impressions": 100,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_alpha",
                "user_id": "user_1",
                "paid_impressions": 50,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_mike",
                "user_id": "user_1",
                "paid_impressions": 75,
            },
        ])
        
        simulator = AuctionSimulator({})
        categories = simulator._get_categories(factual_df)
        
        # Should be sorted alphabetically
        assert len(categories) == 3
        assert categories[0] == "cat_alpha"
        assert categories[1] == "cat_mike"
        assert categories[2] == "cat_zebra"


class TestIdentifyEligibleUsers:
    """Test eligible user identification."""

    def test_identify_users_with_budget(self):
        """Test that users with budget are identified."""
        simulator = AuctionSimulator({})
        
        # Mock state
        from src.sim_state import SimulationState
        simulator.state = SimulationState({})
        simulator.state.remaining_budget = {
            "user_1": 100.0,
            "user_2": 50.0,
            "user_3": 0.0,  # No budget
        }
        simulator.state.factual_baseline = {
            "user_1": {},
            "user_2": {},
            "user_3": {},
        }
        
        eligible = simulator.identify_eligible_users(
            pd.Timestamp("2025-01-06T10:00:00Z"),
            "cat_1",
        )
        
        # user_1 and user_2 should be eligible, not user_3
        assert "user_1" in eligible
        assert "user_2" in eligible
        assert "user_3" not in eligible

    def test_identify_no_eligible_users(self):
        """Test case with no eligible users."""
        simulator = AuctionSimulator({})
        
        from src.sim_state import SimulationState
        simulator.state = SimulationState({})
        simulator.state.remaining_budget = {
            "user_1": 0.0,
            "user_2": 0.0,
        }
        simulator.state.factual_baseline = {
            "user_1": {},
            "user_2": {},
        }
        
        eligible = simulator.identify_eligible_users(
            pd.Timestamp("2025-01-06T10:00:00Z"),
            "cat_1",
        )
        
        assert eligible == []


class TestSimulationResults:
    """Test SimulationResults dataclass."""

    def test_simulation_results_creation(self):
        """Test creating simulation results."""
        from src.sim_state import SimulationState
        from src.allocation_engine import AllocationResult
        
        state = SimulationState({})
        state.price_per_impression = {"cat_1": 0.5}
        
        results = SimulationResults(
            allocations=[
                AllocationResult(
                    time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                    category_id="cat_1",
                    allocations={"user_1": 100},
                    supply_used=100,
                    supply_available=100,
                )
            ],
            budget_snapshots=[],
            pacing_metrics=[],
            factual_baseline={},
            metadata={"test": True},
            simulation_state=state,
        )
        
        assert len(results.allocations) == 1
        assert results.get_total_impressions_sim() == 100

    def test_get_total_impressions(self):
        """Test total impressions calculation."""
        from src.sim_state import SimulationState
        from src.allocation_engine import AllocationResult
        
        state = SimulationState({})
        
        results = SimulationResults(
            allocations=[
                AllocationResult(
                    time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                    category_id="cat_1",
                    allocations={"user_1": 50, "user_2": 30},
                    supply_used=80,
                    supply_available=80,
                ),
                AllocationResult(
                    time_bucket=datetime(2025, 1, 6, 11, 0, 0),
                    category_id="cat_1",
                    allocations={"user_1": 20},
                    supply_used=20,
                    supply_available=20,
                ),
            ],
            budget_snapshots=[],
            pacing_metrics=[],
            factual_baseline={},
            metadata={},
            simulation_state=state,
        )
        
        assert results.get_total_impressions_sim() == 100


class TestIntegrationSmallDataset:
    """Integration tests with small dataset."""

    def test_full_simulation_simple(self):
        """Test full simulation with simple dataset."""
        # Setup simple test data
        factual_df = pd.DataFrame([
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_transport",
                "user_id": "user_1",
                "paid_impressions": 60,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_transport",
                "user_id": "user_2",
                "paid_impressions": 40,
            },
        ])
        
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
            {"user_id": "user_2", "budget_planned": 50.0},
        ])
        
        time_bucket_config = {
            "simulation_start": "2025-01-06T10:00:00Z",
            "simulation_end": "2025-01-06T11:00:00Z",
            "bucket_duration_minutes": 60,
        }
        
        category_metadata = {
            "cat_transport": {"name": "Transport"}
        }
        
        # Run simulation
        simulator = AuctionSimulator({})
        results = simulator.run(
            factual_df,
            budgets_df,
            time_bucket_config,
            category_metadata,
        )
        
        # Verify results
        assert isinstance(results, SimulationResults)
        assert len(results.allocations) > 0
        assert results.get_total_impressions_sim() == 100  # Supply conserved
        assert len(results.budget_snapshots) > 0
        assert len(results.pacing_metrics) == 2  # Two users

    def test_simulation_determinism(self):
        """Test that running simulation twice produces identical results."""
        # Setup test data
        factual_df = pd.DataFrame([
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 50,
            },
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_2",
                "paid_impressions": 50,
            },
        ])
        
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
            {"user_id": "user_2", "budget_planned": 100.0},
        ])
        
        time_bucket_config = {
            "simulation_start": "2025-01-06T10:00:00Z",
            "simulation_end": "2025-01-06T11:00:00Z",
            "bucket_duration_minutes": 60,
        }
        
        category_metadata = {"cat_1": {"name": "Category 1"}}
        
        # Run simulation twice
        simulator1 = AuctionSimulator({})
        results1 = simulator1.run(
            factual_df.copy(),
            budgets_df.copy(),
            time_bucket_config,
            category_metadata,
        )
        
        simulator2 = AuctionSimulator({})
        results2 = simulator2.run(
            factual_df.copy(),
            budgets_df.copy(),
            time_bucket_config,
            category_metadata,
        )
        
        # Compare results
        assert results1.get_total_impressions_sim() == results2.get_total_impressions_sim()
        
        # Compare allocations
        for alloc1, alloc2 in zip(results1.allocations, results2.allocations):
            assert alloc1.time_bucket == alloc2.time_bucket
            assert alloc1.category_id == alloc2.category_id
            assert alloc1.allocations == alloc2.allocations

    def test_multi_bucket_simulation(self):
        """Test simulation with multiple time buckets."""
        factual_df = pd.DataFrame([
            # Bucket 1
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 100,
            },
            # Bucket 2
            {
                "time_bucket": pd.Timestamp("2025-01-06T11:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 100,
            },
        ])
        
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 200.0},
        ])
        
        time_bucket_config = {
            "simulation_start": "2025-01-06T10:00:00Z",
            "simulation_end": "2025-01-06T12:00:00Z",
            "bucket_duration_minutes": 60,
        }
        
        category_metadata = {"cat_1": {"name": "Category 1"}}
        
        simulator = AuctionSimulator({})
        results = simulator.run(
            factual_df,
            budgets_df,
            time_bucket_config,
            category_metadata,
        )
        
        # Verify we processed both buckets
        assert len(results.allocations) == 2
        assert results.get_total_impressions_sim() == 200
        
        # Verify budget snapshots for both buckets
        user1_snapshots = [s for s in results.budget_snapshots if s.user_id == "user_1"]
        assert len(user1_snapshots) == 2


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_zero_supply_bucket(self):
        """Test bucket with zero supply."""
        factual_df = pd.DataFrame([
            {
                "time_bucket": pd.Timestamp("2025-01-06T10:00:00Z"),
                "category_id": "cat_1",
                "user_id": "user_1",
                "paid_impressions": 0,  # Zero supply
            },
        ])
        
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
        ])
        
        time_bucket_config = {
            "simulation_start": "2025-01-06T10:00:00Z",
            "simulation_end": "2025-01-06T11:00:00Z",
            "bucket_duration_minutes": 60,
        }
        
        category_metadata = {"cat_1": {"name": "Category 1"}}
        
        simulator = AuctionSimulator({})
        results = simulator.run(
            factual_df,
            budgets_df,
            time_bucket_config,
            category_metadata,
        )
        
        # Should complete with no allocations
        assert len(results.allocations) == 0
        assert results.get_total_impressions_sim() == 0

