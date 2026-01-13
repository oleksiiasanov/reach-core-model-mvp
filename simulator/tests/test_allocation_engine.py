"""
Tests for allocation engine with supply conservation.
"""

import pytest
from datetime import datetime

from src.allocation_engine import (
    allocate_impressions_for_bucket_category,
    validate_supply_conservation,
    allocate_with_result,
    AllocationResult,
)
from src.errors import SupplyConservationError, BudgetConstraintError


class TestAllocateImpressions:
    """Test core allocation function."""

    def test_simple_allocation_sufficient_budget(self):
        """Test allocation when all users have sufficient budget."""
        ranked_users = ["user_1", "user_2", "user_3"]
        available_supply = 100
        price = 1.0
        remaining_budget = {
            "user_1": 50.0,   # Can afford 50 impressions
            "user_2": 30.0,   # Can afford 30 impressions
            "user_3": 30.0,   # Can afford 30 impressions (but only 20 left)
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # user_1 gets 50, user_2 gets 30, user_3 gets remaining 20
        assert allocations == {
            "user_1": 50,
            "user_2": 30,
            "user_3": 20,
        }
        
        # Verify supply conservation
        assert sum(allocations.values()) == available_supply
        
        # Verify budget updates
        assert remaining_budget["user_1"] == 0.0
        assert remaining_budget["user_2"] == 0.0
        assert remaining_budget["user_3"] == 10.0  # Had 30, spent 20

    def test_allocation_insufficient_budget(self):
        """Test allocation when users cannot afford all supply."""
        ranked_users = ["user_1", "user_2"]
        available_supply = 100
        price = 2.0
        remaining_budget = {
            "user_1": 50.0,   # Can afford 25 impressions
            "user_2": 50.0,   # Can afford 25 impressions
        }
        
        # This should raise SupplyConservationError because only 50 impressions
        # can be allocated but 100 are available
        with pytest.raises(SupplyConservationError) as exc_info:
            allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )
        
        assert "Supply not fully allocated" in str(exc_info.value)
        assert "50" in str(exc_info.value)  # allocated
        assert "100" in str(exc_info.value)  # available

    def test_allocation_respects_ranking_order(self):
        """Test that higher-ranked users get priority."""
        ranked_users = ["user_high", "user_low"]
        available_supply = 60
        price = 1.0
        remaining_budget = {
            "user_high": 40.0,  # Can afford 40, ranked first
            "user_low": 100.0,  # Can afford 100, ranked second
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # user_high gets 40 first, user_low gets remaining 20
        assert allocations["user_high"] == 40
        assert allocations["user_low"] == 20
        
        # Verify budgets
        assert remaining_budget["user_high"] == 0.0
        assert remaining_budget["user_low"] == 80.0

    def test_allocation_with_price_per_impression(self):
        """Test allocation with non-unit price."""
        ranked_users = ["user_1"]
        available_supply = 50
        price = 0.25  # $0.25 per impression
        remaining_budget = {
            "user_1": 12.50,  # Can afford exactly 50 impressions
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        assert allocations["user_1"] == 50
        assert abs(remaining_budget["user_1"]) < 0.01  # Should be ~0
        assert sum(allocations.values()) == available_supply

    def test_allocation_floor_for_affordability(self):
        """Test that max_affordable uses floor (no fractional impressions)."""
        ranked_users = ["user_1", "user_2"]
        available_supply = 100
        price = 3.0
        remaining_budget = {
            "user_1": 10.0,   # Can afford floor(10/3) = 3 impressions
            "user_2": 300.0,  # Can afford all remaining
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # user_1 gets 3 (not 3.33), user_2 gets 97
        assert allocations["user_1"] == 3
        assert allocations["user_2"] == 97
        assert sum(allocations.values()) == 100

    def test_allocation_skips_zero_budget_users(self):
        """Test that users with zero budget are skipped."""
        ranked_users = ["user_broke", "user_rich"]
        available_supply = 100
        price = 1.0
        remaining_budget = {
            "user_broke": 0.0,
            "user_rich": 100.0,
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # user_broke skipped, user_rich gets all
        assert "user_broke" not in allocations
        assert allocations["user_rich"] == 100

    def test_allocation_skips_insufficient_budget_for_one(self):
        """Test that users who cannot afford one impression are skipped."""
        ranked_users = ["user_poor", "user_ok"]
        available_supply = 100
        price = 10.0
        remaining_budget = {
            "user_poor": 5.0,    # Cannot afford even one impression
            "user_ok": 1000.0,
        }
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # user_poor skipped, user_ok gets all
        assert "user_poor" not in allocations
        assert allocations["user_ok"] == 100


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_zero_supply(self):
        """Test with zero supply available."""
        ranked_users = ["user_1"]
        available_supply = 0
        price = 1.0
        remaining_budget = {"user_1": 100.0}
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        # No allocation
        assert allocations == {}
        # Budget unchanged
        assert remaining_budget["user_1"] == 100.0

    def test_empty_ranked_users(self):
        """Test with no eligible users."""
        ranked_users = []
        available_supply = 100
        price = 1.0
        remaining_budget = {}
        
        # Should raise SupplyConservationError (cannot allocate supply)
        with pytest.raises(SupplyConservationError):
            allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )

    def test_invalid_price_zero(self):
        """Test that price = 0 raises ValueError."""
        ranked_users = ["user_1"]
        available_supply = 100
        price = 0.0
        remaining_budget = {"user_1": 100.0}
        
        with pytest.raises(ValueError) as exc_info:
            allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )
        
        assert "Invalid price" in str(exc_info.value)

    def test_invalid_price_negative(self):
        """Test that negative price raises ValueError."""
        ranked_users = ["user_1"]
        available_supply = 100
        price = -1.0
        remaining_budget = {"user_1": 100.0}
        
        with pytest.raises(ValueError):
            allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )

    def test_all_users_insufficient_budget(self):
        """Test when all users have insufficient budget for all supply."""
        ranked_users = ["user_1", "user_2"]
        available_supply = 100
        price = 10.0
        remaining_budget = {
            "user_1": 100.0,  # Can afford 10
            "user_2": 100.0,  # Can afford 10
        }
        
        # Total affordable = 20, but supply = 100
        with pytest.raises(SupplyConservationError):
            allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )

    def test_single_user_exact_budget(self):
        """Test single user with exact budget for all supply."""
        ranked_users = ["user_1"]
        available_supply = 50
        price = 2.0
        remaining_budget = {"user_1": 100.0}  # Exactly 50 * 2.0
        
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        
        assert allocations["user_1"] == 50
        assert abs(remaining_budget["user_1"]) < 0.01


class TestSupplyConservation:
    """Test supply conservation validation."""

    def test_validate_conservation_success(self):
        """Test validation passes when supply is conserved."""
        allocated = {
            "user_1": 50,
            "user_2": 30,
            "user_3": 20,
        }
        original_supply = 100
        
        # Should not raise
        validate_supply_conservation(allocated, original_supply)

    def test_validate_conservation_failure_under(self):
        """Test validation fails when under-allocated."""
        allocated = {
            "user_1": 50,
            "user_2": 30,
        }
        original_supply = 100  # Only allocated 80
        
        with pytest.raises(SupplyConservationError) as exc_info:
            validate_supply_conservation(allocated, original_supply)
        
        assert "80" in str(exc_info.value)
        assert "100" in str(exc_info.value)

    def test_validate_conservation_failure_over(self):
        """Test validation fails when over-allocated."""
        allocated = {
            "user_1": 60,
            "user_2": 50,
        }
        original_supply = 100  # Allocated 110 (impossible, but test validation)
        
        with pytest.raises(SupplyConservationError):
            validate_supply_conservation(allocated, original_supply)

    def test_validate_conservation_empty(self):
        """Test validation with zero supply."""
        allocated = {}
        original_supply = 0
        
        # Should pass
        validate_supply_conservation(allocated, original_supply)


class TestAllocationResult:
    """Test AllocationResult dataclass."""

    def test_allocation_result_valid(self):
        """Test creating valid AllocationResult."""
        result = AllocationResult(
            time_bucket=datetime(2025, 1, 6, 10, 0, 0),
            category_id="cat_1",
            allocations={"user_1": 50, "user_2": 50},
            supply_used=100,
            supply_available=100,
        )
        
        assert result.supply_used == 100
        assert result.supply_available == 100
        assert len(result.allocations) == 2

    def test_allocation_result_invalid_conservation(self):
        """Test that AllocationResult validates on creation."""
        with pytest.raises(SupplyConservationError):
            AllocationResult(
                time_bucket=datetime(2025, 1, 6, 10, 0, 0),
                category_id="cat_1",
                allocations={"user_1": 50},
                supply_used=50,
                supply_available=100,  # Mismatch!
            )


class TestAllocateWithResult:
    """Test convenience wrapper function."""

    def test_allocate_with_result_success(self):
        """Test successful allocation with result wrapper."""
        ranked_users = ["user_1", "user_2"]
        available_supply = 100
        price = 1.0
        remaining_budget = {
            "user_1": 60.0,
            "user_2": 40.0,
        }
        time_bucket = datetime(2025, 1, 6, 10, 0, 0)
        category_id = "cat_transport"
        
        result = allocate_with_result(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
            time_bucket,
            category_id,
        )
        
        assert isinstance(result, AllocationResult)
        assert result.time_bucket == time_bucket
        assert result.category_id == category_id
        assert result.supply_used == 100
        assert result.supply_available == 100
        assert sum(result.allocations.values()) == 100


class TestDeterminism:
    """Test deterministic behavior."""

    def test_allocation_deterministic(self):
        """Test that allocation is deterministic."""
        ranked_users = ["user_1", "user_2", "user_3"]
        available_supply = 100
        price = 1.0
        
        results = []
        for _ in range(10):
            remaining_budget = {
                "user_1": 40.0,
                "user_2": 35.0,
                "user_3": 25.0,
            }
            allocations = allocate_impressions_for_bucket_category(
                ranked_users,
                available_supply,
                price,
                remaining_budget,
            )
            results.append(allocations)
        
        # All results should be identical
        first_result = results[0]
        assert all(r == first_result for r in results)

