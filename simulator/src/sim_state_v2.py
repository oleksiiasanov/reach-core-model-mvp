"""
Simulation state management for Campaign-Level Auction Simulator V2.

Manages core simulation state including fixed supply extraction,
price calculation, factual baseline metrics, and campaign budget tracking.

Key changes from V1:
- Campaign-level tracking (not user-level)
- Supply includes ALL impressions (ppv + default)
- Prices calculated from PPV impressions only
- Country and variant dimensions added
"""

from typing import Dict, Tuple, Any, Optional
from decimal import Decimal
from collections import defaultdict
import pandas as pd

from .logger import setup_logger
from .campaign_tracker import Campaign
from .impression_loader import (
    extract_supply_all_impressions,
    extract_ppv_impressions_only,
)

logger = setup_logger(__name__)


class CampaignSimulationState:
    """
    Core simulation state container for campaign-level allocation.
    
    Manages all state required for auction-based allocation simulation:
    - Fixed supply per (hour, category_id, country_id)
    - Price per impression per category
    - Factual baseline metrics per campaign
    - Campaign budget tracking
    """

    def __init__(
        self,
        config: Dict[str, Any],
        country_id: int,
        variant: str,
    ):
        """
        Initialize simulation state.
        
        Args:
            config: Configuration dict from time_bucket_config.csv
            country_id: Country ID for this simulation
            variant: Variant name ('default' or 'cap2')
        """
        self.config = config
        self.country_id = country_id
        self.variant = variant
        
        # Fixed supply: {(hour, category_id): total_impressions}
        # Supply includes ALL impressions (ppv + default)!
        self.fixed_supply: Dict[Tuple[pd.Timestamp, int], int] = {}
        
        # Price per impression: {category_id: price}
        # Calculated from PPV impressions only!
        self.price_per_impression: Dict[int, float] = {}
        
        # Factual baseline: {campaign_id: {metrics}}
        self.factual_baseline: Dict[str, Dict[str, Any]] = {}
        
        # Campaign budget tracking: {campaign_id: remaining_budget}
        self.remaining_budget: Dict[str, float] = {}
        
        # Campaign budget spent: {campaign_id: amount_spent}
        self.budget_spent_simulated: Dict[str, float] = {}
        
        # Campaign budget planned: {campaign_id: budget_planned}
        self.budget_planned: Dict[str, float] = {}
        
        logger.info(
            f"CampaignSimulationState initialized: country={country_id}, variant={variant}"
        )

    def extract_fixed_supply(
        self,
        impressions_df: pd.DataFrame,
    ) -> None:
        """
        Extract and store fixed supply per (hour, category_id).
        
        Supply = ALL impressions (ppv + default), not just ppv!
        This is the total available supply that simulation must redistribute.
        
        Args:
            impressions_df: Impression-level DataFrame (already filtered by country)
        """
        logger.info(
            f"Extracting fixed supply per (hour, category_id) for country {self.country_id}"
        )
        
        # Use helper function to extract supply
        supply_dict = extract_supply_all_impressions(impressions_df)
        
        # Convert to our format: {(hour, category_id): count}
        self.fixed_supply = {}
        for (hour, category_id, country_id), count in supply_dict.items():
            # Verify country matches
            if country_id != self.country_id:
                logger.warning(
                    f"Found impression for country {country_id} in country {self.country_id} data"
                )
                continue
            
            key = (hour, category_id)
            self.fixed_supply[key] = int(count)
        
        # Sort dict by keys for deterministic iteration
        self.fixed_supply = dict(sorted(self.fixed_supply.items()))
        
        logger.info(
            f"✓ Extracted fixed supply for {len(self.fixed_supply)} "
            f"(hour, category_id) combinations"
        )
        
        # Log summary statistics
        total_supply = sum(self.fixed_supply.values())
        logger.info(f"  Total supply across all hours: {total_supply:,} impressions")
        
        # Log breakdown by ppv_label
        ppv_count = len(impressions_df[impressions_df["ppv_label"] == "ppv"])
        default_count = len(impressions_df[impressions_df["ppv_label"] == "default"])
        logger.info(f"  PPV impressions: {ppv_count:,} ({ppv_count/total_supply*100:.1f}%)")
        logger.info(f"  Default impressions: {default_count:,} ({default_count/total_supply*100:.1f}%)")

    def calculate_prices(
        self,
        impressions_df: pd.DataFrame,
        campaigns: list[Campaign],
    ) -> None:
        """
        Calculate price_per_impression per category.
        
        Formula: price = SUM(campaign_spending) / COUNT(ppv_impressions)
        
        IMPORTANT: Only PPV impressions used for price calculation!
        Default impressions are NOT included in price calculation.
        
        Args:
            impressions_df: Impression-level DataFrame (already filtered by country)
            campaigns: List of campaigns for this country
        """
        logger.info("Calculating price per impression per category (PPV impressions only)")
        
        # Extract only PPV impressions
        ppv_impressions = extract_ppv_impressions_only(impressions_df)
        
        # Group by category
        category_prices = {}
        
        for category_id in ppv_impressions["category_id"].unique():
            # Count PPV impressions in this category
            category_ppv = ppv_impressions[
                ppv_impressions["category_id"] == category_id
            ]
            impressions_count = len(category_ppv)
            
            # Get campaigns in this category
            category_campaigns = [
                c for c in campaigns
                if c.category_id == category_id
            ]
            
            # Sum spending from campaigns
            total_spending = sum(
                c.budget_spent_factual for c in category_campaigns
            )
            
            # Calculate price
            if impressions_count > 0:
                price = total_spending / impressions_count
            else:
                # Fallback: use default price if no PPV impressions
                logger.warning(
                    f"Category {category_id} has 0 PPV impressions, "
                    f"using fallback price $0.50"
                )
                price = 0.50
            
            category_prices[category_id] = price
        
        # Sort dict by keys for determinism
        self.price_per_impression = dict(sorted(category_prices.items()))
        
        logger.info(
            f"✓ Calculated prices for {len(self.price_per_impression)} categories"
        )
        
        # Log sample prices
        if self.price_per_impression:
            sample_cat = list(self.price_per_impression.keys())[0]
            sample_price = self.price_per_impression[sample_cat]
            logger.info(
                f"  Sample: category {sample_cat} = ${sample_price:.4f} per impression"
            )

    def compute_factual_baseline(
        self,
        impressions_df: pd.DataFrame,
        campaigns: list[Campaign],
    ) -> None:
        """
        Compute factual baseline metrics per campaign.
        
        Aggregates factual impressions per campaign and calculates:
        - Total impressions per campaign
        - Total spend per campaign (from budget_spent_factual)
        - Budget utilization per campaign
        
        Args:
            impressions_df: Impression-level DataFrame (already filtered by country)
            campaigns: List of campaigns for this country
        """
        logger.info("Computing factual baseline metrics per campaign")
        
        # Create campaign lookup
        campaign_lookup = {c.campaign_id: c for c in campaigns}
        
        # Group impressions by campaign_id
        campaign_groups = impressions_df.groupby("campaign_id", sort=True)
        
        # Build baseline per campaign
        self.factual_baseline = {}
        
        for campaign_id, group in campaign_groups:
            campaign = campaign_lookup.get(campaign_id)
            
            if not campaign:
                logger.warning(f"Campaign {campaign_id} not found in campaigns list")
                continue
            
            # Count impressions
            total_impressions = len(group)
            
            # Get spend from campaign
            total_spend = campaign.budget_spent_factual
            
            # Calculate utilization
            budget_planned = campaign.budget_planned
            budget_utilization = (
                total_spend / budget_planned if budget_planned > 0 else 0.0
            )
            
            # Breakdown by ppv_label
            ppv_count = len(group[group["ppv_label"] == "ppv"])
            default_count = len(group[group["ppv_label"] == "default"])
            
            self.factual_baseline[campaign_id] = {
                "campaign_id": campaign_id,
                "ad_id": campaign.ad_id,
                "user_id": campaign.user_id,
                "category_id": campaign.category_id,
                "total_impressions": total_impressions,
                "ppv_impressions": ppv_count,
                "default_impressions": default_count,
                "total_spend": total_spend,
                "budget_planned": budget_planned,
                "budget_utilization": budget_utilization,
            }
        
        logger.info(
            f"✓ Computed factual baseline for {len(self.factual_baseline)} campaigns"
        )
        
        # Log summary
        total_factual_impressions = sum(
            b["total_impressions"] for b in self.factual_baseline.values()
        )
        total_factual_spend = sum(
            b["total_spend"] for b in self.factual_baseline.values()
        )
        logger.info(
            f"  Total factual impressions: {total_factual_impressions:,}"
        )
        logger.info(
            f"  Total factual spend: ${total_factual_spend:,.2f}"
        )

    def initialize_campaign_budgets(
        self,
        campaigns: list[Campaign],
    ) -> None:
        """
        Initialize campaign budgets.
        
        Args:
            campaigns: List of campaigns for this country
        """
        logger.info("Initializing campaign budgets")
        
        for campaign in campaigns:
            campaign_id = campaign.campaign_id
            budget_planned = float(campaign.budget_planned)
            
            # Store budget tracking
            self.budget_planned[campaign_id] = budget_planned
            self.remaining_budget[campaign_id] = budget_planned
            self.budget_spent_simulated[campaign_id] = 0.0
        
        # Sort dicts for determinism
        self.budget_planned = dict(sorted(self.budget_planned.items()))
        self.remaining_budget = dict(sorted(self.remaining_budget.items()))
        self.budget_spent_simulated = dict(sorted(self.budget_spent_simulated.items()))
        
        logger.info(
            f"✓ Initialized budgets for {len(self.remaining_budget)} campaigns"
        )
        
        # Log summary
        total_budget = sum(self.budget_planned.values())
        logger.info(f"  Total budget planned: ${total_budget:,.2f}")

    def get_time_buckets(self) -> list:
        """
        Get sorted list of time buckets (hours) from fixed supply.
        
        Returns:
            Sorted list of unique hour timestamps
        """
        time_buckets = sorted(set(hour for hour, _ in self.fixed_supply.keys()))
        return time_buckets

    def get_categories_for_hour(self, hour: pd.Timestamp) -> list:
        """
        Get sorted list of categories for a specific hour.
        
        Args:
            hour: Hour timestamp
            
        Returns:
            Sorted list of category IDs for this hour
        """
        categories = sorted([
            cat for h, cat in self.fixed_supply.keys()
            if h == hour
        ])
        return categories

    def get_supply(self, hour: pd.Timestamp, category_id: int) -> int:
        """
        Get fixed supply for a specific (hour, category_id).
        
        Args:
            hour: Hour timestamp
            category_id: Category ID
            
        Returns:
            Number of impressions (supply) for this hour-category
        """
        return self.fixed_supply.get((hour, category_id), 0)

    def get_price(self, category_id: int) -> float:
        """
        Get price per impression for a category.
        
        Args:
            category_id: Category ID
            
        Returns:
            Price per impression
        """
        return self.price_per_impression.get(category_id, 0.0)

    def update_campaign_spend(
        self,
        campaign_id: str,
        spend: float,
    ) -> None:
        """
        Update campaign spend in simulation.
        
        Args:
            campaign_id: Campaign ID
            spend: Amount to add to spent budget
        """
        if campaign_id not in self.budget_spent_simulated:
            logger.warning(f"Campaign {campaign_id} not found in budget tracking")
            return
        
        self.budget_spent_simulated[campaign_id] += spend
        self.remaining_budget[campaign_id] = (
            self.budget_planned[campaign_id] - self.budget_spent_simulated[campaign_id]
        )

