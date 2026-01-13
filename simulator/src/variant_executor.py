"""
Variant Executor for Campaign-Level Auction Simulator V2.

This module orchestrates different simulation variants (default, cap-2).

Key concepts:
- Variant: Simulation configuration (default = no caps, cap2 = max 2 per user)
- VariantExecutor: Orchestrates simulation for specific variant
- Integration: Works with SimulationState, AllocationEngine, etc.
"""

from typing import List, Dict, Optional
import pandas as pd
from src.campaign_tracker import Campaign
from src.cap_enforcer import CapEnforcer, create_cap_enforcer
from src.logger import setup_logger

logger = setup_logger(__name__)


class VariantExecutor:
    """
    Execute simulation with specific variant rules.
    
    Variants:
    - 'default': No user-level campaign caps (unlimited)
    - 'cap2': Maximum 2 active campaigns per user simultaneously
    """
    
    def __init__(self, variant: str, config: Optional[Dict] = None):
        """
        Initialize variant executor.
        
        Args:
            variant: 'default' or 'cap2'
            config: Optional configuration dict
        """
        if variant not in ("default", "cap2"):
            raise ValueError(f"Unknown variant: {variant}. Expected 'default' or 'cap2'")
        
        self.variant = variant
        self.config = config or {}
        
        # Create cap enforcer if needed
        self.cap_enforcer = create_cap_enforcer(variant)
        
        logger.info(f"VariantExecutor initialized: variant='{variant}'")
        
        if self.cap_enforcer:
            logger.info(f"  Cap enforcer: max {self.cap_enforcer.max_per_user} campaigns per user")
        else:
            logger.info("  No cap enforcer (unlimited campaigns per user)")
    
    def apply_cap_filter(
        self,
        ranked_campaigns: List[Campaign],
    ) -> List[Campaign]:
        """
        Apply user cap filter to ranked campaigns.
        
        For 'default' variant: No filtering (return as-is)
        For 'cap2' variant: Filter to max 2 campaigns per user
        
        Args:
            ranked_campaigns: List of campaigns ranked by pressure
            
        Returns:
            Filtered list of campaigns respecting variant rules
        """
        if self.variant == "default":
            # No caps - return all campaigns
            return ranked_campaigns
        
        elif self.variant == "cap2":
            # Apply cap-2 filter
            if self.cap_enforcer is None:
                raise RuntimeError("Cap enforcer not initialized for cap2 variant")
            
            return self.cap_enforcer.filter_eligible_campaigns(ranked_campaigns)
        
        else:
            raise ValueError(f"Unknown variant: {self.variant}")
    
    def reset_for_hour(self) -> None:
        """
        Reset state for new hour (call at start of each hour).
        
        Resets cap enforcer counts.
        """
        if self.cap_enforcer:
            self.cap_enforcer.reset()
        
        logger.debug(f"VariantExecutor reset for new hour (variant={self.variant})")
    
    def record_allocation(self, campaign: Campaign) -> None:
        """
        Record that a campaign was allocated.
        
        Updates cap enforcer counts if applicable.
        
        Args:
            campaign: Campaign that was allocated
        """
        if self.cap_enforcer:
            self.cap_enforcer.record_allocation(campaign)
    
    def get_statistics(self) -> Dict:
        """
        Get statistics about variant execution.
        
        Returns:
            Dict with statistics
        """
        stats = {
            "variant": self.variant,
            "has_cap_enforcer": self.cap_enforcer is not None,
        }
        
        if self.cap_enforcer:
            stats.update(self.cap_enforcer.get_statistics())
        
        return stats


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_variant_executor(variant: str, config: Optional[Dict] = None) -> VariantExecutor:
    """
    Create variant executor for given variant.
    
    Args:
        variant: 'default' or 'cap2'
        config: Optional configuration
        
    Returns:
        VariantExecutor instance
    """
    return VariantExecutor(variant, config)


def get_all_variants() -> List[str]:
    """Get list of all supported variants."""
    return ["default", "cap2"]


def validate_variant(variant: str) -> None:
    """
    Validate variant name.
    
    Args:
        variant: Variant to validate
        
    Raises:
        ValueError: If variant is invalid
    """
    if variant not in get_all_variants():
        raise ValueError(
            f"Invalid variant: '{variant}'. "
            f"Expected one of: {get_all_variants()}"
        )


# ============================================================================
# VARIANT COMPARISON
# ============================================================================

def compare_variant_results(
    default_results: Dict,
    cap2_results: Dict,
) -> Dict:
    """
    Compare results between default and cap2 variants.
    
    Args:
        default_results: Results from default variant
        cap2_results: Results from cap2 variant
        
    Returns:
        Comparison dict with differences
    """
    comparison = {
        "variant_comparison": {
            "default": default_results,
            "cap2": cap2_results,
        },
        "differences": {},
    }
    
    # Calculate differences if both have same metrics
    if "total_impressions" in default_results and "total_impressions" in cap2_results:
        comparison["differences"]["impressions"] = (
            cap2_results["total_impressions"] - default_results["total_impressions"]
        )
    
    if "total_spend" in default_results and "total_spend" in cap2_results:
        comparison["differences"]["spend"] = (
            cap2_results["total_spend"] - default_results["total_spend"]
        )
    
    return comparison

