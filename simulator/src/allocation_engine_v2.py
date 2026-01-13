"""
Allocation engine with strict supply conservation for campaign-level allocation (V2).

Distributes impressions to ranked campaigns while:
- Respecting budget constraints per campaign
- Conserving total supply (sum allocated == supply available)
- Supporting user caps (cap-2 variant)
- Maintaining deterministic behavior

Key changes from V1:
- Works with Campaign objects (not user_ids)
- Budget tracking per campaign
- Integration with CapEnforcer for variant support
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import math
import pandas as pd

from .errors import SupplyConservationError, BudgetConstraintError
from .logger import setup_logger
from .campaign_tracker import Campaign
from .cap_enforcer import CapEnforcer

logger = setup_logger(__name__)


@dataclass
class CampaignAllocationResult:
    """
    Result of allocating impressions for one (hour, category_id).
    
    Attributes:
        hour: Hour for this allocation
        category_id: Category ID for this allocation
        allocations: Dict mapping campaign_id to impressions allocated
        supply_used: Total impressions allocated (should equal supply_available)
        supply_available: Original supply available for allocation
    """
    hour: pd.Timestamp
    category_id: int
    allocations: Dict[str, int]
    supply_used: int
    supply_available: int
    
    def __post_init__(self):
        """Validate allocation result on creation."""
        if self.supply_used != self.supply_available:
            raise SupplyConservationError(
                f"Supply not conserved: allocated {self.supply_used}, "
                f"available {self.supply_available}"
            )


def validate_supply_conservation(
    allocated: Dict[str, int],
    original_supply: int,
) -> None:
    """
    Verify sum(allocated) == original_supply.
    
    This is a hard requirement for the simulation. The total number
    of impressions allocated must exactly equal the factual supply
    for the hour-category pair.
    
    Args:
        allocated: Dict mapping campaign_id to impressions allocated
        original_supply: Original supply available for allocation
        
    Raises:
        SupplyConservationError: If sum(allocated) != original_supply
    """
    total_allocated = sum(allocated.values())
    
    if total_allocated != original_supply:
        raise SupplyConservationError(
            f"Supply conservation violated: "
            f"allocated {total_allocated}, "
            f"original supply {original_supply}, "
            f"delta {total_allocated - original_supply}"
        )
    
    logger.debug(
        f"Supply conservation validated: {total_allocated} == {original_supply}"
    )


def allocate_impressions_for_hour_category(
    ranked_campaigns: List[Campaign],
    available_supply: int,
    price: float,
    remaining_budget: Dict[str, float],
    cap_enforcer: Optional[CapEnforcer] = None,
) -> Dict[str, int]:
    """
    Allocate impressions to ranked campaigns for one (hour, category_id).
    
    Algorithm:
    1. Iterate through ranked campaigns in order (highest priority first)
    2. For each campaign:
       a. Check user cap (if cap_enforcer provided)
       b. Calculate budget_available = remaining_budget[campaign_id]
       c. Calculate max_affordable = floor(budget_available / price)
       d. Calculate max_allocatable = min(max_affordable, available_supply)
       e. Allocate max_allocatable impressions
       f. Update available_supply -= allocated
       g. Update remaining_budget[campaign_id] -= (allocated × price)
       h. Record allocation in cap_enforcer (if provided)
    3. Stop when available_supply == 0
    
    Budget updates happen in-place (dict is modified).
    
    Args:
        ranked_campaigns: List of Campaign objects in priority order (highest first)
        available_supply: Number of impressions available to allocate
        price: Price per impression for this category
        remaining_budget: Dict mapping campaign_id to remaining budget (MODIFIED IN-PLACE)
        cap_enforcer: Optional CapEnforcer for user cap enforcement
        
    Returns:
        Dict mapping campaign_id to impressions allocated
        
    Raises:
        SupplyConservationError: If supply cannot be fully allocated
        BudgetConstraintError: If budget constraint would be violated
    """
    # Handle edge case: no supply to allocate
    if available_supply == 0:
        logger.debug("No supply available, returning empty allocation")
        return {}
    
    # Handle edge case: price is zero (for default campaigns)
    if price <= 0:
        # Default campaigns can get impressions without cost
        # Allocate all supply to default campaigns
        logger.debug("Price is zero (default campaigns), allocating all supply")
        allocations = {}
        for campaign in ranked_campaigns:
            if campaign.is_default and available_supply > 0:
                # Check cap if enforcer provided
                if cap_enforcer and not cap_enforcer.can_allocate(campaign):
                    continue
                
                allocations[campaign.campaign_id] = available_supply
                if cap_enforcer:
                    cap_enforcer.record_allocation(campaign)
                break  # Allocate all to first default campaign
        return allocations
    
    # Track allocations
    allocations: Dict[str, int] = {}
    supply_remaining = available_supply
    
    logger.debug(
        f"Starting allocation: {len(ranked_campaigns)} campaigns, "
        f"{available_supply} supply, price ${price:.2f}"
    )
    
    # Iterate through ranked campaigns in priority order
    for campaign in ranked_campaigns:
        # Stop if all supply allocated
        if supply_remaining == 0:
            logger.debug(f"All supply allocated, stopping at campaign {campaign.campaign_id}")
            break
        
        # Check user cap (if cap_enforcer provided)
        if cap_enforcer and not cap_enforcer.can_allocate(campaign):
            logger.debug(
                f"Campaign {campaign.campaign_id} (user {campaign.user_id}) "
                f"skipped: user at cap"
            )
            continue
        
        # Get campaign's remaining budget
        budget_available = remaining_budget.get(campaign.campaign_id, 0.0)
        
        # Skip campaign if no budget (and not default)
        if budget_available <= 0 and not campaign.is_default:
            logger.debug(f"Campaign {campaign.campaign_id} has no budget, skipping")
            continue
        
        # For default campaigns, budget_available might be 0, but they can still get impressions
        if campaign.is_default:
            # Default campaigns get leftover supply
            # Allocate remaining supply to first default campaign
            allocated = supply_remaining
            allocations[campaign.campaign_id] = allocated
            supply_remaining = 0
            
            if cap_enforcer:
                cap_enforcer.record_allocation(campaign)
            
            logger.debug(
                f"Allocated {allocated} impressions to default campaign {campaign.campaign_id}"
            )
            break
        
        # Calculate maximum affordable impressions (floor to avoid fractional)
        max_affordable = math.floor(budget_available / price)
        
        # Skip if campaign cannot afford even one impression
        if max_affordable == 0:
            logger.debug(
                f"Campaign {campaign.campaign_id} cannot afford one impression "
                f"(budget ${budget_available:.2f}, price ${price:.2f}), skipping"
            )
            continue
        
        # Calculate maximum allocatable (limited by supply)
        max_allocatable = min(max_affordable, supply_remaining)
        
        # Allocate impressions
        allocated = max_allocatable
        allocations[campaign.campaign_id] = allocated
        
        # Calculate cost
        cost = allocated * price
        
        # Update remaining budget (in-place modification)
        remaining_budget[campaign.campaign_id] = budget_available - cost
        
        # Ensure budget didn't go negative (sanity check)
        if remaining_budget[campaign.campaign_id] < -0.01:  # Small epsilon for float precision
            raise BudgetConstraintError(
                f"Budget constraint violated for campaign {campaign.campaign_id}: "
                f"remaining budget {remaining_budget[campaign.campaign_id]:.2f} < 0"
            )
        
        # Update supply remaining
        supply_remaining -= allocated
        
        # Record allocation in cap_enforcer
        if cap_enforcer:
            cap_enforcer.record_allocation(campaign)
        
        logger.debug(
            f"Allocated {allocated} impressions to {campaign.campaign_id} "
            f"(cost ${cost:.2f}, budget remaining ${remaining_budget[campaign.campaign_id]:.2f})"
        )
    
    # Validate supply conservation
    total_allocated = sum(allocations.values())
    
    if total_allocated != available_supply:
        # This is a critical error - supply must be fully allocated
        raise SupplyConservationError(
            f"Supply not fully allocated: "
            f"allocated {total_allocated}, "
            f"available {available_supply}, "
            f"unallocated {available_supply - total_allocated}. "
            f"This suggests insufficient budget across all eligible campaigns."
        )
    
    logger.info(
        f"Allocation complete: {total_allocated} impressions to {len(allocations)} campaigns"
    )
    
    return allocations


def allocate_with_result(
    ranked_campaigns: List[Campaign],
    available_supply: int,
    price: float,
    remaining_budget: Dict[str, float],
    hour: pd.Timestamp,
    category_id: int,
    cap_enforcer: Optional[CapEnforcer] = None,
) -> CampaignAllocationResult:
    """
    Convenience function that wraps allocation in CampaignAllocationResult.
    
    This provides a structured return value with automatic validation.
    
    Args:
        ranked_campaigns: List of Campaign objects in priority order
        available_supply: Number of impressions available
        price: Price per impression
        remaining_budget: Dict of remaining budgets (MODIFIED IN-PLACE)
        hour: Hour for this allocation
        category_id: Category ID for this allocation
        cap_enforcer: Optional CapEnforcer for user cap enforcement
        
    Returns:
        CampaignAllocationResult with allocations and metadata
    """
    allocations = allocate_impressions_for_hour_category(
        ranked_campaigns,
        available_supply,
        price,
        remaining_budget,
        cap_enforcer,
    )
    
    total_allocated = sum(allocations.values())
    
    return CampaignAllocationResult(
        hour=hour,
        category_id=category_id,
        allocations=allocations,
        supply_used=total_allocated,
        supply_available=available_supply,
    )

