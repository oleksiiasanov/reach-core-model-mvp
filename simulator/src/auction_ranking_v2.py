"""
Pressure-based auction ranking for campaign-level allocation (V2).

Implements the core ranking algorithm that determines allocation priority
based on campaign budget pacing pressure. Higher pressure = higher priority.

Key changes from V1:
- Works with Campaign objects (not user_ids)
- Uses Campaign.calculate_pressure() method
- Default campaigns (budget=0) have pressure=0 (lowest priority)
- Tie-breaking by campaign_id
"""

from typing import List
import pandas as pd

from .logger import setup_logger
from .campaign_tracker import Campaign

logger = setup_logger(__name__)


def rank_campaigns(
    eligible_campaigns: List[Campaign],
    current_hour: pd.Timestamp,
) -> List[Campaign]:
    """
    Rank campaigns by pressure score with deterministic tie-breaking.
    
    Ranking:
    1. Primary: Pressure score (descending - highest first)
    2. Tie-break: campaign_id (lexicographic ascending)
    
    Default campaigns (budget=0) always have pressure=0 and rank lowest.
    
    This ensures deterministic ordering: same inputs always produce
    same output.
    
    Args:
        eligible_campaigns: List of Campaign objects to rank
        current_hour: Current hour in simulation
        
    Returns:
        Sorted list of Campaign objects in allocation priority order (highest first).
        Empty list if no eligible campaigns.
    """
    # Handle empty input
    if not eligible_campaigns:
        return []
    
    # Calculate pressure scores for all eligible campaigns
    campaign_scores = []
    for campaign in eligible_campaigns:
        # Use campaign's own pressure calculation
        pressure = campaign.calculate_pressure(current_hour)
        campaign_scores.append((campaign, pressure))
    
    # Sort by:
    # 1. Pressure score descending (negative for descending)
    # 2. campaign_id ascending (lexicographic)
    sorted_campaigns = sorted(
        campaign_scores,
        key=lambda x: (-x[1], x[0].campaign_id)  # -pressure, +campaign_id
    )
    
    # Extract just the Campaign objects
    ranked_campaigns = [campaign for campaign, _ in sorted_campaigns]
    
    return ranked_campaigns


def rank_eligible_campaigns_for_hour(
    eligible_campaigns: List[Campaign],
    current_hour: pd.Timestamp,
) -> List[Campaign]:
    """
    Pure function: Rank eligible campaigns for a specific hour.
    
    This is the main entry point for ranking during simulation.
    Uses each campaign's own pressure calculation based on its time window.
    
    Args:
        eligible_campaigns: List of Campaign objects eligible for allocation
        current_hour: Current hour timestamp
        
    Returns:
        Sorted list of Campaign objects in allocation priority order.
    """
    # Rank campaigns based on their pressure scores
    ranked_campaigns = rank_campaigns(eligible_campaigns, current_hour)
    
    return ranked_campaigns


def separate_paid_and_default_campaigns(
    campaigns: List[Campaign],
) -> tuple[List[Campaign], List[Campaign]]:
    """
    Separate campaigns into paid and default (free) lists.
    
    Default campaigns have budget_planned=0 and pressure=0.
    They should be ranked after all paid campaigns.
    
    Args:
        campaigns: List of campaigns to separate
        
    Returns:
        Tuple of (paid_campaigns, default_campaigns)
    """
    paid = [c for c in campaigns if not c.is_default]
    default = [c for c in campaigns if c.is_default]
    
    return paid, default


def rank_campaigns_with_default_priority(
    eligible_campaigns: List[Campaign],
    current_hour: pd.Timestamp,
) -> List[Campaign]:
    """
    Rank campaigns with explicit default campaign handling.
    
    Paid campaigns ranked by pressure (highest first).
    Default campaigns ranked last (pressure=0).
    
    This is an alternative ranking strategy that explicitly separates
    paid and default campaigns.
    
    Args:
        eligible_campaigns: List of Campaign objects to rank
        current_hour: Current hour timestamp
        
    Returns:
        Sorted list: paid campaigns (by pressure) + default campaigns
    """
    # Separate paid and default
    paid_campaigns, default_campaigns = separate_paid_and_default_campaigns(
        eligible_campaigns
    )
    
    # Rank paid campaigns by pressure
    ranked_paid = rank_campaigns(paid_campaigns, current_hour)
    
    # Default campaigns always have pressure=0, so they naturally rank last
    # But we can explicitly sort them by campaign_id for determinism
    ranked_default = sorted(default_campaigns, key=lambda c: c.campaign_id)
    
    # Combine: paid first, then default
    return ranked_paid + ranked_default

