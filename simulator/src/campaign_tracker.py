"""
Campaign Tracker for Campaign-Level Auction Simulator V2.

This module manages campaign lifecycle, time windows, and pressure calculations.

Key concepts:
- Campaign: Single ad promotion run with dedicated budget over 24-hour window
- Time Window: start_time = end_day - 24 hours, duration = 24 hours
- Active Campaign: Campaign where start_time <= current_hour < end_time
- Pressure Score: remaining_budget / max(remaining_hours, 1.0)
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd
from src.logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class Campaign:
    """
    Represents a single campaign with 24-hour budget window.
    
    Attributes:
        campaign_id: Unique campaign identifier
        ad_id: Ad identifier
        user_id: Ad placer user ID
        category_id: Category identifier
        country_id: Country identifier (12, 13)
        
        start_time: Campaign start time (calculated: end_day - 24h)
        end_time: Campaign end time (from end_day)
        
        budget_planned: Total budget for this campaign (price_per_day)
        budget_spent_factual: Actual amount spent (from data)
        budget_spent_simulated: Amount spent in simulation (tracked)
        
        is_default: True if budget_planned == 0 (free campaign)
        pressure: Current pressure score (calculated per hour)
    """
    
    campaign_id: str
    ad_id: int
    user_id: int
    category_id: int
    country_id: int
    
    # Time window
    start_time: pd.Timestamp
    end_time: pd.Timestamp
    
    # Budget
    budget_planned: float
    budget_spent_factual: float
    budget_spent_simulated: float = 0.0
    
    # Status
    is_default: bool = False
    pressure: float = 0.0
    
    def __post_init__(self):
        """Validate campaign after initialization."""
        # Ensure end_time > start_time
        if self.end_time <= self.start_time:
            raise ValueError(
                f"Campaign {self.campaign_id}: end_time must be > start_time. "
                f"Got start={self.start_time}, end={self.end_time}"
            )
        
        # Check if campaign duration is ~24 hours (allow small variance)
        duration_hours = (self.end_time - self.start_time).total_seconds() / 3600
        if not (23.5 <= duration_hours <= 24.5):
            logger.warning(
                f"Campaign {self.campaign_id}: duration {duration_hours:.1f}h is not ~24h"
            )
        
        # Set is_default flag
        self.is_default = (self.budget_planned <= 0)
        
        if self.is_default:
            logger.debug(f"Campaign {self.campaign_id}: marked as default (budget=0)")
    
    def is_active(self, current_hour: pd.Timestamp) -> bool:
        """
        Check if campaign is active at given hour.
        
        Args:
            current_hour: Hour to check
            
        Returns:
            True if start_time <= current_hour < end_time
        """
        return self.start_time <= current_hour < self.end_time
    
    def calculate_pressure(self, current_hour: pd.Timestamp) -> float:
        """
        Calculate pressure score for ranking.
        
        Formula:
            if budget_planned > 0:
                pressure = remaining_budget / max(remaining_hours, 1.0)
            else:
                pressure = 0.0  # Default/free campaigns
        
        Args:
            current_hour: Current hour in simulation
            
        Returns:
            Pressure score (higher = more urgent)
        """
        # Default campaigns always have pressure = 0
        if self.is_default:
            self.pressure = 0.0
            return 0.0
        
        # Calculate remaining budget
        remaining_budget = self.budget_planned - self.budget_spent_simulated
        
        # If budget exhausted, pressure = 0
        if remaining_budget <= 0:
            self.pressure = 0.0
            return 0.0
        
        # Calculate remaining hours
        remaining_time = self.end_time - current_hour
        remaining_hours = remaining_time.total_seconds() / 3600
        
        # Avoid division by zero (use minimum 1 hour)
        remaining_hours = max(remaining_hours, 1.0)
        
        # Calculate pressure
        self.pressure = remaining_budget / remaining_hours
        
        return self.pressure
    
    def get_remaining_budget(self) -> float:
        """Get remaining budget for this campaign."""
        return max(0.0, self.budget_planned - self.budget_spent_simulated)
    
    def add_spend(self, amount: float) -> None:
        """
        Add spend to simulated budget.
        
        Args:
            amount: Amount to add
            
        Raises:
            ValueError: If spend would exceed budget
        """
        new_total = self.budget_spent_simulated + amount
        
        if new_total > self.budget_planned + 0.01:  # Allow small floating-point errors
            raise ValueError(
                f"Campaign {self.campaign_id}: spend ${new_total:.2f} "
                f"exceeds budget ${self.budget_planned:.2f}"
            )
        
        self.budget_spent_simulated = new_total
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Campaign(id={self.campaign_id}, ad={self.ad_id}, user={self.user_id}, "
            f"budget=${self.budget_planned:.2f}, spent=${self.budget_spent_simulated:.2f}, "
            f"pressure={self.pressure:.2f}, default={self.is_default})"
        )


# ============================================================================
# CAMPAIGN LOADING
# ============================================================================

def load_campaigns(budgets_df: pd.DataFrame) -> List[Campaign]:
    """
    Load campaigns from campaign_budgets.csv DataFrame.
    
    Calculates start_time = end_day - 24 hours for each campaign.
    
    Args:
        budgets_df: DataFrame with columns:
            - campaign_id (str)
            - ad_id (int)
            - user_id (int)
            - operationdate (date)
            - end_day (datetime)
            - price_per_day (float)
            - spending (float)
            
    Returns:
        List of Campaign objects
    """
    campaigns = []
    
    logger.info(f"Loading campaigns from {len(budgets_df)} rows...")
    
    for idx, row in budgets_df.iterrows():
        # Extract values
        campaign_id = str(row["campaign_id"])
        ad_id = int(row["ad_id"])
        user_id = int(row["user_id"])
        end_day = pd.to_datetime(row["end_day"])
        budget_planned = float(row["price_per_day"])
        budget_spent_factual = float(row["spending"])
        
        # Calculate start_time (24 hours before end_day)
        start_time = end_day - timedelta(hours=24)
        
        # For now, set category_id and country_id to None
        # They will be inferred from impressions data during simulation
        # TODO: Consider adding to budgets CSV if needed
        
        campaign = Campaign(
            campaign_id=campaign_id,
            ad_id=ad_id,
            user_id=user_id,
            category_id=0,  # Will be set from impressions
            country_id=0,   # Will be set from impressions
            start_time=start_time,
            end_time=end_day,
            budget_planned=budget_planned,
            budget_spent_factual=budget_spent_factual,
            budget_spent_simulated=0.0,
        )
        
        campaigns.append(campaign)
    
    logger.info(f"✅ Loaded {len(campaigns)} campaigns")
    logger.info(f"   - Default campaigns: {sum(1 for c in campaigns if c.is_default)}")
    logger.info(f"   - Paid campaigns: {sum(1 for c in campaigns if not c.is_default)}")
    
    return campaigns


def enrich_campaigns_with_impressions(
    campaigns: List[Campaign],
    impressions_df: pd.DataFrame
) -> List[Campaign]:
    """
    Enrich campaigns with category_id and country_id from impressions data.
    
    Args:
        campaigns: List of campaigns to enrich
        impressions_df: DataFrame with impression data
        
    Returns:
        Enriched campaigns
    """
    logger.info("Enriching campaigns with category and country info...")
    
    # Group impressions by campaign_id
    campaign_info = (
        impressions_df
        .groupby("campaign_id")
        .agg({
            "category_id": "first",  # Assume campaign has one category
            "country_id": "first",   # Assume campaign has one country
        })
        .to_dict(orient="index")
    )
    
    enriched_count = 0
    
    for campaign in campaigns:
        if campaign.campaign_id in campaign_info:
            info = campaign_info[campaign.campaign_id]
            campaign.category_id = int(info["category_id"])
            campaign.country_id = int(info["country_id"])
            enriched_count += 1
    
    logger.info(f"✅ Enriched {enriched_count}/{len(campaigns)} campaigns")
    
    return campaigns


# ============================================================================
# CAMPAIGN FILTERING
# ============================================================================

def get_active_campaigns(
    campaigns: List[Campaign],
    hour: pd.Timestamp,
    category_id: Optional[int] = None,
    country_id: Optional[int] = None,
) -> List[Campaign]:
    """
    Get campaigns active at given hour with optional filters.
    
    Args:
        campaigns: All campaigns
        hour: Hour to check
        category_id: Optional category filter
        country_id: Optional country filter
        
    Returns:
        List of active campaigns
    """
    active = []
    
    for campaign in campaigns:
        # Check if active
        if not campaign.is_active(hour):
            continue
        
        # Apply category filter
        if category_id is not None and campaign.category_id != category_id:
            continue
        
        # Apply country filter
        if country_id is not None and campaign.country_id != country_id:
            continue
        
        active.append(campaign)
    
    return active


def get_campaigns_by_user(
    campaigns: List[Campaign],
    user_id: int
) -> List[Campaign]:
    """Get all campaigns for a specific user."""
    return [c for c in campaigns if c.user_id == user_id]


def get_campaigns_by_ad(
    campaigns: List[Campaign],
    ad_id: int
) -> List[Campaign]:
    """Get all campaigns for a specific ad."""
    return [c for c in campaigns if c.ad_id == ad_id]


# ============================================================================
# CAMPAIGN STATISTICS
# ============================================================================

def get_campaign_statistics(campaigns: List[Campaign]) -> Dict:
    """
    Get statistics about campaigns.
    
    Returns:
        Dict with statistics
    """
    if not campaigns:
        return {
            "total_campaigns": 0,
            "paid_campaigns": 0,
            "default_campaigns": 0,
            "total_budget_planned": 0.0,
            "total_budget_spent_factual": 0.0,
            "unique_users": 0,
            "unique_ads": 0,
        }
    
    return {
        "total_campaigns": len(campaigns),
        "paid_campaigns": sum(1 for c in campaigns if not c.is_default),
        "default_campaigns": sum(1 for c in campaigns if c.is_default),
        "total_budget_planned": sum(c.budget_planned for c in campaigns),
        "total_budget_spent_factual": sum(c.budget_spent_factual for c in campaigns),
        "unique_users": len(set(c.user_id for c in campaigns)),
        "unique_ads": len(set(c.ad_id for c in campaigns)),
    }

