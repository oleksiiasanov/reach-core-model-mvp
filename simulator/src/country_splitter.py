"""
Country Splitter for Campaign-Level Auction Simulator V2.

This module segments data by country_id for independent simulations.

Key concepts:
- Each country has separate supply, campaigns, and results
- No cross-country allocation
- Currently supports countries 12 and 13
"""

import pandas as pd
from typing import List, Dict, Tuple, Optional
from src.campaign_tracker import Campaign
from src.impression_loader import filter_impressions_by_country
from src.logger import setup_logger

logger = setup_logger(__name__)


# ============================================================================
# COUNTRY SEGMENTATION
# ============================================================================

def split_by_country(
    impressions_df: pd.DataFrame,
    campaigns: List[Campaign],
    countries: Optional[List[int]] = None,
) -> Dict[int, Tuple[pd.DataFrame, List[Campaign]]]:
    """
    Split data by country_id for independent simulations.
    
    Args:
        impressions_df: Impression-level DataFrame
        campaigns: List of all campaigns
        countries: Optional list of countries to process (default: [12, 13])
        
    Returns:
        Dict mapping country_id -> (impressions_df, campaigns_list)
        
    Example:
        {
            12: (impressions_df_country_12, [campaign1, campaign2, ...]),
            13: (impressions_df_country_13, [campaign3, campaign4, ...]),
        }
    """
    if countries is None:
        countries = [12, 13]  # Default countries
    
    logger.info(f"Splitting data by country: {countries}")
    
    # Validate countries exist in data
    available_countries = sorted(impressions_df["country_id"].unique())
    missing_countries = set(countries) - set(available_countries)
    
    if missing_countries:
        logger.warning(
            f"Requested countries {sorted(missing_countries)} not found in data. "
            f"Available: {available_countries}"
        )
    
    result = {}
    
    for country_id in countries:
        # Filter impressions
        country_impressions = filter_impressions_by_country(impressions_df, country_id)
        
        # Filter campaigns (enrich with country info if needed)
        country_campaigns = [
            c for c in campaigns
            if c.country_id == country_id
        ]
        
        # If campaigns don't have country_id set, try to infer from impressions
        if not country_campaigns:
            logger.warning(
                f"No campaigns found for country {country_id}. "
                f"Trying to infer from impressions..."
            )
            country_campaigns = _infer_campaigns_from_impressions(
                campaigns, country_impressions, country_id
            )
        
        result[country_id] = (country_impressions, country_campaigns)
        
        logger.info(
            f"Country {country_id}: {len(country_impressions):,} impressions, "
            f"{len(country_campaigns)} campaigns"
        )
    
    return result


def _infer_campaigns_from_impressions(
    campaigns: List[Campaign],
    impressions_df: pd.DataFrame,
    country_id: int,
) -> List[Campaign]:
    """
    Infer campaigns for a country from impressions data.
    
    This is a fallback if campaigns don't have country_id set.
    
    Args:
        campaigns: All campaigns
        impressions_df: Impressions for this country
        country_id: Country to filter
        
    Returns:
        List of campaigns that appear in this country's impressions
    """
    # Get unique campaign_ids from impressions
    country_campaign_ids = set(impressions_df["campaign_id"].unique())
    
    # Find matching campaigns
    matching = [
        c for c in campaigns
        if c.campaign_id in country_campaign_ids
    ]
    
    # Set country_id on campaigns
    for campaign in matching:
        campaign.country_id = country_id
    
    logger.info(
        f"Inferred {len(matching)} campaigns for country {country_id} "
        f"from {len(country_campaign_ids)} unique campaign_ids"
    )
    
    return matching


# ============================================================================
# COUNTRY VALIDATION
# ============================================================================

def validate_country_segmentation(
    split_data: Dict[int, Tuple[pd.DataFrame, List[Campaign]]],
) -> None:
    """
    Validate country segmentation is correct.
    
    Checks:
    - No overlapping campaigns between countries
    - All impressions have correct country_id
    - All campaigns have correct country_id
    
    Args:
        split_data: Result from split_by_country()
        
    Raises:
        ValueError: If validation fails
    """
    logger.info("Validating country segmentation...")
    
    all_campaign_ids = set()
    all_impression_campaign_ids = set()
    
    for country_id, (impressions_df, campaigns) in split_data.items():
        # Check impressions have correct country_id
        wrong_country = impressions_df[impressions_df["country_id"] != country_id]
        if len(wrong_country) > 0:
            raise ValueError(
                f"Country {country_id}: Found {len(wrong_country)} impressions "
                f"with wrong country_id"
            )
        
        # Check campaigns have correct country_id
        wrong_campaigns = [c for c in campaigns if c.country_id != country_id]
        if wrong_campaigns:
            raise ValueError(
                f"Country {country_id}: Found {len(wrong_campaigns)} campaigns "
                f"with wrong country_id"
            )
        
        # Check for duplicate campaigns across countries
        country_campaign_ids = {c.campaign_id for c in campaigns}
        overlap = all_campaign_ids & country_campaign_ids
        
        if overlap:
            raise ValueError(
                f"Country {country_id}: Found {len(overlap)} campaigns "
                f"already in other countries: {sorted(overlap)}"
            )
        
        all_campaign_ids.update(country_campaign_ids)
        
        # Track impression campaign_ids
        all_impression_campaign_ids.update(impressions_df["campaign_id"].unique())
    
    # Check all campaigns appear in impressions
    missing = all_campaign_ids - all_impression_campaign_ids
    if missing:
        logger.warning(
            f"Found {len(missing)} campaigns without impressions: {sorted(missing)[:10]}"
        )
    
    logger.info("✅ Country segmentation validation passed")


# ============================================================================
# COUNTRY STATISTICS
# ============================================================================

def get_country_statistics(
    split_data: Dict[int, Tuple[pd.DataFrame, List[Campaign]]],
) -> Dict[int, Dict]:
    """
    Get statistics for each country.
    
    Args:
        split_data: Result from split_by_country()
        
    Returns:
        Dict mapping country_id -> statistics dict
    """
    stats = {}
    
    for country_id, (impressions_df, campaigns) in split_data.items():
        # Count impressions by type
        ppv_count = len(impressions_df[impressions_df["ppv_label"] == "ppv"])
        default_count = len(impressions_df[impressions_df["ppv_label"] == "default"])
        
        # Count campaigns
        paid_campaigns = sum(1 for c in campaigns if not c.is_default)
        default_campaigns = sum(1 for c in campaigns if c.is_default)
        
        # Calculate total budget
        total_budget = sum(c.budget_planned for c in campaigns)
        total_spent_factual = sum(c.budget_spent_factual for c in campaigns)
        
        stats[country_id] = {
            "total_impressions": len(impressions_df),
            "ppv_impressions": ppv_count,
            "default_impressions": default_count,
            "ppv_percentage": (ppv_count / len(impressions_df) * 100) if len(impressions_df) > 0 else 0,
            "total_campaigns": len(campaigns),
            "paid_campaigns": paid_campaigns,
            "default_campaigns": default_campaigns,
            "total_budget_planned": total_budget,
            "total_budget_spent_factual": total_spent_factual,
            "unique_ads": impressions_df["ad_id"].nunique(),
            "unique_users": impressions_df["user_id"].nunique(),
            "unique_categories": impressions_df["category_id"].nunique(),
            "time_range": {
                "min": impressions_df["hour"].min(),
                "max": impressions_df["hour"].max(),
            },
        }
    
    return stats


def log_country_statistics(
    split_data: Dict[int, Tuple[pd.DataFrame, List[Campaign]]],
) -> None:
    """Log statistics for each country."""
    stats = get_country_statistics(split_data)
    
    logger.info("Country Statistics:")
    for country_id, country_stats in stats.items():
        logger.info(f"  Country {country_id}:")
        logger.info(f"    Impressions: {country_stats['total_impressions']:,} "
                   f"({country_stats['ppv_impressions']:,} PPV, "
                   f"{country_stats['default_impressions']:,} default)")
        logger.info(f"    Campaigns: {country_stats['total_campaigns']} "
                   f"({country_stats['paid_campaigns']} paid, "
                   f"{country_stats['default_campaigns']} default)")
        logger.info(f"    Budget: ${country_stats['total_budget_planned']:,.2f} planned, "
                   f"${country_stats['total_budget_spent_factual']:,.2f} spent")
        logger.info(f"    Unique: {country_stats['unique_ads']} ads, "
                   f"{country_stats['unique_users']} users, "
                   f"{country_stats['unique_categories']} categories")


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_available_countries(impressions_df: pd.DataFrame) -> List[int]:
    """
    Get list of available countries in impressions data.
    
    Args:
        impressions_df: Impression DataFrame
        
    Returns:
        Sorted list of country_ids
    """
    return sorted(impressions_df["country_id"].unique())


def ensure_country_segmentation(
    impressions_df: pd.DataFrame,
    campaigns: List[Campaign],
    required_countries: Optional[List[int]] = None,
) -> Dict[int, Tuple[pd.DataFrame, List[Campaign]]]:
    """
    Ensure data is properly segmented by country.
    
    This is a convenience function that:
    1. Splits data by country
    2. Validates segmentation
    3. Logs statistics
    
    Args:
        impressions_df: Impression DataFrame
        campaigns: List of campaigns
        required_countries: Optional list of required countries
        
    Returns:
        Split data dict
    """
    # Get available countries
    available = get_available_countries(impressions_df)
    
    # Use required countries if specified, otherwise use all available
    countries_to_process = required_countries if required_countries else available
    
    # Split
    split_data = split_by_country(impressions_df, campaigns, countries_to_process)
    
    # Validate
    validate_country_segmentation(split_data)
    
    # Log statistics
    log_country_statistics(split_data)
    
    return split_data

