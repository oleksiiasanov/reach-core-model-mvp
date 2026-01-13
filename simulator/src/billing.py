"""
Billing calculations and budget pacing tracking.

Handles spend calculations, budget updates, and pacing metrics
throughout the simulation timeline.
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict, List
from datetime import datetime
import pandas as pd

from .errors import BudgetConstraintError
from .logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class BudgetSnapshot:
    """
    Budget state snapshot for a user at a specific time bucket.
    
    Used for tracking budget pacing and spend distribution over time.
    Enables analysis of spend velocity and budget exhaustion patterns.
    """
    user_id: str
    time_bucket: datetime
    budget_planned: Decimal
    budget_spent: Decimal
    remaining_budget: Decimal
    utilization: float  # 0.0 to 1.0 (or >1.0 if overspent)
    impressions_allocated: int  # Impressions allocated in this bucket
    
    def __post_init__(self):
        """Validate snapshot on creation."""
        if self.utilization < 0:
            raise ValueError(f"Utilization cannot be negative: {self.utilization}")


@dataclass
class UserPacingMetrics:
    """
    Pacing metrics for a single user across the simulation.
    
    Tracks key milestones and spend distribution patterns.
    """
    user_id: str
    budget_planned: Decimal
    budget_spent: Decimal
    utilization: float
    time_to_50pct_spend: Optional[datetime]  # When 50% budget spent
    time_to_exhaust: Optional[datetime]      # When 100% budget spent
    total_impressions: int
    first_allocation_time: Optional[datetime]
    last_allocation_time: Optional[datetime]


def calculate_spend(
    impressions: int,
    price_per_impression: float,
) -> Decimal:
    """
    Calculate spend for allocated impressions.
    
    Formula: impressions × price_per_impression
    
    Uses Decimal for precise currency calculations and rounds
    to 2 decimal places (cents precision).
    
    Args:
        impressions: Number of impressions allocated
        price_per_impression: Price per impression for the category
        
    Returns:
        Decimal spend amount, rounded to 2 decimal places
    """
    if impressions == 0:
        return Decimal("0.00")
    
    # Convert to Decimal for precise calculations
    impressions_dec = Decimal(str(impressions))
    price_dec = Decimal(str(price_per_impression))
    
    # Calculate spend
    spend = impressions_dec * price_dec
    
    # Round to 2 decimal places (cents)
    spend_rounded = spend.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    return spend_rounded


def update_budget_spent(
    user_id: str,
    spend: Decimal,
    budget_spent_to_date: Dict[str, Decimal],
    remaining_budget: Dict[str, float],
) -> None:
    """
    Update budget tracking after allocation.
    
    Updates happen atomically:
    - Increment budget_spent_to_date by spend amount
    - Decrement remaining_budget by spend amount
    
    Args:
        user_id: User whose budget to update
        spend: Amount spent in this allocation (Decimal)
        budget_spent_to_date: Dict tracking cumulative spend (MODIFIED IN-PLACE)
        remaining_budget: Dict tracking remaining budget (MODIFIED IN-PLACE)
        
    Raises:
        BudgetConstraintError: If update would result in negative remaining budget
    """
    # Get current values
    current_spent = budget_spent_to_date.get(user_id, Decimal("0.00"))
    current_remaining = remaining_budget.get(user_id, 0.0)
    
    # Calculate new values
    new_spent = current_spent + spend
    new_remaining = current_remaining - float(spend)
    
    # Validate budget constraint (with small epsilon for float precision)
    if new_remaining < -0.01:
        raise BudgetConstraintError(
            f"Budget constraint violated for {user_id}: "
            f"remaining budget would be {new_remaining:.2f} (< 0)"
        )
    
    # Ensure non-negative (handle float precision edge case)
    if new_remaining < 0:
        new_remaining = 0.0
    
    # Update atomically
    budget_spent_to_date[user_id] = new_spent
    remaining_budget[user_id] = new_remaining
    
    logger.debug(
        f"Budget updated for {user_id}: "
        f"spent ${spend:.2f}, "
        f"total_spent ${new_spent:.2f}, "
        f"remaining ${new_remaining:.2f}"
    )


def get_budget_utilization(
    user_id: str,
    budget_spent: Decimal,
    budget_planned: Decimal,
) -> float:
    """
    Calculate budget utilization ratio.
    
    Formula: budget_spent / budget_planned
    
    Returns value between 0.0 and 1.0 for normal cases,
    or >1.0 if budget was exceeded (should not happen with proper constraints).
    
    Args:
        user_id: User ID (for error messages)
        budget_spent: Amount spent so far
        budget_planned: Total planned budget
        
    Returns:
        Utilization ratio as float (0.0 to 1.0+)
        
    Raises:
        ValueError: If budget_planned is zero or negative
    """
    if budget_planned <= 0:
        raise ValueError(
            f"Invalid budget_planned for {user_id}: {budget_planned}"
        )
    
    # Calculate utilization
    utilization = float(budget_spent) / float(budget_planned)
    
    return utilization


def create_budget_snapshot(
    user_id: str,
    time_bucket: datetime,
    budget_planned: Decimal,
    budget_spent: Decimal,
    remaining_budget: Decimal,
    impressions_allocated: int,
) -> BudgetSnapshot:
    """
    Create a budget snapshot for a user at a specific time.
    
    Args:
        user_id: User ID
        time_bucket: Current time bucket
        budget_planned: Total planned budget
        budget_spent: Cumulative spend to date
        remaining_budget: Budget remaining
        impressions_allocated: Impressions allocated in this bucket
        
    Returns:
        BudgetSnapshot with all fields populated
    """
    utilization = get_budget_utilization(user_id, budget_spent, budget_planned)
    
    return BudgetSnapshot(
        user_id=user_id,
        time_bucket=time_bucket,
        budget_planned=budget_planned,
        budget_spent=budget_spent,
        remaining_budget=remaining_budget,
        utilization=utilization,
        impressions_allocated=impressions_allocated,
    )


def calculate_pacing_metrics(
    user_id: str,
    snapshots: List[BudgetSnapshot],
    budget_planned: Decimal,
) -> UserPacingMetrics:
    """
    Calculate pacing metrics from budget snapshots.
    
    Determines:
    - When user reached 50% budget spend
    - When user exhausted budget
    - Total impressions allocated
    - First and last allocation times
    
    Args:
        user_id: User ID
        snapshots: List of budget snapshots (chronologically ordered)
        budget_planned: Total planned budget
        
    Returns:
        UserPacingMetrics with all pacing data
    """
    if not snapshots:
        return UserPacingMetrics(
            user_id=user_id,
            budget_planned=budget_planned,
            budget_spent=Decimal("0.00"),
            utilization=0.0,
            time_to_50pct_spend=None,
            time_to_exhaust=None,
            total_impressions=0,
            first_allocation_time=None,
            last_allocation_time=None,
        )
    
    # Calculate totals
    final_snapshot = snapshots[-1]
    total_spent = final_snapshot.budget_spent
    total_impressions = sum(s.impressions_allocated for s in snapshots)
    utilization = get_budget_utilization(user_id, total_spent, budget_planned)
    
    # Find pacing milestones
    time_to_50pct = None
    time_to_exhaust = None
    first_allocation = None
    last_allocation = None
    
    threshold_50pct = budget_planned * Decimal("0.5")
    threshold_100pct = budget_planned * Decimal("0.999")  # Allow small epsilon
    
    for snapshot in snapshots:
        # Track allocations
        if snapshot.impressions_allocated > 0:
            if first_allocation is None:
                first_allocation = snapshot.time_bucket
            last_allocation = snapshot.time_bucket
        
        # Track 50% milestone (first time we cross threshold)
        if time_to_50pct is None and snapshot.budget_spent >= threshold_50pct:
            time_to_50pct = snapshot.time_bucket
        
        # Track exhaustion milestone (first time we reach ~100%)
        if time_to_exhaust is None and snapshot.budget_spent >= threshold_100pct:
            time_to_exhaust = snapshot.time_bucket
    
    return UserPacingMetrics(
        user_id=user_id,
        budget_planned=budget_planned,
        budget_spent=total_spent,
        utilization=utilization,
        time_to_50pct_spend=time_to_50pct,
        time_to_exhaust=time_to_exhaust,
        total_impressions=total_impressions,
        first_allocation_time=first_allocation,
        last_allocation_time=last_allocation,
    )


def validate_budget_constraints(
    budget_spent_to_date: Dict[str, Decimal],
    budgets_df: pd.DataFrame,
) -> None:
    """
    Validate budget constraints at end of simulation.
    
    Ensures no user exceeded their planned budget.
    
    Args:
        budget_spent_to_date: Dict of cumulative spend per user
        budgets_df: DataFrame with budget_planned per user
        
    Raises:
        BudgetConstraintError: If any user exceeded budget
    """
    violations = []
    
    for _, row in budgets_df.iterrows():
        user_id = row["user_id"]
        budget_planned = Decimal(str(row["budget_planned"]))
        budget_spent = budget_spent_to_date.get(user_id, Decimal("0.00"))
        
        # Allow small epsilon for float precision
        if budget_spent > budget_planned + Decimal("0.01"):
            violations.append(
                f"{user_id}: spent ${budget_spent:.2f} > "
                f"planned ${budget_planned:.2f} "
                f"(overspend: ${budget_spent - budget_planned:.2f})"
            )
    
    if violations:
        raise BudgetConstraintError(
            f"Budget constraints violated for {len(violations)} user(s):\n" +
            "\n".join(violations)
        )
    
    logger.info(
        f"Budget constraints validated: {len(budgets_df)} users, "
        f"no violations"
    )

