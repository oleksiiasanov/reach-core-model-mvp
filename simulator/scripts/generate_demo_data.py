#!/usr/bin/env python3
"""
CLI script to generate synthetic demo data.

Usage:
    python scripts/generate_demo_data.py --output-dir data/inputs/demo
    python scripts/generate_demo_data.py --num-users 50 --num-categories 10 --num-buckets 48
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.demo_data_generator import generate_full_demo_dataset


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic demo data for auction simulation",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/inputs/demo",
        help="Output directory for generated CSV files",
    )
    
    parser.add_argument(
        "--num-users",
        type=int,
        default=20,
        help="Number of ad placers (users)",
    )
    
    parser.add_argument(
        "--num-categories",
        type=int,
        default=5,
        help="Number of categories",
    )
    
    parser.add_argument(
        "--num-buckets",
        type=int,
        default=24,
        help="Number of time buckets",
    )
    
    parser.add_argument(
        "--start-date",
        type=str,
        default="2025-01-06T00:00:00Z",
        help="Start datetime (ISO 8601 format)",
    )
    
    parser.add_argument(
        "--bucket-duration",
        type=int,
        default=60,
        help="Bucket duration in minutes",
    )
    
    parser.add_argument(
        "--budget-min",
        type=float,
        default=100.0,
        help="Minimum budget per user",
    )
    
    parser.add_argument(
        "--budget-max",
        type=float,
        default=1000.0,
        help="Maximum budget per user",
    )
    
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility",
    )
    
    args = parser.parse_args()
    
    # Validate parameters
    if args.num_users < 1:
        print("Error: --num-users must be >= 1", file=sys.stderr)
        sys.exit(1)
    
    if args.num_categories < 1:
        print("Error: --num-categories must be >= 1", file=sys.stderr)
        sys.exit(1)
    
    if args.num_buckets < 1:
        print("Error: --num-buckets must be >= 1", file=sys.stderr)
        sys.exit(1)
    
    if args.budget_min <= 0 or args.budget_max <= 0:
        print("Error: Budget values must be > 0", file=sys.stderr)
        sys.exit(1)
    
    if args.budget_min > args.budget_max:
        print("Error: --budget-min must be <= --budget-max", file=sys.stderr)
        sys.exit(1)
    
    # Generate demo dataset
    try:
        results = generate_full_demo_dataset(
            output_dir=args.output_dir,
            num_users=args.num_users,
            num_categories=args.num_categories,
            num_buckets=args.num_buckets,
            start_date=args.start_date,
            bucket_duration_minutes=args.bucket_duration,
            budget_range=(args.budget_min, args.budget_max),
            seed=args.seed,
        )
        
        print("\n✅ Demo data generation successful!")
        print(f"\nGenerated files in: {args.output_dir}")
        for name, path in results.items():
            if isinstance(path, str):
                print(f"  - {Path(path).name}")
        
        sys.exit(0)
        
    except Exception as e:
        print(f"\n❌ Demo data generation failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

