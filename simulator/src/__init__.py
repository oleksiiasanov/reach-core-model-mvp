"""
Auction-Based Allocation Simulator

Offline simulator for validating auction-based, budget-driven allocation
of paid impressions in category feed.
"""

__version__ = "0.1.0"
__author__ = "Reach Core Model Team"

# Expose main exception classes
from .errors import (
    SimulationError,
    ValidationError,
    SupplyConservationError,
    BudgetConstraintError,
)

__all__ = [
    "SimulationError",
    "ValidationError",
    "SupplyConservationError",
    "BudgetConstraintError",
]

