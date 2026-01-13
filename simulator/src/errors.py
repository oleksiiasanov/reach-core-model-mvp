"""
Custom exception classes for auction-based allocation simulator.

Provides structured error handling with clear error messages
for different failure modes.
"""


class SimulationError(Exception):
    """Base exception for all simulation errors."""

    pass


class ValidationError(SimulationError):
    """
    Raised when input data validation fails.

    Examples:
        - Missing required CSV columns
        - Invalid data types
        - Missing required values
        - Schema mismatches
    """

    pass


class SupplyConservationError(SimulationError):
    """
    Raised when supply conservation requirement is violated.

    Supply conservation requires:
        sum(simulated_impressions) == sum(factual_impressions)
    per (time_bucket, category_id).

    This is a critical requirement - simulation must abort if violated.
    """

    pass


class BudgetConstraintError(SimulationError):
    """
    Raised when budget constraints are violated.

    Budget constraints require:
        - No advertiser spends more than budget_planned
        - remaining_budget >= 0 at all times
        - Spend tracking accurate and consistent

    This is a critical requirement - simulation must abort if violated.
    """

    pass

