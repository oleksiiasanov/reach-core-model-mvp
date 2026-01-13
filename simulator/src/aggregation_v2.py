"""
Dual Aggregation for Campaign-Level Auction Simulator V2.

Aggregates simulation results at two levels:
1. User-level: Sum across all campaigns per user_id
2. Ad-level: Sum across all campaigns per ad_id

Key features:
- Supports country and variant dimensions
- Includes factual vs simulated comparison
- Handles multiple campaigns per user/ad
"""

from typing import Dict, List
import pandas as pd
from collections import defaultdict

from .logger import setup_logger
from .campaign_tracker import Campaign
from .allocation_engine_v2 import CampaignAllocationResult
from .sim_state_v2 import CampaignSimulationState

logger = setup_logger(__name__)


# ============================================================================
# USER-LEVEL AGGREGATION
# ============================================================================

def aggregate_by_user(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
) -> pd.DataFrame:
    """
    Aggregate results by user_id.
    
    Sums all campaigns per user across the entire simulation.
    
    Args:
        allocation_results: List of allocation results from simulation
        state: Simulation state with factual baseline
        campaigns: List of all campaigns
        
    Returns:
        DataFrame with columns:
            - user_id
            - country_id
            - variant
            - factual_campaigns (count)
            - simulated_campaigns (count)
            - factual_impressions
            - simulated_impressions
            - delta_impressions
            - factual_spend
            - simulated_spend
            - delta_spend
            - budget_utilization_factual
            - budget_utilization_simulated
    """
    logger.info("Aggregating results by user_id...")
    
    # Create campaign lookup
    campaign_lookup = {c.campaign_id: c for c in campaigns}
    
    # Aggregate simulated results per user
    user_simulated = defaultdict(lambda: {
        "impressions": 0,
        "spend": 0.0,
        "campaigns": set(),
    })
    
    # Calculate price lookup
    price_lookup = state.price_per_impression
    
    # Process allocation results
    for result in allocation_results:
        category_id = result.category_id
        price = price_lookup.get(category_id, 0.0)
        
        for campaign_id, impressions in result.allocations.items():
            campaign = campaign_lookup.get(campaign_id)
            if not campaign:
                continue
            
            user_id = campaign.user_id
            spend = impressions * price
            
            user_simulated[user_id]["impressions"] += impressions
            user_simulated[user_id]["spend"] += spend
            user_simulated[user_id]["campaigns"].add(campaign_id)
    
    # Aggregate factual baseline per user
    user_factual = defaultdict(lambda: {
        "impressions": 0,
        "spend": 0.0,
        "campaigns": set(),
        "budget_planned": 0.0,
    })
    
    for campaign_id, baseline in state.factual_baseline.items():
        campaign = campaign_lookup.get(campaign_id)
        if not campaign:
            continue
        
        user_id = campaign.user_id
        
        user_factual[user_id]["impressions"] += baseline["total_impressions"]
        user_factual[user_id]["spend"] += baseline["total_spend"]
        user_factual[user_id]["campaigns"].add(campaign_id)
        user_factual[user_id]["budget_planned"] += baseline["budget_planned"]
    
    # Build result DataFrame
    rows = []
    
    # Get all unique user_ids
    all_user_ids = set(user_simulated.keys()) | set(user_factual.keys())
    
    for user_id in sorted(all_user_ids):
        sim = user_simulated[user_id]
        fact = user_factual[user_id]
        
        # Calculate deltas
        delta_impressions = sim["impressions"] - fact["impressions"]
        delta_spend = sim["spend"] - fact["spend"]
        
        # Calculate utilization
        budget_planned = fact["budget_planned"]
        utilization_factual = (
            fact["spend"] / budget_planned if budget_planned > 0 else 0.0
        )
        utilization_simulated = (
            sim["spend"] / budget_planned if budget_planned > 0 else 0.0
        )
        
        rows.append({
            "user_id": user_id,
            "country_id": state.country_id,
            "variant": state.variant,
            "factual_campaigns": len(fact["campaigns"]),
            "simulated_campaigns": len(sim["campaigns"]),
            "factual_impressions": fact["impressions"],
            "simulated_impressions": sim["impressions"],
            "delta_impressions": delta_impressions,
            "factual_spend": fact["spend"],
            "simulated_spend": sim["spend"],
            "delta_spend": delta_spend,
            "budget_utilization_factual": utilization_factual,
            "budget_utilization_simulated": utilization_simulated,
        })
    
    df = pd.DataFrame(rows)
    
    logger.info(f"✓ Aggregated results for {len(df)} users")
    
    return df


# ============================================================================
# AD-LEVEL AGGREGATION
# ============================================================================

def aggregate_by_ad(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
) -> pd.DataFrame:
    """
    Aggregate results by ad_id.
    
    Sums all campaigns per ad across the entire simulation.
    Note: One ad can have multiple campaigns (restarts).
    
    Args:
        allocation_results: List of allocation results from simulation
        state: Simulation state with factual baseline
        campaigns: List of all campaigns
        
    Returns:
        DataFrame with columns:
            - ad_id
            - user_id
            - country_id
            - variant
            - factual_campaigns (count)
            - simulated_campaigns (count)
            - factual_impressions
            - simulated_impressions
            - delta_impressions
            - factual_spend
            - simulated_spend
            - delta_spend
    """
    logger.info("Aggregating results by ad_id...")
    
    # Create campaign lookup
    campaign_lookup = {c.campaign_id: c for c in campaigns}
    
    # Aggregate simulated results per ad
    ad_simulated = defaultdict(lambda: {
        "impressions": 0,
        "spend": 0.0,
        "campaigns": set(),
        "user_id": None,
    })
    
    # Calculate price lookup
    price_lookup = state.price_per_impression
    
    # Process allocation results
    for result in allocation_results:
        category_id = result.category_id
        price = price_lookup.get(category_id, 0.0)
        
        for campaign_id, impressions in result.allocations.items():
            campaign = campaign_lookup.get(campaign_id)
            if not campaign:
                continue
            
            ad_id = campaign.ad_id
            spend = impressions * price
            
            ad_simulated[ad_id]["impressions"] += impressions
            ad_simulated[ad_id]["spend"] += spend
            ad_simulated[ad_id]["campaigns"].add(campaign_id)
            ad_simulated[ad_id]["user_id"] = campaign.user_id  # Store user_id for reference
    
    # Aggregate factual baseline per ad
    ad_factual = defaultdict(lambda: {
        "impressions": 0,
        "spend": 0.0,
        "campaigns": set(),
        "user_id": None,
    })
    
    for campaign_id, baseline in state.factual_baseline.items():
        campaign = campaign_lookup.get(campaign_id)
        if not campaign:
            continue
        
        ad_id = campaign.ad_id
        
        ad_factual[ad_id]["impressions"] += baseline["total_impressions"]
        ad_factual[ad_id]["spend"] += baseline["total_spend"]
        ad_factual[ad_id]["campaigns"].add(campaign_id)
        ad_factual[ad_id]["user_id"] = campaign.user_id
    
    # Build result DataFrame
    rows = []
    
    # Get all unique ad_ids
    all_ad_ids = set(ad_simulated.keys()) | set(ad_factual.keys())
    
    for ad_id in sorted(all_ad_ids):
        sim = ad_simulated[ad_id]
        fact = ad_factual[ad_id]
        
        # Use user_id from simulated or factual (should be same)
        user_id = sim["user_id"] or fact["user_id"]
        
        # Calculate deltas
        delta_impressions = sim["impressions"] - fact["impressions"]
        delta_spend = sim["spend"] - fact["spend"]
        
        rows.append({
            "ad_id": ad_id,
            "user_id": user_id,
            "country_id": state.country_id,
            "variant": state.variant,
            "factual_campaigns": len(fact["campaigns"]),
            "simulated_campaigns": len(sim["campaigns"]),
            "factual_impressions": fact["impressions"],
            "simulated_impressions": sim["impressions"],
            "delta_impressions": delta_impressions,
            "factual_spend": fact["spend"],
            "simulated_spend": sim["spend"],
            "delta_spend": delta_spend,
        })
    
    df = pd.DataFrame(rows)
    
    logger.info(f"✓ Aggregated results for {len(df)} ads")
    
    return df


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_aggregation_summary(
    user_df: pd.DataFrame,
    ad_df: pd.DataFrame,
) -> Dict:
    """
    Get summary statistics for aggregations.
    
    Args:
        user_df: User-level aggregation DataFrame
        ad_df: Ad-level aggregation DataFrame
        
    Returns:
        Dict with summary statistics
    """
    summary = {
        "users_count": len(user_df),
        "ads_count": len(ad_df),
        "total_factual_impressions": user_df["factual_impressions"].sum(),
        "total_simulated_impressions": user_df["simulated_impressions"].sum(),
        "total_factual_spend": user_df["factual_spend"].sum(),
        "total_simulated_spend": user_df["simulated_spend"].sum(),
        "avg_utilization_factual": user_df["budget_utilization_factual"].mean(),
        "avg_utilization_simulated": user_df["budget_utilization_simulated"].mean(),
    }
    
    return summary

