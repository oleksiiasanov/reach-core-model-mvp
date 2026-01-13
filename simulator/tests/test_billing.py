"""
Tests for billing and budget pacing tracking.
"""

import pytest
from decimal import Decimal
from datetime import datetime
import pandas as pd

from src.billing import (
    calculate_spend,
    update_budget_spent,
    get_budget_utilization,
    create_budget_snapshot,
    calculate_pacing_metrics,
    validate_budget_constraints,
    BudgetSnapshot,
    UserPacingMetrics,
)
from src.errors import BudgetConstraintError


class TestCalculateSpend:
    """Test spend calculation."""

    def test_simple_spend(self):
        """Test simple spend calculation."""
        spend = calculate_spend(100, 1.0)
        assert spend == Decimal("100.00")

    def test_fractional_price(self):
        """Test spend with fractional price."""
        spend = calculate_spend(50, 0.25)
        assert spend == Decimal("12.50")

    def test_zero_impressions(self):
        """Test spend with zero impressions."""
        spend = calculate_spend(0, 1.0)
        assert spend == Decimal("0.00")

    def test_large_numbers(self):
        """Test spend with large numbers."""
        spend = calculate_spend(10000, 2.5)
        assert spend == Decimal("25000.00")

    def test_precision_rounding(self):
        """Test that spend is rounded to 2 decimal places."""
        # 33 × 0.33 = 10.89
        spend = calculate_spend(33, 0.33)
        assert spend == Decimal("10.89")

    def test_returns_decimal(self):
        """Test that function returns Decimal type."""
        spend = calculate_spend(100, 1.0)
        assert isinstance(spend, Decimal)


class TestUpdateBudgetSpent:
    """Test budget update logic."""

    def test_simple_update(self):
        """Test simple budget update."""
        budget_spent = {}
        remaining = {"user_1": 100.0}
        
        update_budget_spent(
            "user_1",
            Decimal("25.00"),
            budget_spent,
            remaining,
        )
        
        assert budget_spent["user_1"] == Decimal("25.00")
        assert remaining["user_1"] == 75.0

    def test_multiple_updates(self):
        """Test cumulative budget updates."""
        budget_spent = {}
        remaining = {"user_1": 100.0}
        
        # First update
        update_budget_spent("user_1", Decimal("25.00"), budget_spent, remaining)
        assert budget_spent["user_1"] == Decimal("25.00")
        assert remaining["user_1"] == 75.0
        
        # Second update
        update_budget_spent("user_1", Decimal("30.00"), budget_spent, remaining)
        assert budget_spent["user_1"] == Decimal("55.00")
        assert remaining["user_1"] == 45.0

    def test_exact_budget_spend(self):
        """Test spending exactly the budget."""
        budget_spent = {}
        remaining = {"user_1": 100.0}
        
        update_budget_spent("user_1", Decimal("100.00"), budget_spent, remaining)
        
        assert budget_spent["user_1"] == Decimal("100.00")
        assert abs(remaining["user_1"]) < 0.01  # Should be ~0

    def test_budget_constraint_violation(self):
        """Test that overspending raises error."""
        budget_spent = {}
        remaining = {"user_1": 50.0}
        
        with pytest.raises(BudgetConstraintError) as exc_info:
            update_budget_spent("user_1", Decimal("60.00"), budget_spent, remaining)
        
        assert "Budget constraint violated" in str(exc_info.value)
        assert "user_1" in str(exc_info.value)

    def test_multiple_users(self):
        """Test updates for multiple users."""
        budget_spent = {}
        remaining = {
            "user_1": 100.0,
            "user_2": 200.0,
        }
        
        update_budget_spent("user_1", Decimal("50.00"), budget_spent, remaining)
        update_budget_spent("user_2", Decimal("75.00"), budget_spent, remaining)
        
        assert budget_spent["user_1"] == Decimal("50.00")
        assert budget_spent["user_2"] == Decimal("75.00")
        assert remaining["user_1"] == 50.0
        assert remaining["user_2"] == 125.0

    def test_zero_spend(self):
        """Test update with zero spend."""
        budget_spent = {}
        remaining = {"user_1": 100.0}
        
        update_budget_spent("user_1", Decimal("0.00"), budget_spent, remaining)
        
        assert budget_spent["user_1"] == Decimal("0.00")
        assert remaining["user_1"] == 100.0


class TestGetBudgetUtilization:
    """Test budget utilization calculation."""

    def test_zero_utilization(self):
        """Test with no spend."""
        util = get_budget_utilization(
            "user_1",
            Decimal("0.00"),
            Decimal("100.00"),
        )
        assert util == 0.0

    def test_partial_utilization(self):
        """Test partial budget utilization."""
        util = get_budget_utilization(
            "user_1",
            Decimal("50.00"),
            Decimal("100.00"),
        )
        assert util == 0.5

    def test_full_utilization(self):
        """Test full budget utilization."""
        util = get_budget_utilization(
            "user_1",
            Decimal("100.00"),
            Decimal("100.00"),
        )
        assert util == 1.0

    def test_over_utilization(self):
        """Test over-utilization (shouldn't happen, but test calculation)."""
        util = get_budget_utilization(
            "user_1",
            Decimal("110.00"),
            Decimal("100.00"),
        )
        assert util == 1.1

    def test_invalid_budget_planned_zero(self):
        """Test that zero budget_planned raises error."""
        with pytest.raises(ValueError) as exc_info:
            get_budget_utilization(
                "user_1",
                Decimal("50.00"),
                Decimal("0.00"),
            )
        
        assert "Invalid budget_planned" in str(exc_info.value)

    def test_invalid_budget_planned_negative(self):
        """Test that negative budget_planned raises error."""
        with pytest.raises(ValueError):
            get_budget_utilization(
                "user_1",
                Decimal("50.00"),
                Decimal("-100.00"),
            )


class TestBudgetSnapshot:
    """Test BudgetSnapshot dataclass."""

    def test_create_valid_snapshot(self):
        """Test creating valid budget snapshot."""
        snapshot = BudgetSnapshot(
            user_id="user_1",
            time_bucket=datetime(2025, 1, 6, 10, 0, 0),
            budget_planned=Decimal("100.00"),
            budget_spent=Decimal("50.00"),
            remaining_budget=Decimal("50.00"),
            utilization=0.5,
            impressions_allocated=100,
        )
        
        assert snapshot.user_id == "user_1"
        assert snapshot.utilization == 0.5
        assert snapshot.impressions_allocated == 100

    def test_invalid_negative_utilization(self):
        """Test that negative utilization raises error."""
        with pytest.raises(ValueError) as exc_info:
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("50.00"),
                remaining_budget=Decimal("50.00"),
                utilization=-0.5,
                impressions_allocated=100,
            )
        
        assert "Utilization cannot be negative" in str(exc_info.value)


class TestCreateBudgetSnapshot:
    """Test budget snapshot creation."""

    def test_create_snapshot_helper(self):
        """Test snapshot creation helper function."""
        snapshot = create_budget_snapshot(
            user_id="user_1",
            time_bucket=datetime(2025, 1, 6, 10, 0, 0),
            budget_planned=Decimal("100.00"),
            budget_spent=Decimal("25.00"),
            remaining_budget=Decimal("75.00"),
            impressions_allocated=50,
        )
        
        assert snapshot.user_id == "user_1"
        assert snapshot.budget_spent == Decimal("25.00")
        assert snapshot.utilization == 0.25
        assert snapshot.impressions_allocated == 50


class TestCalculatePacingMetrics:
    """Test pacing metrics calculation."""

    def test_empty_snapshots(self):
        """Test with no snapshots."""
        metrics = calculate_pacing_metrics(
            "user_1",
            [],
            Decimal("100.00"),
        )
        
        assert metrics.user_id == "user_1"
        assert metrics.budget_spent == Decimal("0.00")
        assert metrics.utilization == 0.0
        assert metrics.time_to_50pct_spend is None
        assert metrics.time_to_exhaust is None
        assert metrics.total_impressions == 0

    def test_single_snapshot_no_spend(self):
        """Test with single snapshot, no spend."""
        snapshots = [
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("0.00"),
                remaining_budget=Decimal("100.00"),
                utilization=0.0,
                impressions_allocated=0,
            )
        ]
        
        metrics = calculate_pacing_metrics("user_1", snapshots, Decimal("100.00"))
        
        assert metrics.budget_spent == Decimal("0.00")
        assert metrics.utilization == 0.0
        assert metrics.time_to_50pct_spend is None
        assert metrics.time_to_exhaust is None

    def test_pacing_to_50pct(self):
        """Test detection of 50% spend milestone."""
        snapshots = [
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("25.00"),
                remaining_budget=Decimal("75.00"),
                utilization=0.25,
                impressions_allocated=50,
            ),
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 11, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("60.00"),  # Crossed 50%
                remaining_budget=Decimal("40.00"),
                utilization=0.60,
                impressions_allocated=70,
            ),
        ]
        
        metrics = calculate_pacing_metrics("user_1", snapshots, Decimal("100.00"))
        
        assert metrics.time_to_50pct_spend == datetime(2025, 1, 6, 11, 0, 0)
        assert metrics.total_impressions == 120

    def test_pacing_to_exhaustion(self):
        """Test detection of budget exhaustion."""
        snapshots = [
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("50.00"),
                remaining_budget=Decimal("50.00"),
                utilization=0.50,
                impressions_allocated=100,
            ),
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 11, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("100.00"),  # Exhausted
                remaining_budget=Decimal("0.00"),
                utilization=1.0,
                impressions_allocated=100,
            ),
        ]
        
        metrics = calculate_pacing_metrics("user_1", snapshots, Decimal("100.00"))
        
        assert metrics.time_to_exhaust == datetime(2025, 1, 6, 11, 0, 0)
        assert metrics.utilization == 1.0

    def test_first_and_last_allocation(self):
        """Test tracking of first and last allocation times."""
        snapshots = [
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("0.00"),
                remaining_budget=Decimal("100.00"),
                utilization=0.0,
                impressions_allocated=0,  # No allocation
            ),
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 11, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("25.00"),
                remaining_budget=Decimal("75.00"),
                utilization=0.25,
                impressions_allocated=50,  # First allocation
            ),
            BudgetSnapshot(
                user_id="user_1",
                time_bucket=datetime(2025, 1, 6, 12, 0, 0),
                budget_planned=Decimal("100.00"),
                budget_spent=Decimal("75.00"),
                remaining_budget=Decimal("25.00"),
                utilization=0.75,
                impressions_allocated=100,  # Last allocation
            ),
        ]
        
        metrics = calculate_pacing_metrics("user_1", snapshots, Decimal("100.00"))
        
        assert metrics.first_allocation_time == datetime(2025, 1, 6, 11, 0, 0)
        assert metrics.last_allocation_time == datetime(2025, 1, 6, 12, 0, 0)


class TestValidateBudgetConstraints:
    """Test budget constraint validation."""

    def test_valid_constraints(self):
        """Test validation passes when all budgets respected."""
        budget_spent = {
            "user_1": Decimal("50.00"),
            "user_2": Decimal("75.00"),
        }
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
            {"user_id": "user_2", "budget_planned": 100.0},
        ])
        
        # Should not raise
        validate_budget_constraints(budget_spent, budgets_df)

    def test_exact_budget_spend(self):
        """Test validation passes when budget spent exactly."""
        budget_spent = {
            "user_1": Decimal("100.00"),
        }
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
        ])
        
        # Should not raise
        validate_budget_constraints(budget_spent, budgets_df)

    def test_constraint_violation_single_user(self):
        """Test validation fails when user overspent."""
        budget_spent = {
            "user_1": Decimal("110.00"),  # Overspent!
        }
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
        ])
        
        with pytest.raises(BudgetConstraintError) as exc_info:
            validate_budget_constraints(budget_spent, budgets_df)
        
        assert "user_1" in str(exc_info.value)
        assert "110.00" in str(exc_info.value)

    def test_constraint_violation_multiple_users(self):
        """Test validation detects multiple violations."""
        budget_spent = {
            "user_1": Decimal("110.00"),
            "user_2": Decimal("150.00"),
        }
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
            {"user_id": "user_2", "budget_planned": 100.0},
        ])
        
        with pytest.raises(BudgetConstraintError) as exc_info:
            validate_budget_constraints(budget_spent, budgets_df)
        
        error_msg = str(exc_info.value)
        assert "user_1" in error_msg
        assert "user_2" in error_msg

    def test_user_not_in_spend_dict(self):
        """Test validation handles users with no spend."""
        budget_spent = {}  # No spend tracked
        budgets_df = pd.DataFrame([
            {"user_id": "user_1", "budget_planned": 100.0},
        ])
        
        # Should pass (no spend = no violation)
        validate_budget_constraints(budget_spent, budgets_df)


class TestIntegration:
    """Integration tests for full billing flow."""

    def test_full_budget_tracking_flow(self):
        """Test complete flow: calculate → update → snapshot → validate."""
        # Setup
        user_id = "user_1"
        budget_spent = {}
        remaining = {user_id: 100.0}
        budget_planned = Decimal("100.00")
        
        # Time bucket 1: Allocate 50 impressions
        impressions_1 = 50
        price = 0.5
        spend_1 = calculate_spend(impressions_1, price)
        update_budget_spent(user_id, spend_1, budget_spent, remaining)
        
        snapshot_1 = create_budget_snapshot(
            user_id,
            datetime(2025, 1, 6, 10, 0, 0),
            budget_planned,
            budget_spent[user_id],
            Decimal(str(remaining[user_id])),
            impressions_1,
        )
        
        assert snapshot_1.budget_spent == Decimal("25.00")
        assert snapshot_1.utilization == 0.25
        
        # Time bucket 2: Allocate 100 impressions
        impressions_2 = 100
        spend_2 = calculate_spend(impressions_2, price)
        update_budget_spent(user_id, spend_2, budget_spent, remaining)
        
        snapshot_2 = create_budget_snapshot(
            user_id,
            datetime(2025, 1, 6, 11, 0, 0),
            budget_planned,
            budget_spent[user_id],
            Decimal(str(remaining[user_id])),
            impressions_2,
        )
        
        assert snapshot_2.budget_spent == Decimal("75.00")
        assert snapshot_2.utilization == 0.75
        
        # Calculate pacing metrics
        metrics = calculate_pacing_metrics(
            user_id,
            [snapshot_1, snapshot_2],
            budget_planned,
        )
        
        assert metrics.total_impressions == 150
        assert metrics.time_to_50pct_spend == datetime(2025, 1, 6, 11, 0, 0)
        
        # Validate constraints
        budgets_df = pd.DataFrame([
            {"user_id": user_id, "budget_planned": 100.0},
        ])
        validate_budget_constraints(budget_spent, budgets_df)

