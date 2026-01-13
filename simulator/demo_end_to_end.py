"""
End-to-end demonstration: Generate synthetic data → Run simulation → Generate reports.

This demonstrates the complete workflow from data generation to CSV output.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd

from src.demo_data_generator import generate_full_demo_dataset
from src.simulator import AuctionSimulator
from src.reporting import generate_all_reports


def main():
    """Run complete end-to-end demonstration."""
    print("=" * 80)
    print("END-TO-END DEMONSTRATION")
    print("Synthetic Data → Simulation → CSV Reports")
    print("=" * 80)
    print()
    
    # Step 1: Generate synthetic demo data
    print("STEP 1: Generating synthetic demo data...")
    print("-" * 80)
    
    demo_config = {
        "num_users": 15,
        "num_categories": 4,
        "num_buckets": 12,
        "start_date": "2025-01-06T08:00:00Z",
        "bucket_duration_minutes": 60,
        "budget_range": (200.0, 3000.0),  # Higher range to ensure sufficient budget
        "seed": 42,
    }
    
    input_dir = "data/inputs/demo"
    generated = generate_full_demo_dataset(
        output_dir=input_dir,
        **demo_config
    )
    
    print()
    
    # Step 2: Load generated data
    print("STEP 2: Loading generated data...")
    print("-" * 80)
    
    factual_df = pd.read_csv(generated["factual_paid_impressions"])
    factual_df["time_bucket"] = pd.to_datetime(factual_df["time_bucket"])
    
    budgets_df = pd.read_csv(generated["ad_placer_budgets"])
    
    time_bucket_config = generated["time_bucket_config"]
    category_metadata = generated["category_metadata"]
    
    print(f"✓ Loaded factual_paid_impressions: {len(factual_df)} rows")
    print(f"✓ Loaded ad_placer_budgets: {len(budgets_df)} rows")
    print(f"✓ Loaded time_bucket_config: {time_bucket_config}")
    print(f"✓ Loaded category_metadata: {len(category_metadata)} categories")
    print()
    
    # Step 3: Run simulation
    print("STEP 3: Running auction simulation...")
    print("-" * 80)
    
    simulator = AuctionSimulator({"demo_mode": True})
    results = simulator.run(
        factual_df,
        budgets_df,
        time_bucket_config,
        category_metadata,
    )
    
    print()
    
    # Step 4: Generate CSV reports
    print("STEP 4: Generating CSV reports...")
    print("-" * 80)
    
    output_dir = "data/outputs"
    reports = generate_all_reports(results, output_dir)
    
    print()
    
    # Step 5: Display summary
    print("=" * 80)
    print("END-TO-END DEMONSTRATION COMPLETE")
    print("=" * 80)
    print()
    
    print("📊 Simulation Summary:")
    print(f"  Total impressions: {results.get_total_impressions_sim():,}")
    print(f"  Total spend: ${results.get_total_spend_sim():.2f}")
    print(f"  Users: {len(results.pacing_metrics)}")
    print(f"  Allocations: {len(results.allocations)}")
    print()
    
    print("📁 Generated Files:")
    print()
    print("  Input Data (Synthetic):")
    print(f"    {input_dir}/")
    print(f"    ├── factual_paid_impressions.csv ({len(factual_df)} rows)")
    print(f"    └── ad_placer_budgets.csv ({len(budgets_df)} rows)")
    print()
    print("  Output Reports:")
    print(f"    {output_dir}/")
    for name in sorted(reports.keys()):
        file_path = Path(reports[name])
        df = pd.read_csv(file_path)
        print(f"    ├── {file_path.name} ({len(df)} rows)")
    print()
    
    print("✅ All steps completed successfully!")
    print()
    print("Run commands:")
    print(f"  View input data:  cat {input_dir}/factual_paid_impressions.csv | head")
    print(f"  View reports:     cat {output_dir}/comparison_per_user.csv | head")
    print()


if __name__ == "__main__":
    main()

