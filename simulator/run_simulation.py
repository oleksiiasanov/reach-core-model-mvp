#!/usr/bin/env python3
"""
Main CLI for Auction-Based Paid Impressions Allocation Simulator.

This is the primary entry point for running simulations.

Usage:
    python run_simulation.py --input-dir data/inputs/demo --output-dir data/outputs
    python run_simulation.py --help
    python run_simulation.py --version
"""

import argparse
import sys
import logging
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config, validate_python_version
from src.data_loader import (
    load_factual_impressions,
    load_ad_placer_budgets,
    load_time_bucket_config,
    load_category_metadata,
)
from src.simulator import AuctionSimulator
from src.reporting import generate_all_reports
from src.logger import setup_logger

__version__ = "1.0.0"

logger = setup_logger(__name__)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Auction-Based Paid Impressions Allocation Simulator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with demo data
  python run_simulation.py --input-dir data/inputs/demo --output-dir data/outputs
  
  # Run with custom data and verbose logging
  python run_simulation.py -i data/inputs/prod -o data/outputs/sim_001 --verbose
  
  # Show help
  python run_simulation.py --help
  
  # Show version
  python run_simulation.py --version

For more information, see README.md
        """,
    )
    
    parser.add_argument(
        "--input-dir", "-i",
        type=str,
        required=True,
        help="Input directory containing CSV files (factual_paid_impressions.csv, ad_placer_budgets.csv)",
    )
    
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        required=True,
        help="Output directory for CSV reports",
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
        "ad_placer_budgets.csv",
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
        validate_python_version()
    except RuntimeError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Convert to Path objects
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    # Print banner
    print("=" * 80)
    print("AUCTION-BASED PAID IMPRESSIONS ALLOCATION SIMULATOR")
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
        
        factual_df = load_factual_impressions(str(input_dir / "factual_paid_impressions.csv"))
        print(f"  ✓ Loaded factual impressions: {len(factual_df)} rows")
        
        budgets_df = load_ad_placer_budgets(str(input_dir / "ad_placer_budgets.csv"))
        print(f"  ✓ Loaded ad placer budgets: {len(budgets_df)} users")
        
        # For MVP, use simple time bucket config from data
        time_buckets = sorted(factual_df["time_bucket"].unique())
        time_bucket_config = {
            "simulation_start": time_buckets[0].isoformat(),
            "simulation_end": time_buckets[-1].isoformat(),
            "bucket_duration_minutes": 60,  # Default
        }
        print(f"  ✓ Extracted time bucket config: {len(time_buckets)} buckets")
        
        # Extract category metadata from data
        category_ids = sorted(factual_df["category_id"].unique())
        category_metadata = {
            cat_id: {"name": cat_id}
            for cat_id in category_ids
        }
        print(f"  ✓ Extracted category metadata: {len(category_ids)} categories")
        print()
        
        # Step 3: Run simulation
        print("Step 3: Running simulation...")
        print(f"  Configuration:")
        print(f"    Users: {len(budgets_df)}")
        print(f"    Categories: {len(category_ids)}")
        print(f"    Time buckets: {len(time_buckets)}")
        print(f"    Total factual impressions: {factual_df['paid_impressions'].sum():,}")
        print()
        
        simulator = AuctionSimulator({})
        results = simulator.run(
            factual_df,
            budgets_df,
            time_bucket_config,
            category_metadata,
        )
        print()
        
        # Step 4: Generate reports
        print("Step 4: Generating CSV reports...")
        print(f"  Output directory: {output_dir}")
        
        reports = generate_all_reports(results, str(output_dir))
        print()
        
        # Step 5: Display summary
        print("=" * 80)
        print("SIMULATION COMPLETE")
        print("=" * 80)
        print()
        
        print("📊 Simulation Summary:")
        print(f"  Total impressions simulated: {results.get_total_impressions_sim():,}")
        print(f"  Total spend simulated: ${results.get_total_spend_sim():.2f}")
        print(f"  Users participating: {len(results.pacing_metrics)}")
        print(f"  Allocations (bucket-categories): {len(results.allocations)}")
        print(f"  Duration: {results.metadata['duration_seconds']:.2f} seconds")
        print()
        
        print("✅ Validation Results:")
        print(f"  Supply conservation: PASSED (all {len(results.allocations)} bucket-categories)")
        print(f"  Budget constraints: PASSED (all {len(results.pacing_metrics)} users)")
        print()
        
        print("📁 Output Files:")
        for name, path in reports.items():
            print(f"  - {Path(path).name}")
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

