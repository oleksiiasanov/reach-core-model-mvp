"""
Allocation engine with strict supply conservation.

Distributes paid impressions to ranked ad placers while:
- Respecting budget constraints
- Conserving total supply (sum allocated == supply available)
- Maintaining deterministic behavior
"""

from dataclasses import dataclass
from typing import Dict, List
import math
from datetime import datetime

from .errors import SupplyConservationError, BudgetConstraintError
from .logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class AllocationResult:
    """
    Result of allocating impressions for one (time_bucket, category_id).
    
    Attributes:
        time_bucket: Time bucket for this allocation
        category_id: Category ID for this allocation
        allocations: Dict mapping user_id to impressions allocated
        supply_used: Total impressions allocated (should equal supply_available)
        supply_available: Original supply available for allocation
    """
    time_bucket: datetime
    category_id: str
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
    for the bucket-category pair.
    
    Args:
        allocated: Dict mapping user_id to impressions allocated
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


def allocate_impressions_for_bucket_category(
    ranked_users: List[str],
    available_supply: int,
    price: float,
    remaining_budget: Dict[str, float],
) -> Dict[str, int]:
    """
    Allocate impressions to ranked users for one (time_bucket, category_id).
    
    Algorithm:
    1. Iterate through ranked users in order (highest priority first)
    2. For each user:
       a. Calculate budget_available = remaining_budget[user_id]
       b. Calculate max_affordable = floor(budget_available / price)
       c. Calculate max_allocatable = min(max_affordable, available_supply)
       d. Allocate max_allocatable impressions
       e. Update available_supply -= allocated
       f. Update remaining_budget[user_id] -= (allocated × price)
    3. Stop when available_supply == 0
    
    Budget updates happen in-place (dict is modified).
    
    Args:
        ranked_users: List of user_ids in priority order (highest first)
        available_supply: Number of impressions available to allocate
        price: Price per impression for this category
        remaining_budget: Dict mapping user_id to remaining budget (MODIFIED IN-PLACE)
        
    Returns:
        Dict mapping user_id to impressions allocated
        
    Raises:
        SupplyConservationError: If supply cannot be fully allocated
        BudgetConstraintError: If budget constraint would be violated
    """
    # Handle edge case: no supply to allocate
    if available_supply == 0:
        logger.debug("No supply available, returning empty allocation")
        return {}
    
    # Handle edge case: price is zero (shouldn't happen, but be safe)
    if price <= 0:
        raise ValueError(f"Invalid price: {price}. Price must be > 0.")
    
    # Track allocations
    allocations: Dict[str, int] = {}
    supply_remaining = available_supply
    
    logger.debug(
        f"Starting allocation: {len(ranked_users)} users, "
        f"{available_supply} supply, price ${price:.2f}"
    )
    
    # Iterate through ranked users in priority order
    for user_id in ranked_users:
        # Stop if all supply allocated
        if supply_remaining == 0:
            logger.debug(f"All supply allocated, stopping at user {user_id}")
            break
        
        # Get user's remaining budget
        budget_available = remaining_budget.get(user_id, 0.0)
        
        # Skip user if no budget
        if budget_available <= 0:
            logger.debug(f"User {user_id} has no budget, skipping")
            continue
        
        # Calculate maximum affordable impressions (floor to avoid fractional)
        max_affordable = math.floor(budget_available / price)
        
        # Skip if user cannot afford even one impression
        if max_affordable == 0:
            logger.debug(
                f"User {user_id} cannot afford one impression "
                f"(budget ${budget_available:.2f}, price ${price:.2f}), skipping"
            )
            continue
        
        # Calculate maximum allocatable (limited by supply)
        max_allocatable = min(max_affordable, supply_remaining)
        
        # Allocate impressions
        allocated = max_allocatable
        allocations[user_id] = allocated
        
        # Calculate cost
        cost = allocated * price
        
        # Update remaining budget (in-place modification)
        remaining_budget[user_id] = budget_available - cost
        
        # Ensure budget didn't go negative (sanity check)
        if remaining_budget[user_id] < -0.01:  # Small epsilon for float precision
            raise BudgetConstraintError(
                f"Budget constraint violated for user {user_id}: "
                f"remaining budget {remaining_budget[user_id]:.2f} < 0"
            )
        
        # Update supply remaining
        supply_remaining -= allocated
        
        logger.debug(
            f"Allocated {allocated} impressions to {user_id} "
            f"(cost ${cost:.2f}, budget remaining ${remaining_budget[user_id]:.2f})"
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
            f"This suggests insufficient budget across all eligible users."
        )
    
    logger.info(
        f"Allocation complete: {total_allocated} impressions to {len(allocations)} users"
    )
    
    return allocations


def allocate_with_result(
    ranked_users: List[str],
    available_supply: int,
    price: float,
    remaining_budget: Dict[str, float],
    time_bucket: datetime,
    category_id: str,
) -> AllocationResult:
    """
    Convenience function that wraps allocation in AllocationResult.
    
    This provides a structured return value with automatic validation.
    
    Args:
        ranked_users: List of user_ids in priority order
        available_supply: Number of impressions available
        price: Price per impression
        remaining_budget: Dict of remaining budgets (MODIFIED IN-PLACE)
        time_bucket: Time bucket for this allocation
        category_id: Category ID for this allocation
        
    Returns:
        AllocationResult with allocations and metadata
    """
    allocations = allocate_impressions_for_bucket_category(
        ranked_users,
        available_supply,
        price,
        remaining_budget,
    )
    
    total_allocated = sum(allocations.values())
    
    return AllocationResult(
        time_bucket=time_bucket,
        category_id=category_id,
        allocations=allocations,
        supply_used=total_allocated,
        supply_available=available_supply,
    )

