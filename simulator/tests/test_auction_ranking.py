"""
Tests for auction ranking (pressure-based).
"""

import pytest
import pandas as pd

from src.auction_ranking import (
    calculate_remaining_time_pressure,
    calculate_pressure_score,
    rank_ad_placers,
    rank_eligible_users_for_bucket,
)


class TestCalculateRemainingTimePressure:
    """Test remaining time pressure calculation."""

    def test_simple_case(self):
        """Test time pressure with simple example."""
        current = pd.Timestamp("2025-01-06T10:00:00Z")
        end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration = 60  # 1 hour
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # 2 hours remaining / 1 hour bucket = 2.0 buckets
        assert abs(pressure - 2.0) < 0.01

    def test_one_bucket_remaining(self):
        """Test with exactly one bucket remaining."""
        current = pd.Timestamp("2025-01-06T11:00:00Z")
        end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration = 60
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # 1 hour remaining / 1 hour bucket = 1.0 bucket
        assert abs(pressure - 1.0) < 0.01

    def test_at_simulation_end(self):
        """Test when current time equals simulation end."""
        current = pd.Timestamp("2025-01-06T12:00:00Z")
        end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration = 60
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # No time remaining = 0
        assert pressure == 0.0

    def test_past_simulation_end(self):
        """Test when current time is past simulation end."""
        current = pd.Timestamp("2025-01-06T13:00:00Z")
        end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration = 60
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # Past end = 0
        assert pressure == 0.0

    def test_fractional_buckets(self):
        """Test with fractional bucket remaining."""
        current = pd.Timestamp("2025-01-06T11:30:00Z")
        end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration = 60
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # 30 minutes remaining / 60 minutes bucket = 0.5 buckets
        assert abs(pressure - 0.5) < 0.01

    def test_many_buckets_remaining(self):
        """Test with many buckets remaining."""
        current = pd.Timestamp("2025-01-06T00:00:00Z")
        end = pd.Timestamp("2025-01-07T00:00:00Z")
        bucket_duration = 60
        
        pressure = calculate_remaining_time_pressure(current, end, bucket_duration)
        
        # 24 hours remaining / 1 hour bucket = 24.0 buckets
        assert abs(pressure - 24.0) < 0.01


class TestCalculatePressureScore:
    """Test pressure score calculation."""

    def test_simple_case(self):
        """Test pressure score with simple values."""
        remaining_budget = 1000.0
        remaining_time_pressure = 10.0
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # 1000 / 10 = 100.0
        assert abs(score - 100.0) < 0.01

    def test_zero_time_pressure_uses_min_denominator(self):
        """Test that zero time pressure uses max(_, 1) = 1."""
        remaining_budget = 500.0
        remaining_time_pressure = 0.0
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # 500 / max(0, 1) = 500 / 1 = 500.0
        assert abs(score - 500.0) < 0.01

    def test_high_pressure_scenario(self):
        """Test high pressure: lots of budget, little time."""
        remaining_budget = 1000.0
        remaining_time_pressure = 1.0  # One bucket left
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # 1000 / 1 = 1000.0 (high urgency)
        assert abs(score - 1000.0) < 0.01

    def test_low_pressure_scenario(self):
        """Test low pressure: little budget, lots of time."""
        remaining_budget = 100.0
        remaining_time_pressure = 20.0  # Many buckets left
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # 100 / 20 = 5.0 (low urgency)
        assert abs(score - 5.0) < 0.01

    def test_zero_budget(self):
        """Test with zero remaining budget."""
        remaining_budget = 0.0
        remaining_time_pressure = 10.0
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # 0 / 10 = 0.0
        assert score == 0.0

    def test_negative_budget_handled_gracefully(self):
        """Test that negative budget is handled (shouldn't happen, but be safe)."""
        remaining_budget = -100.0
        remaining_time_pressure = 10.0
        
        score = calculate_pressure_score(remaining_budget, remaining_time_pressure)
        
        # max(-100, 0) / 10 = 0 / 10 = 0.0
        assert score == 0.0


class TestRankAdPlacers:
    """Test ad placer ranking."""

    def test_simple_ranking_no_ties(self):
        """Test ranking with distinct pressure scores."""
        eligible_users = ["user_1", "user_2", "user_3"]
        remaining_budget = {
            "user_1": 1000.0,  # High pressure
            "user_2": 500.0,   # Medium pressure
            "user_3": 100.0,   # Low pressure
        }
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # Should be ordered by pressure: user_1 > user_2 > user_3
        assert ranked == ["user_1", "user_2", "user_3"]

    def test_ranking_with_ties_uses_user_id(self):
        """Test that ties are broken by user_id (lexicographic ascending)."""
        eligible_users = ["user_c", "user_a", "user_b"]
        remaining_budget = {
            "user_a": 1000.0,  # Same budget
            "user_b": 1000.0,  # Same budget
            "user_c": 1000.0,  # Same budget
        }
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # All have same pressure, so tie-break by user_id alphabetically
        assert ranked == ["user_a", "user_b", "user_c"]

    def test_ranking_mixed_scores_and_ties(self):
        """Test ranking with some ties and some distinct scores."""
        eligible_users = ["user_a", "user_b", "user_c", "user_d"]
        remaining_budget = {
            "user_a": 1000.0,  # High (tied)
            "user_b": 1000.0,  # High (tied)
            "user_c": 500.0,   # Low (tied)
            "user_d": 500.0,   # Low (tied)
        }
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # user_a, user_b (pressure=100) before user_c, user_d (pressure=50)
        # Within each group, alphabetical order
        assert ranked == ["user_a", "user_b", "user_c", "user_d"]

    def test_empty_eligible_users(self):
        """Test with empty list of eligible users."""
        eligible_users = []
        remaining_budget = {}
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        assert ranked == []

    def test_single_user(self):
        """Test with single eligible user."""
        eligible_users = ["user_1"]
        remaining_budget = {"user_1": 1000.0}
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        assert ranked == ["user_1"]

    def test_user_not_in_budget_dict(self):
        """Test user not in budget dict gets 0 budget."""
        eligible_users = ["user_1", "user_2"]
        remaining_budget = {"user_1": 1000.0}  # user_2 not in dict
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # user_1 has budget, user_2 doesn't, so user_1 first
        assert ranked == ["user_1", "user_2"]


class TestDeterminism:
    """Test deterministic behavior (REQ-DET-002)."""

    def test_ranking_deterministic_no_ties(self):
        """Test ranking produces same result multiple times (no ties)."""
        eligible_users = ["user_1", "user_2", "user_3"]
        remaining_budget = {
            "user_1": 1000.0,
            "user_2": 500.0,
            "user_3": 100.0,
        }
        remaining_time_pressure = 10.0
        
        # Run ranking multiple times
        results = [
            rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
            for _ in range(100)
        ]
        
        # All results should be identical
        assert all(r == results[0] for r in results)

    def test_ranking_deterministic_with_ties(self):
        """Test ranking produces same result with ties (critical test)."""
        eligible_users = ["user_c", "user_a", "user_b"]
        remaining_budget = {
            "user_a": 1000.0,
            "user_b": 1000.0,
            "user_c": 1000.0,
        }
        remaining_time_pressure = 10.0
        
        # Run ranking many times
        results = [
            rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
            for _ in range(100)
        ]
        
        # All results should be identical (alphabetical due to tie-break)
        expected = ["user_a", "user_b", "user_c"]
        assert all(r == expected for r in results)

    def test_input_order_doesnt_matter(self):
        """Test that input order doesn't affect output (determinism)."""
        remaining_budget = {
            "user_1": 500.0,
            "user_2": 1000.0,
            "user_3": 100.0,
        }
        remaining_time_pressure = 10.0
        
        # Try different input orders
        order1 = ["user_1", "user_2", "user_3"]
        order2 = ["user_3", "user_1", "user_2"]
        order3 = ["user_2", "user_3", "user_1"]
        
        rank1 = rank_ad_placers(order1, remaining_budget, remaining_time_pressure)
        rank2 = rank_ad_placers(order2, remaining_budget, remaining_time_pressure)
        rank3 = rank_ad_placers(order3, remaining_budget, remaining_time_pressure)
        
        # All should produce same ranking
        assert rank1 == rank2 == rank3
        # And should be sorted by pressure
        assert rank1 == ["user_2", "user_1", "user_3"]


class TestRankEligibleUsersForBucket:
    """Test the main entry point function."""

    def test_full_ranking_for_bucket(self):
        """Test complete ranking with all parameters."""
        eligible_users = ["user_1", "user_2", "user_3"]
        remaining_budget = {
            "user_1": 1000.0,
            "user_2": 500.0,
            "user_3": 100.0,
        }
        current_time_bucket = pd.Timestamp("2025-01-06T10:00:00Z")
        simulation_end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration_minutes = 60
        
        ranked = rank_eligible_users_for_bucket(
            eligible_users,
            remaining_budget,
            current_time_bucket,
            simulation_end,
            bucket_duration_minutes,
        )
        
        # Should be ranked by pressure
        assert ranked == ["user_1", "user_2", "user_3"]

    def test_ranking_changes_with_time(self):
        """Test that rankings can change as time progresses."""
        # user_1 has more budget, user_2 has less
        eligible_users = ["user_1", "user_2"]
        remaining_budget = {
            "user_1": 200.0,
            "user_2": 150.0,
        }
        simulation_end = pd.Timestamp("2025-01-06T12:00:00Z")
        bucket_duration_minutes = 60
        
        # Early in simulation (lots of time)
        early_bucket = pd.Timestamp("2025-01-06T00:00:00Z")
        early_rank = rank_eligible_users_for_bucket(
            eligible_users,
            remaining_budget,
            early_bucket,
            simulation_end,
            bucket_duration_minutes,
        )
        
        # Late in simulation (little time)
        late_bucket = pd.Timestamp("2025-01-06T11:30:00Z")
        late_rank = rank_eligible_users_for_bucket(
            eligible_users,
            remaining_budget,
            late_bucket,
            simulation_end,
            bucket_duration_minutes,
        )
        
        # In both cases, user_1 should be first (more budget)
        assert early_rank[0] == "user_1"
        assert late_rank[0] == "user_1"


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_all_users_zero_budget(self):
        """Test ranking when all users have zero budget."""
        eligible_users = ["user_a", "user_b", "user_c"]
        remaining_budget = {
            "user_a": 0.0,
            "user_b": 0.0,
            "user_c": 0.0,
        }
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # All have pressure=0, so tie-break by user_id
        assert ranked == ["user_a", "user_b", "user_c"]

    def test_very_small_budget_differences(self):
        """Test with very small budget differences."""
        eligible_users = ["user_1", "user_2"]
        remaining_budget = {
            "user_1": 100.01,
            "user_2": 100.00,
        }
        remaining_time_pressure = 10.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        # user_1 has slightly more budget
        assert ranked[0] == "user_1"

    def test_large_numbers(self):
        """Test with large budget values."""
        eligible_users = ["user_1", "user_2"]
        remaining_budget = {
            "user_1": 1_000_000.0,
            "user_2": 500_000.0,
        }
        remaining_time_pressure = 100.0
        
        ranked = rank_ad_placers(eligible_users, remaining_budget, remaining_time_pressure)
        
        assert ranked == ["user_1", "user_2"]
