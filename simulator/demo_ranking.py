"""
Demonstration of pressure-based auction ranking with 3 users.

Shows how users are ranked based on budget pacing pressure
and deterministic tie-breaking.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
from src.auction_ranking import (
    calculate_remaining_time_pressure,
    calculate_pressure_score,
    rank_eligible_users_for_bucket,
)


def demo_ranking_3_users():
    """
    Demonstrate ranking algorithm with 3 users at different time points.
    
    Shows:
    - Pressure calculation
    - Ranking based on pressure
    - How rankings change over time
    - Deterministic tie-breaking
    """
    print("=" * 70)
    print("PRESSURE-BASED AUCTION RANKING DEMONSTRATION")
    print("=" * 70)
    print()
    
    # Define 3 users with different budget situations
    users = {
        "user_alice": {
            "budget": 1000.0,
            "description": "High budget, should get high priority"
        },
        "user_bob": {
            "budget": 500.0,
            "description": "Medium budget"
        },
        "user_charlie": {
            "budget": 200.0,
            "description": "Low budget, but still eligible"
        },
    }
    
    print("User Budget Setup:")
    print("-" * 70)
    for user_id, info in sorted(users.items()):
        print(f"  {user_id}: ${info['budget']:.2f} - {info['description']}")
    print()
    
    # Simulation parameters
    simulation_end = pd.Timestamp("2025-01-06T12:00:00Z")
    bucket_duration_minutes = 60
    
    print("Simulation Parameters:")
    print(f"  Simulation end: {simulation_end}")
    print(f"  Bucket duration: {bucket_duration_minutes} minutes")
    print()
    
    # Scenario 1: Early in simulation (lots of time)
    print("=" * 70)
    print("SCENARIO 1: Early in Simulation (Lots of Time)")
    print("=" * 70)
    print()
    
    current_bucket_1 = pd.Timestamp("2025-01-06T08:00:00Z")
    print(f"Current time bucket: {current_bucket_1}")
    print()
    
    # Calculate time pressure
    time_pressure_1 = calculate_remaining_time_pressure(
        current_bucket_1,
        simulation_end,
        bucket_duration_minutes,
    )
    print(f"Remaining time pressure: {time_pressure_1:.2f} buckets")
    print()
    
    # Calculate and show pressure scores for each user
    print("Pressure Scores:")
    print("-" * 70)
    scores_1 = {}
    for user_id, info in sorted(users.items()):
        budget = info["budget"]
        pressure = calculate_pressure_score(budget, time_pressure_1)
        scores_1[user_id] = pressure
        print(f"  {user_id}:")
        print(f"    Budget: ${budget:.2f}")
        print(f"    Pressure: {pressure:.2f}")
        print(f"    Formula: {budget:.2f} / max({time_pressure_1:.2f}, 1) = {pressure:.2f}")
    print()
    
    # Rank users
    eligible_users_1 = list(users.keys())
    remaining_budget_1 = {u: users[u]["budget"] for u in users}
    
    ranked_1 = rank_eligible_users_for_bucket(
        eligible_users_1,
        remaining_budget_1,
        current_bucket_1,
        simulation_end,
        bucket_duration_minutes,
    )
    
    print("Ranking (Highest Priority First):")
    print("-" * 70)
    for rank, user_id in enumerate(ranked_1, 1):
        pressure = scores_1[user_id]
        print(f"  {rank}. {user_id} (pressure: {pressure:.2f})")
    print()
    
    # Scenario 2: Late in simulation (little time)
    print("=" * 70)
    print("SCENARIO 2: Late in Simulation (Little Time)")
    print("=" * 70)
    print()
    
    current_bucket_2 = pd.Timestamp("2025-01-06T11:00:00Z")
    print(f"Current time bucket: {current_bucket_2}")
    print()
    
    # Calculate time pressure
    time_pressure_2 = calculate_remaining_time_pressure(
        current_bucket_2,
        simulation_end,
        bucket_duration_minutes,
    )
    print(f"Remaining time pressure: {time_pressure_2:.2f} buckets")
    print("⚠️  Much less time remaining!")
    print()
    
    # Calculate and show pressure scores
    print("Pressure Scores:")
    print("-" * 70)
    scores_2 = {}
    for user_id, info in sorted(users.items()):
        budget = info["budget"]
        pressure = calculate_pressure_score(budget, time_pressure_2)
        scores_2[user_id] = pressure
        print(f"  {user_id}:")
        print(f"    Budget: ${budget:.2f}")
        print(f"    Pressure: {pressure:.2f} (increased from {scores_1[user_id]:.2f})")
        print(f"    Formula: {budget:.2f} / max({time_pressure_2:.2f}, 1) = {pressure:.2f}")
    print()
    
    # Rank users
    ranked_2 = rank_eligible_users_for_bucket(
        eligible_users_1,
        remaining_budget_1,
        current_bucket_2,
        simulation_end,
        bucket_duration_minutes,
    )
    
    print("Ranking (Highest Priority First):")
    print("-" * 70)
    for rank, user_id in enumerate(ranked_2, 1):
        pressure = scores_2[user_id]
        print(f"  {rank}. {user_id} (pressure: {pressure:.2f})")
    print()
    
    # Scenario 3: Tie-breaking demonstration
    print("=" * 70)
    print("SCENARIO 3: Tie-Breaking (Users with Same Budget)")
    print("=" * 70)
    print()
    
    tied_users = {
        "user_zebra": {"budget": 500.0},
        "user_alpha": {"budget": 500.0},
        "user_mike": {"budget": 500.0},
    }
    
    print("Three users with identical budgets:")
    for user_id, info in sorted(tied_users.items()):
        print(f"  {user_id}: ${info['budget']:.2f}")
    print()
    
    current_bucket_3 = pd.Timestamp("2025-01-06T10:00:00Z")
    time_pressure_3 = calculate_remaining_time_pressure(
        current_bucket_3,
        simulation_end,
        bucket_duration_minutes,
    )
    
    print(f"Time pressure: {time_pressure_3:.2f} buckets")
    print()
    
    # All have same pressure
    print("Pressure Scores (All Equal):")
    print("-" * 70)
    for user_id in sorted(tied_users.keys()):
        budget = tied_users[user_id]["budget"]
        pressure = calculate_pressure_score(budget, time_pressure_3)
        print(f"  {user_id}: {pressure:.2f}")
    print()
    
    # Rank - should use alphabetical tie-break
    eligible_users_3 = list(tied_users.keys())
    remaining_budget_3 = {u: tied_users[u]["budget"] for u in tied_users}
    
    ranked_3 = rank_eligible_users_for_bucket(
        eligible_users_3,
        remaining_budget_3,
        current_bucket_3,
        simulation_end,
        bucket_duration_minutes,
    )
    
    print("Ranking (Tie-Broken by user_id Alphabetically):")
    print("-" * 70)
    for rank, user_id in enumerate(ranked_3, 1):
        print(f"  {rank}. {user_id} (deterministic tie-break)")
    print()
    print("✓ user_alpha comes before user_mike comes before user_zebra")
    print()
    
    # Summary
    print("=" * 70)
    print("KEY INSIGHTS")
    print("=" * 70)
    print()
    print("1. Pressure Score Formula:")
    print("   pressure = remaining_budget / max(remaining_time_pressure, 1)")
    print()
    print("2. Higher Pressure = Higher Priority:")
    print("   - More budget + less time = urgency to spend")
    print("   - Less budget + more time = no urgency")
    print()
    print("3. Pressure Increases as Time Runs Out:")
    print(f"   - Early (4 buckets): user_alice pressure = {scores_1['user_alice']:.2f}")
    print(f"   - Late (1 bucket): user_alice pressure = {scores_2['user_alice']:.2f}")
    print()
    print("4. Deterministic Tie-Breaking:")
    print("   - When pressure scores are equal, use user_id alphabetically")
    print("   - Ensures same inputs → same outputs (REQ-DET-002)")
    print()
    print("5. Ranking is Pure Function:")
    print("   - Same inputs always produce same ranking")
    print("   - No randomness, no hash ordering")
    print()


if __name__ == "__main__":
    demo_ranking_3_users()

