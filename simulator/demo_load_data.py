"""
Demo script to show sample parsed objects from data loading.
"""

from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.data_loader import (
    load_factual_impressions,
    load_ad_placer_budgets,
    load_time_bucket_config,
    load_category_metadata,
)

# Path to test fixtures
FIXTURES_DIR = Path(__file__).parent / "tests" / "fixtures"


def demo_load_all():
    """Demonstrate loading all input files and show parsed objects."""
    print("=" * 70)
    print("DEMO: Data Loading and Validation")
    print("=" * 70)
    print()

    # 1. Load Factual Paid Impressions
    print("1. Loading factual_paid_impressions.csv")
    print("-" * 70)
    impressions_df = load_factual_impressions(
        str(FIXTURES_DIR / "valid_factual_paid_impressions.csv")
    )
    print(f"\nLoaded {len(impressions_df)} rows")
    print(f"Columns: {list(impressions_df.columns)}")
    print(f"Data types:\n{impressions_df.dtypes}")
    print(f"\nSample data (first 2 rows):")
    print(impressions_df.head(2))
    print()

    # 2. Load Ad Placer Budgets
    print("2. Loading ad_placer_budgets.csv")
    print("-" * 70)
    budgets_df = load_ad_placer_budgets(
        str(FIXTURES_DIR / "valid_ad_placer_budgets.csv")
    )
    print(f"\nLoaded {len(budgets_df)} rows")
    print(f"Columns: {list(budgets_df.columns)}")
    print(f"Data types:\n{budgets_df.dtypes}")
    print(f"\nSample data:")
    print(budgets_df)
    print()

    # 3. Load Time Bucket Config
    print("3. Loading time_bucket_config.csv")
    print("-" * 70)
    config = load_time_bucket_config(
        str(FIXTURES_DIR / "valid_time_bucket_config.csv")
    )
    print(f"\nLoaded configuration dict:")
    for key, value in config.items():
        print(f"  {key}: {value} (type: {type(value).__name__})")
    print()

    # 4. Load Category Metadata
    print("4. Loading category_metadata.csv")
    print("-" * 70)
    metadata_df = load_category_metadata(
        str(FIXTURES_DIR / "valid_category_metadata.csv")
    )
    print(f"\nLoaded {len(metadata_df)} rows")
    print(f"Columns: {list(metadata_df.columns)}")
    print(f"Data types:\n{metadata_df.dtypes}")
    print(f"\nSample data:")
    print(metadata_df)
    print()

    print("=" * 70)
    print("✓ All files loaded successfully!")
    print("=" * 70)


if __name__ == "__main__":
    demo_load_data()

