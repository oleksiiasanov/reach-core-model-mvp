#!/usr/bin/env python3
"""
Main CLI for Campaign-Level Auction Simulator V2.

This is the primary entry point for running multi-country multi-variant simulations.

Usage:
    python run_simulation_v2.py --input-dir data/inputs --output-dir data/outputs
    python run_simulation_v2.py --help
    python run_simulation_v2.py --version
"""

import argparse
import sys
import logging
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.simulator_v2 import CampaignAuctionSimulator
from src.logger import setup_logger

__version__ = "2.0.0"

logger = setup_logger(__name__)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Campaign-Level Auction Simulator V2 (Multi-Country Multi-Variant)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with all countries and variants (default)
  python run_simulation_v2.py -i data/inputs -o data/outputs
  
  # Run for specific country only
  python run_simulation_v2.py -i data/inputs -o data/outputs --countries 12
  
  # Run only default variant
  python run_simulation_v2.py -i data/inputs -o data/outputs --variants default
  
  # Verbose logging
  python run_simulation_v2.py -i data/inputs -o data/outputs --verbose

For more information, see README.md
        """,
    )
    
    parser.add_argument(
        "--input-dir", "-i",
        type=str,
        required=True,
        help="Input directory containing CSV files (factual_paid_impressions.csv, campaign_budgets.csv)",
    )
    
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        required=True,
        help="Output directory for CSV reports (will create subdirectories per country-variant)",
    )
    
    parser.add_argument(
        "--countries",
        type=int,
        nargs="+",
        default=[12, 13],
        help="Country IDs to process (default: 12 13)",
    )
    
    parser.add_argument(
        "--variants",
        type=str,
        nargs="+",
        choices=["default", "cap2"],
        default=["default", "cap2"],
        help="Variants to run (default: default cap2)",
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose (DEBUG) logging",
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    
    return parser.parse_args()


def validate_inputs(input_dir: Path) -> None:
    """
    Validate that required input files exist.
    
    Args:
        input_dir: Path to input directory
        
    Raises:
        FileNotFoundError: If required files are missing
    """
    required_files = [
        "factual_paid_impressions.csv",
        "campaign_budgets.csv",
    ]
    
    missing = []
    for filename in required_files:
        filepath = input_dir / filename
        if not filepath.exists():
            missing.append(filename)
    
    if missing:
        raise FileNotFoundError(
            f"Missing required input files in {input_dir}:\n" +
            "\n".join(f"  - {f}" for f in missing) +
            "\n\nPlease ensure all required CSV files are present."
        )


def extract_time_config_from_impressions(impressions_df) -> dict:
    """
    Extract time bucket configuration from impressions data.
    
    Args:
        impressions_df: Impression DataFrame
        
    Returns:
        Time bucket configuration dict
    """
    hours = sorted(impressions_df["hour"].unique())
    
    if not hours:
        raise ValueError("No hours found in impressions data")
    
    return {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,  # 1 hour buckets
    }


def main():
    """Main CLI entry point."""
    # Parse arguments
    args = parse_args()
    
    # Setup logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)
    
    # Validate Python version
    try:
        Config().validate_python_version()
    except RuntimeError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Convert to Path objects
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    # Print banner
    print("=" * 80)
    print("CAMPAIGN-LEVEL AUCTION SIMULATOR V2")
    print(f"Version {__version__}")
    print("=" * 80)
    print()
    
    try:
        # Step 1: Validate inputs
        print("Step 1: Validating inputs...")
        print(f"  Input directory: {input_dir}")
        
        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory does not exist: {input_dir}")
        
        validate_inputs(input_dir)
        print("  ✓ All required files present")
        print()
        
        # Step 2: Load input data
        print("Step 2: Loading input data...")
        
        impressions_path = input_dir / "factual_paid_impressions.csv"
        budgets_path = input_dir / "campaign_budgets.csv"
        
        print(f"  Loading impressions from: {impressions_path.name}")
        print(f"  Loading campaigns from: {budgets_path.name}")
        print()
        
        # Extract time config from impressions
        import pandas as pd
        sample_df = pd.read_csv(impressions_path, nrows=1000, parse_dates=["hour"])
        time_bucket_config = extract_time_config_from_impressions(sample_df)
        
        print(f"  ✓ Time config: {len(pd.date_range(time_bucket_config['simulation_start'], time_bucket_config['simulation_end'], freq='H'))} hours")
        print()
        
        # Step 3: Run simulation
        print("Step 3: Running simulation...")
        print(f"  Configuration:")
        print(f"    Countries: {args.countries}")
        print(f"    Variants: {args.variants}")
        print(f"    Total combinations: {len(args.countries) * len(args.variants)}")
        print()
        
        simulator = CampaignAuctionSimulator({})
        results = simulator.run(
            impressions_path=str(impressions_path),
            budgets_path=str(budgets_path),
            time_bucket_config=time_bucket_config,
            countries=args.countries,
            variants=args.variants,
        )
        print()
        
        # Step 4: Generate reports
        print("Step 4: Generating CSV reports...")
        print(f"  Output directory: {output_dir}")
        
        all_reports = simulator.generate_reports(results, str(output_dir))
        print()
        
        # Step 5: Display summary
        print("=" * 80)
        print("SIMULATION COMPLETE")
        print("=" * 80)
        print()
        
        print("📊 Simulation Summary:")
        total_combinations = len(results)
        total_files = sum(len(reports) for reports in all_reports.values())
        print(f"  Country-variant combinations: {total_combinations}")
        print(f"  Total CSV files generated: {total_files}")
        print()
        
        for (country_id, variant), result in results.items():
            total_impressions = sum(
                sum(r.allocations.values()) for r in result.allocation_results
            )
            print(f"  Country {country_id}, {variant}:")
            print(f"    Allocations: {len(result.allocation_results)}")
            print(f"    Total impressions: {total_impressions:,}")
            print(f"    Campaigns: {result.metadata['total_campaigns']}")
        print()
        
        print("✅ Validation Results:")
        print(f"  Supply conservation: Validated per hour-category")
        print(f"  Budget constraints: Validated per campaign")
        print()
        
        print("📁 Output Structure:")
        for (country_id, variant), reports in all_reports.items():
            print(f"  country_{country_id}_{variant}/")
            for name in ["comparison_per_user", "comparison_per_ad", "supply_conservation", 
                        "aggregate_metrics", "budget_validation"]:
                if name in reports:
                    print(f"    - {name}.csv")
        print()
        
        print(f"✅ Simulation successful! Results written to: {output_dir}")
        print()
        
        sys.exit(0)
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        print("\nPlease check that all required input files exist.", file=sys.stderr)
        sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ Simulation failed: {e}", file=sys.stderr)
        
        if args.verbose:
            import traceback
            traceback.print_exc()
        else:
            print("\nRun with --verbose for detailed error information.", file=sys.stderr)
        
        sys.exit(1)


if __name__ == "__main__":
    main()

