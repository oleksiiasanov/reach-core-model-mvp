"""
Main simulation orchestrator for Campaign-Level Auction Simulator V2.

Coordinates all simulation components to run multi-country multi-variant
simulation with campaign-level allocation.

Key features:
- Impression-level data processing
- Country segmentation
- Multi-variant execution (default, cap-2)
- Campaign-level allocation
- 20 CSV output files
"""

from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import pandas as pd

from .impression_loader import load_impression_level_data
from .campaign_tracker import load_campaigns, enrich_campaigns_with_impressions, get_active_campaigns
from .country_splitter import split_by_country, validate_country_segmentation
from .variant_executor import VariantExecutor
from .sim_state_v2 import CampaignSimulationState
from .auction_ranking_v2 import rank_eligible_campaigns_for_hour
from .allocation_engine_v2 import allocate_with_result
from .reporting_v2 import generate_all_reports_for_country_variant
from .errors import SimulationError
from .logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class CampaignSimulationResults:
    """
    Complete simulation results for one (country, variant) combination.
    """
    country_id: int
    variant: str
    allocation_results: List
    state: CampaignSimulationState
    campaigns: List
    metadata: Dict


class CampaignAuctionSimulator:
    """
    Main simulation orchestrator for campaign-level auction.
    
    Coordinates the full simulation workflow:
    1. Load impression-level data and campaigns
    2. Split by country
    3. Run both variants per country
    4. Generate 20 CSV reports
    """
    
    def __init__(self, config: Dict):
        """
        Initialize simulator with configuration.
        
        Args:
            config: Configuration dict with simulation parameters
        """
        self.config = config
        logger.info("CampaignAuctionSimulator initialized")
    
    def run(
        self,
        impressions_path: str,
        budgets_path: str,
        time_bucket_config: Dict,
        category_metadata: Optional[Dict] = None,
        countries: Optional[List[int]] = None,
        variants: Optional[List[str]] = None,
    ) -> Dict[Tuple[int, str], CampaignSimulationResults]:
        """
        Run full multi-country multi-variant simulation.
        
        Args:
            impressions_path: Path to factual_paid_impressions.csv
            budgets_path: Path to campaign_budgets.csv
            time_bucket_config: Time bucket configuration
            category_metadata: Optional category metadata
            countries: Optional list of countries to process (default: [12, 13])
            variants: Optional list of variants to run (default: ['default', 'cap2'])
            
        Returns:
            Dict mapping (country_id, variant) -> CampaignSimulationResults
            
        Raises:
            SimulationError: If simulation fails
        """
        logger.info("=" * 70)
        logger.info("STARTING CAMPAIGN-LEVEL AUCTION SIMULATION V2")
        logger.info("=" * 70)
        
        # Default countries and variants
        if countries is None:
            countries = [12, 13]
        if variants is None:
            variants = ["default", "cap2"]
        
        try:
            # Step 1: Load data
            logger.info("Step 1: Loading data...")
            impressions_df = load_impression_level_data(impressions_path, validate=True)
            budgets_df = pd.read_csv(budgets_path, encoding="utf-8")
            campaigns = load_campaigns(budgets_df)
            
            # Enrich campaigns with category and country from impressions
            campaigns = enrich_campaigns_with_impressions(campaigns, impressions_df)
            
            logger.info(f"  Loaded {len(impressions_df):,} impressions")
            logger.info(f"  Loaded {len(campaigns)} campaigns")
            
            # Step 2: Split by country
            logger.info("Step 2: Splitting data by country...")
            split_data = split_by_country(impressions_df, campaigns, countries)
            validate_country_segmentation(split_data)
            
            logger.info(f"  Split into {len(split_data)} countries")
            
            # Step 3: Run simulation for each country and variant
            logger.info("Step 3: Running simulations...")
            all_results = {}
            
            for country_id in countries:
                country_impressions, country_campaigns = split_data[country_id]
                
                logger.info(f"  Processing country {country_id}...")
                
                for variant in variants:
                    logger.info(f"    Running variant '{variant}'...")
                    
                    # Run simulation for this country-variant combination
                    results = self._run_single_simulation(
                        country_impressions=country_impressions,
                        campaigns=country_campaigns,
                        country_id=country_id,
                        variant=variant,
                        time_bucket_config=time_bucket_config,
                    )
                    
                    all_results[(country_id, variant)] = results
                    
                    logger.info(
                        f"    ✓ Variant '{variant}' complete: "
                        f"{len(results.allocation_results)} allocations"
                    )
            
            logger.info("=" * 70)
            logger.info(f"SIMULATION COMPLETE: {len(all_results)} combinations")
            logger.info("=" * 70)
            
            return all_results
            
        except Exception as e:
            logger.error(f"Simulation failed: {e}", exc_info=True)
            raise SimulationError(f"Simulation failed: {e}") from e
    
    def _run_single_simulation(
        self,
        country_impressions: pd.DataFrame,
        campaigns: List,
        country_id: int,
        variant: str,
        time_bucket_config: Dict,
    ) -> CampaignSimulationResults:
        """
        Run simulation for one (country, variant) combination.
        
        Args:
            country_impressions: Impressions for this country
            campaigns: Campaigns for this country
            country_id: Country ID
            variant: Variant name ('default' or 'cap2')
            time_bucket_config: Time bucket configuration
            
        Returns:
            CampaignSimulationResults
        """
        # Initialize state
        state = CampaignSimulationState(
            config=time_bucket_config,
            country_id=country_id,
            variant=variant,
        )
        
        # Extract supply and calculate prices
        state.extract_fixed_supply(country_impressions)
        state.calculate_prices(country_impressions, campaigns)
        state.compute_factual_baseline(country_impressions, campaigns)
        state.initialize_campaign_budgets(campaigns)
        
        # Create variant executor
        variant_executor = VariantExecutor(variant)
        
        # Get time buckets
        time_buckets = state.get_time_buckets()
        
        # Run hour-by-hour simulation
        allocation_results = []
        
        for hour in time_buckets:
            # Reset variant executor for new hour
            variant_executor.reset_for_hour()
            
            # Get categories for this hour
            categories = state.get_categories_for_hour(hour)
            
            for category_id in categories:
                # Get active campaigns for this hour and category
                active_campaigns = get_active_campaigns(
                    campaigns,
                    hour,
                    category_id=category_id,
                    country_id=country_id,
                )
                
                if not active_campaigns:
                    continue
                
                # Rank campaigns by pressure
                ranked_campaigns = rank_eligible_campaigns_for_hour(
                    active_campaigns,
                    hour,
                )
                
                # Apply variant filter (cap-2 if needed)
                eligible_campaigns = variant_executor.apply_cap_filter(ranked_campaigns)
                
                # Get supply and price
                supply = state.get_supply(hour, category_id)
                price = state.get_price(category_id)
                
                # Allocate impressions
                result = allocate_with_result(
                    ranked_campaigns=eligible_campaigns,
                    available_supply=supply,
                    price=price,
                    remaining_budget=state.remaining_budget,
                    hour=hour,
                    category_id=category_id,
                    cap_enforcer=variant_executor.cap_enforcer,
                )
                
                allocation_results.append(result)
                
                # Update campaign spend in state
                for campaign_id, impressions in result.allocations.items():
                    spend = impressions * price
                    state.update_campaign_spend(campaign_id, spend)
        
        # Build results
        metadata = {
            "country_id": country_id,
            "variant": variant,
            "total_impressions": sum(
                sum(r.allocations.values()) for r in allocation_results
            ),
            "total_campaigns": len(campaigns),
            "total_hours": len(time_buckets),
        }
        
        return CampaignSimulationResults(
            country_id=country_id,
            variant=variant,
            allocation_results=allocation_results,
            state=state,
            campaigns=campaigns,
            metadata=metadata,
        )
    
    def generate_reports(
        self,
        all_results: Dict[Tuple[int, str], CampaignSimulationResults],
        output_dir: str,
    ) -> Dict[Tuple[int, str], Dict[str, str]]:
        """
        Generate all 20 CSV reports.
        
        Args:
            all_results: Results from run() method
            output_dir: Base output directory
            
        Returns:
            Dict mapping (country_id, variant) -> {report_name: path}
        """
        from pathlib import Path
        from .reporting_v2 import generate_all_reports_multi_country_variant
        
        base_output_dir = Path(output_dir)
        
        # Prepare data for reporting
        reporting_data = {}
        for (country_id, variant), results in all_results.items():
            reporting_data[(country_id, variant)] = {
                "allocation_results": results.allocation_results,
                "state": results.state,
                "campaigns": results.campaigns,
            }
        
        # Generate all reports
        all_reports = generate_all_reports_multi_country_variant(
            all_results=reporting_data,
            base_output_dir=base_output_dir,
        )
        
        return all_reports

