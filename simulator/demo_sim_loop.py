"""
Minimal simulation loop demonstration over 2 time buckets.

Shows how SimulationState is used in a basic bucket-by-bucket loop.
This is a stub - actual allocation happens in later tasks.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from src.sim_state import SimulationState
from src.data_loader import (
    load_factual_impressions,
    load_ad_placer_budgets,
)

FIXTURES_DIR = Path(__file__).parent / "tests" / "fixtures"


def run_minimal_simulation_loop():
    """
    Demonstrate minimal simulation loop over 2 time buckets.
    
    This shows:
    1. State initialization
    2. Bucket-by-bucket iteration
    3. Category-by-category processing within each bucket
    4. Supply and budget tracking
    
    Note: Actual allocation logic comes in Tasks 04-06.
    This is just the loop structure with stubs.
    """
    print("=" * 70)
    print("MINIMAL SIMULATION LOOP DEMONSTRATION")
    print("=" * 70)
    print()
    
    # Load input data
    print("Loading input data...")
    factual_df = load_factual_impressions(str(FIXTURES_DIR / "simple_factual.csv"))
    budgets_df = load_ad_placer_budgets(str(FIXTURES_DIR / "simple_budgets.csv"))
    print(f"✓ Loaded {len(factual_df)} impression records")
    print(f"✓ Loaded {len(budgets_df)} budget records")
    print()
    
    # Initialize simulation state
    print("Initializing simulation state...")
    config = {
        "simulation_start": "2025-01-06T00:00:00Z",
        "simulation_end": "2025-01-07T00:00:00Z",
        "bucket_duration_minutes": 60,
    }
    state = SimulationState(config)
    
    # Run state initialization steps
    state.extract_fixed_supply(factual_df)
    state.calculate_prices(factual_df)
    state.compute_factual_baseline(factual_df, budgets_df)
    state.initialize_budgets(budgets_df)
    print("✓ State initialized")
    print()
    
    # Show state summary
    print("State Summary:")
    print(f"  Fixed supply combinations: {len(state.fixed_supply)}")
    print(f"  Price per impression calculated for: {len(state.price_per_impression)} categories")
    print(f"  Factual baseline for: {len(state.factual_baseline)} users")
    print(f"  Budget tracking for: {len(state.remaining_budget)} users")
    print()
    
    # Get time buckets for simulation
    time_buckets = state.get_time_buckets()
    print(f"Time buckets to simulate: {len(time_buckets)}")
    print()
    
    # Main simulation loop: iterate over time buckets
    print("=" * 70)
    print("SIMULATION LOOP")
    print("=" * 70)
    print()
    
    for bucket_idx, time_bucket in enumerate(time_buckets, 1):
        print(f"Time Bucket {bucket_idx}/{len(time_buckets)}: {time_bucket}")
        print("-" * 70)
        
        # Get categories active in this bucket
        categories = state.get_categories_for_bucket(time_bucket)
        print(f"  Categories active: {len(categories)} - {categories}")
        print()
        
        # Process each category in this bucket
        for cat_idx, category_id in enumerate(categories, 1):
            print(f"  Category {cat_idx}/{len(categories)}: {category_id}")
            
            # Get fixed supply for this bucket-category
            available_supply = state.get_supply(time_bucket, category_id)
            print(f"    Available supply: {available_supply} impressions")
            
            # Get price for this category
            price = state.price_per_impression.get(category_id, 0.0)
            print(f"    Price per impression: ${price:.4f}")
            
            # Show budget state
            print(f"    Budget state:")
            for user_id in sorted(state.remaining_budget.keys()):
                remaining = float(state.remaining_budget[user_id])
                print(f"      {user_id}: ${remaining:.2f} remaining")
            
            # STUB: Here is where auction ranking and allocation would happen
            # (Tasks 04-06 will implement this)
            print(f"    [STUB] Auction ranking would happen here (Task 04)")
            print(f"    [STUB] Allocation would happen here (Task 05)")
            print(f"    [STUB] Billing would happen here (Task 06)")
            print()
        
        print()
    
    # Show final state
    print("=" * 70)
    print("FINAL STATE")
    print("=" * 70)
    print()
    print("Budget remaining after simulation:")
    for user_id in sorted(state.remaining_budget.keys()):
        remaining = float(state.remaining_budget[user_id])
        planned = float(state.budget_planned[user_id])
        utilization = (planned - remaining) / planned if planned > 0 else 0
        print(f"  {user_id}:")
        print(f"    Remaining: ${remaining:.2f}")
        print(f"    Utilization: {utilization:.1%}")
    print()
    
    print("=" * 70)
    print("✓ Simulation loop complete (stub)")
    print("=" * 70)
    print()
    print("Next tasks will implement:")
    print("  Task 04: Auction ranking (pressure-based)")
    print("  Task 05: Allocation engine (supply conservation)")
    print("  Task 06: Billing and budget tracking")


if __name__ == "__main__":
    run_minimal_simulation_loop()

