"""
Cap Enforcer for Campaign-Level Auction Simulator V2.

This module enforces user-level campaign caps during allocation.

Key concepts:
- User Cap: Maximum number of active campaigns allowed per user simultaneously
- Cap-2 Variant: Limits to 2 campaigns per user
- Default Variant: No caps (unlimited campaigns per user)
"""

from typing import List, Dict
from src.campaign_tracker import Campaign
from src.logger import setup_logger

logger = setup_logger(__name__)


class CapEnforcer:
    """
    Enforce user-level campaign caps during allocation.
    
    Tracks how many campaigns each user has active and prevents
    allocation beyond the cap limit.
    """
    
    def __init__(self, max_per_user: int = 2):
        """
        Initialize cap enforcer.
        
        Args:
            max_per_user: Maximum active campaigns per user (default: 2)
        """
        self.max_per_user = max_per_user
        self.user_active_count: Dict[int, int] = {}  # {user_id: count}
        
        logger.info(f"CapEnforcer initialized: max {max_per_user} campaigns per user")
    
    def reset(self) -> None:
        """Reset active campaign counts (call at start of each hour)."""
        self.user_active_count.clear()
        logger.debug("CapEnforcer reset")
    
    def can_allocate(self, campaign: Campaign) -> bool:
        """
        Check if campaign can be allocated (user hasn't hit cap).
        
        Args:
            campaign: Campaign to check
            
        Returns:
            True if user has room for more campaigns
        """
        user_id = campaign.user_id
        current_count = self.user_active_count.get(user_id, 0)
        
        return current_count < self.max_per_user
    
    def record_allocation(self, campaign: Campaign) -> None:
        """
        Record that a campaign was allocated (increment user count).
        
        Args:
            campaign: Campaign that was allocated
        """
        user_id = campaign.user_id
        self.user_active_count[user_id] = self.user_active_count.get(user_id, 0) + 1
        
        logger.debug(
            f"User {user_id} now has {self.user_active_count[user_id]} active campaigns"
        )
    
    def filter_eligible_campaigns(
        self,
        ranked_campaigns: List[Campaign],
    ) -> List[Campaign]:
        """
        Filter campaigns to only those that can be allocated (user cap not exceeded).
        
        Args:
            ranked_campaigns: List of campaigns ranked by pressure
            
        Returns:
            Filtered list of eligible campaigns
        """
        eligible = []
        skipped = []
        
        for campaign in ranked_campaigns:
            if self.can_allocate(campaign):
                eligible.append(campaign)
            else:
                skipped.append(campaign)
        
        if skipped:
            logger.debug(
                f"CapEnforcer: {len(eligible)} eligible, {len(skipped)} skipped "
                f"(user cap exceeded)"
            )
        
        return eligible
    
    def get_user_active_count(self, user_id: int) -> int:
        """Get current active campaign count for a user."""
        return self.user_active_count.get(user_id, 0)
    
    def get_statistics(self) -> Dict:
        """
        Get statistics about cap enforcement.
        
        Returns:
            Dict with statistics
        """
        if not self.user_active_count:
            return {
                "max_per_user": self.max_per_user,
                "users_with_campaigns": 0,
                "total_active_campaigns": 0,
                "users_at_cap": 0,
            }
        
        users_at_cap = sum(
            1 for count in self.user_active_count.values()
            if count >= self.max_per_user
        )
        
        return {
            "max_per_user": self.max_per_user,
            "users_with_campaigns": len(self.user_active_count),
            "total_active_campaigns": sum(self.user_active_count.values()),
            "users_at_cap": users_at_cap,
            "avg_campaigns_per_user": (
                sum(self.user_active_count.values()) / len(self.user_active_count)
                if self.user_active_count else 0
            ),
        }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_cap_enforcer(variant: str) -> CapEnforcer:
    """
    Create appropriate cap enforcer for variant.
    
    Args:
        variant: 'default' (no caps) or 'cap2' (max 2 per user)
        
    Returns:
        CapEnforcer instance (or None for default variant)
    """
    if variant == "default":
        # No caps needed for default variant
        return None
    elif variant == "cap2":
        return CapEnforcer(max_per_user=2)
    else:
        raise ValueError(f"Unknown variant: {variant}. Expected 'default' or 'cap2'")


def apply_user_cap(
    ranked_campaigns: List[Campaign],
    max_per_user: int,
) -> List[Campaign]:
    """
    Apply user cap to ranked campaigns (convenience function).
    
    Args:
        ranked_campaigns: List of campaigns ranked by pressure
        max_per_user: Maximum campaigns per user
        
    Returns:
        Filtered list respecting user cap
    """
    if max_per_user is None or max_per_user <= 0:
        # No cap
        return ranked_campaigns
    
    enforcer = CapEnforcer(max_per_user=max_per_user)
    return enforcer.filter_eligible_campaigns(ranked_campaigns)

