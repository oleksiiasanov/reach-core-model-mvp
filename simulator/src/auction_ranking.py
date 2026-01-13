"""
Pressure-based auction ranking for ad placer allocation.

Implements the core ranking algorithm that determines allocation priority
based on budget pacing pressure. Higher pressure = higher priority.
"""

from typing import List, Dict
from datetime import datetime, timedelta
import pandas as pd

from .logger import setup_logger

logger = setup_logger(__name__)


def calculate_remaining_time_pressure(
    current_time_bucket: pd.Timestamp,
    simulation_end: pd.Timestamp,
    bucket_duration_minutes: int,
) -> float:
    """
    Calculate remaining time pressure component.
    
    Formula: (simulation_end - current_time_bucket) / bucket_duration
    
    Returns the number of buckets remaining, which creates time pressure
    for budget pacing. As time runs out, pressure increases for users
    with remaining budget.
    
    Args:
        current_time_bucket: Current time bucket timestamp
        simulation_end: End of simulation period
        bucket_duration_minutes: Duration of each bucket in minutes
        
    Returns:
        Number of buckets remaining (float). Returns 0 if current >= end.
    """
    # Handle edge case: already at or past simulation end
    if current_time_bucket >= simulation_end:
        return 0.0
    
    # Calculate time remaining in minutes
    time_remaining = simulation_end - current_time_bucket
    time_remaining_minutes = time_remaining.total_seconds() / 60.0
    
    # Convert to bucket units
    buckets_remaining = time_remaining_minutes / bucket_duration_minutes
    
    return float(buckets_remaining)


def calculate_pressure_score(
    remaining_budget: float,
    remaining_time_pressure: float,
) -> float:
    """
    Calculate pressure score for budget pacing.
    
    Formula: remaining_budget / max(remaining_time_pressure, 1)
    
    The max(_, 1) prevents division by zero and ensures a minimum
    denominator. This means users with budget in the last bucket
    still get a finite score.
    
    Interpretation:
    - High score = lots of budget, little time (urgent)
    - Low score = little budget or lots of time (not urgent)
    
    Args:
        remaining_budget: Budget still available for allocation (dollars)
        remaining_time_pressure: Time pressure from calculate_remaining_time_pressure
        
    Returns:
        Pressure score (float). Higher score = higher allocation priority.
    """
    # Use max(_, 1) to avoid division by zero
    # and provide minimum denominator
    denominator = max(remaining_time_pressure, 1.0)
    
    # Calculate pressure score
    # Handle negative budget gracefully (shouldn't happen, but be safe)
    pressure = max(remaining_budget, 0.0) / denominator
    
    return float(pressure)


def rank_ad_placers(
    eligible_users: List[str],
    remaining_budget: Dict[str, float],
    remaining_time_pressure: float,
) -> List[str]:
    """
    Rank ad placers by pressure score with deterministic tie-breaking.
    
    Ranking:
    1. Primary: Pressure score (descending - highest first)
    2. Tie-break: user_id (lexicographic ascending - alphabetical)
    
    This ensures deterministic ordering: same inputs always produce
    same output, satisfying REQ-DET-002.
    
    Args:
        eligible_users: List of user_ids to rank
        remaining_budget: Dict mapping user_id to remaining budget
        remaining_time_pressure: Time pressure from calculate_remaining_time_pressure
        
    Returns:
        Sorted list of user_ids in allocation priority order (highest first).
        Empty list if no eligible users.
    """
    # Handle empty input
    if not eligible_users:
        return []
    
    # Calculate pressure scores for all eligible users
    user_scores = []
    for user_id in eligible_users:
        budget = remaining_budget.get(user_id, 0.0)
        pressure = calculate_pressure_score(budget, remaining_time_pressure)
        user_scores.append((user_id, pressure))
    
    # Sort by:
    # 1. Pressure score descending (negative for descending)
    # 2. user_id ascending (lexicographic)
    sorted_users = sorted(
        user_scores,
        key=lambda x: (-x[1], x[0])  # -pressure, +user_id
    )
    
    # Extract just the user_ids
    ranked_users = [user_id for user_id, _ in sorted_users]
    
    return ranked_users


def rank_eligible_users_for_bucket(
    eligible_users: List[str],
    remaining_budget: Dict[str, float],
    current_time_bucket: pd.Timestamp,
    simulation_end: pd.Timestamp,
    bucket_duration_minutes: int,
) -> List[str]:
    """
    Pure function: Rank eligible users for a specific time bucket.
    
    This is the main entry point for ranking during simulation.
    Combines time pressure calculation with user ranking.
    
    Args:
        eligible_users: List of user_ids eligible for allocation
        remaining_budget: Dict mapping user_id to remaining budget
        current_time_bucket: Current time bucket timestamp
        simulation_end: End of simulation period
        bucket_duration_minutes: Duration of each bucket in minutes
        
    Returns:
        Sorted list of user_ids in allocation priority order.
    """
    # Calculate time pressure for this bucket
    time_pressure = calculate_remaining_time_pressure(
        current_time_bucket,
        simulation_end,
        bucket_duration_minutes,
    )
    
    # Rank users based on pressure
    ranked_users = rank_ad_placers(
        eligible_users,
        remaining_budget,
        time_pressure,
    )
    
    return ranked_users
