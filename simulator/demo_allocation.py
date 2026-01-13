"""
Demonstration of allocation engine with supply conservation proof.

Shows how impressions are allocated to users while strictly conserving
the total supply (paid_impressions_sim == paid_impressions_fact).
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from datetime import datetime
from src.allocation_engine import (
    allocate_impressions_for_bucket_category,
    validate_supply_conservation,
    allocate_with_result,
)
from src.auction_ranking import rank_ad_placers


def demo_allocation_conservation():
    """
    Demonstrate allocation with supply conservation for one bucket-category.
    
    Proves:
    - sum(paid_impressions_sim) == paid_impressions_fact
    - Budget constraints respected
    - Ranking order preserved
    """
    print("=" * 70)
    print("ALLOCATION ENGINE - SUPPLY CONSERVATION PROOF")
    print("=" * 70)
    print()
    
    # Bucket-Category Context
    time_bucket = datetime(2025, 1, 6, 10, 0, 0)
    category_id = "cat_transport"
    
    print(f"Bucket-Category: {time_bucket} | {category_id}")
    print()
    
    # Factual Supply (from historical data)
    paid_impressions_fact = 1000
    print(f"📊 Factual Paid Impressions (from data): {paid_impressions_fact}")
    print(f"   ⚠️  This number is FIXED and must be conserved in simulation")
    print()
    
    # Price per impression (calculated from factual data)
    price_per_impression = 0.50  # $0.50 per impression
    print(f"💵 Price per Impression: ${price_per_impression:.2f}")
    print()
    
    # Ad Placers with Budgets and Pressure
    users_data = {
        "user_alice": {
            "budget": 300.0,
            "pressure_score": 150.0,
            "description": "High pressure, medium budget"
        },
        "user_bob": {
            "budget": 500.0,
            "pressure_score": 125.0,
            "description": "Medium pressure, high budget"
        },
        "user_charlie": {
            "budget": 200.0,
            "pressure_score": 100.0,
            "description": "Medium pressure, low budget"
        },
        "user_diana": {
            "budget": 100.0,
            "pressure_score": 50.0,
            "description": "Low pressure, low budget"
        },
    }
    
    print("👥 Ad Placers (Before Allocation):")
    print("-" * 70)
    print(f"{'User ID':<15} {'Budget':<12} {'Pressure':<12} {'Max Afford':<12}")
    print("-" * 70)
    
    for user_id, data in sorted(users_data.items(), key=lambda x: -x[1]["pressure_score"]):
        budget = data["budget"]
        pressure = data["pressure_score"]
        max_afford = int(budget / price_per_impression)
        print(f"{user_id:<15} ${budget:<11.2f} {pressure:<12.1f} {max_afford:<12}")
    
    print()
    
    # Step 1: Rank users by pressure
    print("=" * 70)
    print("STEP 1: Rank Users by Pressure Score")
    print("=" * 70)
    print()
    
    remaining_budget = {u: data["budget"] for u, data in users_data.items()}
    eligible_users = list(users_data.keys())
    
    # Manual ranking for demo (in real sim, this comes from auction_ranking)
    ranked_users = sorted(
        eligible_users,
        key=lambda u: (-users_data[u]["pressure_score"], u)
    )
    
    print("Ranking (Highest Priority First):")
    for rank, user_id in enumerate(ranked_users, 1):
        pressure = users_data[user_id]["pressure_score"]
        budget = users_data[user_id]["budget"]
        print(f"  {rank}. {user_id:<15} (pressure: {pressure:.1f}, budget: ${budget:.2f})")
    
    print()
    
    # Step 2: Allocate impressions
    print("=" * 70)
    print("STEP 2: Allocate Impressions")
    print("=" * 70)
    print()
    
    print(f"Available Supply: {paid_impressions_fact} impressions")
    print(f"Price: ${price_per_impression:.2f} per impression")
    print()
    print("Allocation Process:")
    print("-" * 70)
    
    # Make a copy for allocation (to preserve original for display)
    remaining_budget_copy = remaining_budget.copy()
    
    allocations = allocate_impressions_for_bucket_category(
        ranked_users=ranked_users,
        available_supply=paid_impressions_fact,
        price=price_per_impression,
        remaining_budget=remaining_budget_copy,
    )
    
    print()
    
    # Step 3: Display Results
    print("=" * 70)
    print("STEP 3: Allocation Results")
    print("=" * 70)
    print()
    
    print(f"{'User ID':<15} {'Allocated':<12} {'Cost':<12} {'Budget Before':<15} {'Budget After':<15}")
    print("-" * 70)
    
    total_allocated = 0
    total_cost = 0.0
    
    for user_id in ranked_users:
        if user_id in allocations:
            allocated = allocations[user_id]
            cost = allocated * price_per_impression
            budget_before = remaining_budget[user_id]
            budget_after = remaining_budget_copy[user_id]
            
            print(
                f"{user_id:<15} {allocated:<12} "
                f"${cost:<11.2f} ${budget_before:<14.2f} ${budget_after:<14.2f}"
            )
            
            total_allocated += allocated
            total_cost += cost
        else:
            print(f"{user_id:<15} {'0':<12} {'$0.00':<12} {'N/A':<15} {'N/A':<15}")
    
    print("-" * 70)
    print(f"{'TOTAL':<15} {total_allocated:<12} ${total_cost:<11.2f}")
    print()
    
    # Step 4: Supply Conservation Proof
    print("=" * 70)
    print("STEP 4: SUPPLY CONSERVATION PROOF")
    print("=" * 70)
    print()
    
    print("Supply Conservation Check:")
    print(f"  📊 Factual Paid Impressions:   {paid_impressions_fact:>6}")
    print(f"  🔄 Simulated Paid Impressions: {total_allocated:>6}")
    print(f"  ➖ Delta:                       {total_allocated - paid_impressions_fact:>6}")
    print()
    
    if total_allocated == paid_impressions_fact:
        print("  ✅ SUPPLY CONSERVED: sum(allocated) == factual_supply")
        print()
        print("  🎯 This proves:")
        print("     - Total impressions unchanged")
        print("     - Only redistribution occurred")
        print("     - No impressions created or lost")
    else:
        print(f"  ❌ SUPPLY NOT CONSERVED")
        print(f"     Difference: {total_allocated - paid_impressions_fact}")
    
    print()
    
    # Step 5: Budget Constraints Check
    print("=" * 70)
    print("STEP 5: BUDGET CONSTRAINTS CHECK")
    print("=" * 70)
    print()
    
    budget_violations = []
    for user_id in ranked_users:
        if remaining_budget_copy[user_id] < -0.01:  # Small epsilon for float
            budget_violations.append(user_id)
    
    if not budget_violations:
        print("  ✅ BUDGET CONSTRAINTS SATISFIED")
        print("     - No user spent more than their budget")
        print("     - All remaining budgets >= 0")
    else:
        print(f"  ❌ BUDGET VIOLATIONS: {budget_violations}")
    
    print()
    
    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print()
    print(f"Bucket-Category:         {time_bucket} | {category_id}")
    print(f"Factual Supply:          {paid_impressions_fact} impressions")
    print(f"Simulated Allocation:    {total_allocated} impressions")
    print(f"Conservation Status:     {'✅ PASSED' if total_allocated == paid_impressions_fact else '❌ FAILED'}")
    print(f"Budget Constraints:      {'✅ PASSED' if not budget_violations else '❌ FAILED'}")
    print(f"Total Cost:              ${total_cost:.2f}")
    print(f"Users Allocated:         {len(allocations)}/{len(ranked_users)}")
    print()
    
    # Validation using built-in function
    try:
        validate_supply_conservation(allocations, paid_impressions_fact)
        print("✅ validate_supply_conservation() PASSED")
    except Exception as e:
        print(f"❌ validate_supply_conservation() FAILED: {e}")
    
    print()


def demo_insufficient_budget_scenario():
    """
    Demonstrate what happens when total budget is insufficient.
    
    This scenario should raise SupplyConservationError because
    supply cannot be fully allocated.
    """
    print("=" * 70)
    print("SCENARIO: Insufficient Budget (Expected to Fail)")
    print("=" * 70)
    print()
    
    ranked_users = ["user_1", "user_2"]
    available_supply = 1000
    price = 1.0
    remaining_budget = {
        "user_1": 300.0,  # Can afford 300
        "user_2": 200.0,  # Can afford 200
    }
    # Total affordable = 500, but supply = 1000
    
    print(f"Supply Available: {available_supply}")
    print(f"Total Budget: ${sum(remaining_budget.values()):.2f}")
    print(f"Max Affordable: {int(sum(remaining_budget.values()) / price)}")
    print()
    
    try:
        allocations = allocate_impressions_for_bucket_category(
            ranked_users,
            available_supply,
            price,
            remaining_budget,
        )
        print("❌ ERROR: Should have raised SupplyConservationError")
    except Exception as e:
        print(f"✅ Correctly raised exception:")
        print(f"   {type(e).__name__}: {e}")
    
    print()


if __name__ == "__main__":
    demo_allocation_conservation()
    print()
    demo_insufficient_budget_scenario()

