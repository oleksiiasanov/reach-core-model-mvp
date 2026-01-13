"""
Simulation state management.

Manages core simulation state including fixed supply extraction,
price calculation, factual baseline metrics, and budget tracking.
"""

from typing import Dict, Tuple, Any
from decimal import Decimal
from collections import defaultdict
import pandas as pd

from .logger import setup_logger

logger = setup_logger(__name__)


class SimulationState:
    """
    Core simulation state container.
    
    Manages all state required for auction-based allocation simulation:
    - Fixed supply per (time_bucket, category_id)
    - Price per impression per category
    - Factual baseline metrics
    - Budget tracking
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize simulation state.
        
        Args:
            config: Configuration dict from time_bucket_config.csv
        """
        self.config = config
        
        # Fixed supply: {(time_bucket, category_id): total_impressions}
        self.fixed_supply: Dict[Tuple[pd.Timestamp, str], int] = {}
        
        # Price per impression: {category_id: price}
        self.price_per_impression: Dict[str, float] = {}
        
        # Factual baseline: {user_id: {metrics}}
        self.factual_baseline: Dict[str, Dict[str, Any]] = {}
        
        # Budget tracking: {user_id: remaining_budget}
        self.remaining_budget: Dict[str, Decimal] = {}
        
        # Budget spent to date: {user_id: amount_spent}
        self.budget_spent_to_date: Dict[str, Decimal] = {}
        
        # Track budget planned for calculations
        self.budget_planned: Dict[str, Decimal] = {}
        
        logger.info("SimulationState initialized")

    def extract_fixed_supply(self, factual_df: pd.DataFrame) -> None:
        """
        Extract and store fixed supply per (time_bucket, category_id).
        
        Aggregates impressions from factual data to determine how many
        impressions were delivered in each bucket-category combination.
        This becomes the fixed supply that simulation must redistribute.
        
        Args:
            factual_df: Factual paid impressions DataFrame
        """
        logger.info("Extracting fixed supply per (time_bucket, category_id)")
        
        # Group by time_bucket and category_id, sum impressions
        supply = (
            factual_df
            .groupby(["time_bucket", "category_id"], sort=True)["paid_impressions"]
            .sum()
        )
        
        # Store in dict with sorted keys for determinism
        self.fixed_supply = {}
        for (time_bucket, category_id), impressions in supply.items():
            key = (time_bucket, category_id)
            self.fixed_supply[key] = int(impressions)
        
        # Sort dict by keys for deterministic iteration
        self.fixed_supply = dict(sorted(self.fixed_supply.items()))
        
        logger.info(
            f"✓ Extracted fixed supply for {len(self.fixed_supply)} "
            f"(time_bucket, category_id) combinations"
        )
        
        # Log summary statistics
        total_supply = sum(self.fixed_supply.values())
        logger.info(f"  Total supply across all buckets: {total_supply:,} impressions")

    def calculate_prices(self, factual_df: pd.DataFrame) -> None:
        """
        Calculate price_per_impression per category.
        
        Formula: price = sum(spend) / sum(impressions) per category
        
        Handles edge case where category has zero impressions
        (skips that category with warning).
        
        Args:
            factual_df: Factual paid impressions DataFrame
        """
        logger.info("Calculating price per impression per category")
        
        # Group by category, sum spend and impressions
        category_stats = factual_df.groupby("category_id", sort=True).agg({
            "spend": "sum",
            "paid_impressions": "sum",
        })
        
        self.price_per_impression = {}
        
        for category_id, row in category_stats.iterrows():
            total_spend = float(row["spend"])
            total_impressions = int(row["paid_impressions"])
            
            # Handle division by zero
            if total_impressions == 0:
                logger.warning(
                    f"Category '{category_id}' has 0 impressions, "
                    f"skipping price calculation"
                )
                continue
            
            # Calculate average price (use float for decimal precision)
            price = total_spend / total_impressions
            self.price_per_impression[category_id] = price
        
        # Sort dict by keys for determinism
        self.price_per_impression = dict(sorted(self.price_per_impression.items()))
        
        logger.info(
            f"✓ Calculated prices for {len(self.price_per_impression)} categories"
        )
        
        # Log sample prices
        if self.price_per_impression:
            sample_cat = list(self.price_per_impression.keys())[0]
            sample_price = self.price_per_impression[sample_cat]
            logger.info(
                f"  Sample: {sample_cat} = ${sample_price:.4f} per impression"
            )

    def compute_factual_baseline(
        self,
        factual_df: pd.DataFrame,
        budgets_df: pd.DataFrame,
    ) -> None:
        """
        Compute factual baseline metrics for comparison.
        
        Aggregates factual impressions per user and calculates:
        - Total impressions per user
        - Total spend per user (impressions × price_per_impression)
        - Budget utilization per user (total_spend / budget_planned)
        
        Args:
            factual_df: Factual paid impressions DataFrame
            budgets_df: Ad placer budgets DataFrame
        """
        logger.info("Computing factual baseline metrics")
        
        # Create budget lookup
        budget_lookup = dict(zip(budgets_df["user_id"], budgets_df["budget_planned"]))
        
        # Group by user_id, category_id, time_bucket
        # This preserves the granularity for detailed comparison
        baseline_groups = factual_df.groupby(
            ["user_id", "time_bucket", "category_id"],
            sort=True
        )
        
        # Build baseline per user with detailed breakdown
        user_details = defaultdict(list)
        
        for (user_id, time_bucket, category_id), group in baseline_groups:
            impressions = int(group["paid_impressions"].sum())
            
            # Calculate spend using price_per_impression
            price = self.price_per_impression.get(category_id, 0.0)
            spend = impressions * price
            
            user_details[user_id].append({
                "time_bucket": time_bucket,
                "category_id": category_id,
                "impressions": impressions,
                "spend": spend,
            })
        
        # Aggregate to user level for baseline metrics
        self.factual_baseline = {}
        
        for user_id in sorted(user_details.keys()):
            details = user_details[user_id]
            
            total_impressions = sum(d["impressions"] for d in details)
            total_spend = sum(d["spend"] for d in details)
            
            budget_planned = budget_lookup.get(user_id, 0.0)
            budget_utilization = (
                total_spend / budget_planned if budget_planned > 0 else 0.0
            )
            
            self.factual_baseline[user_id] = {
                "total_impressions": total_impressions,
                "total_spend": total_spend,
                "budget_utilization": budget_utilization,
                "details": details,  # Per bucket-category breakdown
            }
        
        logger.info(
            f"✓ Computed factual baseline for {len(self.factual_baseline)} users"
        )
        
        # Log summary
        total_factual_impressions = sum(
            b["total_impressions"] for b in self.factual_baseline.values()
        )
        total_factual_spend = sum(
            b["total_spend"] for b in self.factual_baseline.values()
        )
        logger.info(
            f"  Total factual impressions: {total_factual_impressions:,}"
        )
        logger.info(
            f"  Total factual spend: ${total_factual_spend:,.2f}"
        )

    def initialize_budgets(self, budgets_df: pd.DataFrame) -> None:
        """
        Initialize remaining_budget from ad_placer_budgets.
        
        Formula:
        - remaining_budget = budget_planned - budget_spent_start
        - budget_spent_to_date = budget_spent_start
        
        Args:
            budgets_df: Ad placer budgets DataFrame
        """
        logger.info("Initializing budgets")
        
        for _, row in budgets_df.iterrows():
            user_id = row["user_id"]
            budget_planned = Decimal(str(row["budget_planned"]))
            budget_spent_start = Decimal(str(row["budget_spent_start"]))
            
            # Calculate remaining budget
            remaining = budget_planned - budget_spent_start
            
            # Store budget tracking
            self.budget_planned[user_id] = budget_planned
            self.remaining_budget[user_id] = float(remaining)  # Store as float for calculations
            self.budget_spent_to_date[user_id] = budget_spent_start
        
        # Sort dicts for determinism
        self.budget_planned = dict(sorted(self.budget_planned.items()))
        self.remaining_budget = dict(sorted(self.remaining_budget.items()))
        self.budget_spent_to_date = dict(sorted(self.budget_spent_to_date.items()))
        
        logger.info(f"✓ Initialized budgets for {len(self.remaining_budget)} users")
        
        # Log summary
        total_budget = sum(float(b) for b in self.budget_planned.values())
        total_remaining = sum(float(b) for b in self.remaining_budget.values())
        logger.info(f"  Total budget planned: ${total_budget:,.2f}")
        logger.info(f"  Total budget remaining: ${total_remaining:,.2f}")

    def get_time_buckets(self) -> list:
        """
        Get sorted list of time buckets from fixed supply.
        
        Returns:
            Sorted list of unique time_bucket timestamps
        """
        time_buckets = sorted(set(tb for tb, _ in self.fixed_supply.keys()))
        return time_buckets

    def get_categories_for_bucket(self, time_bucket: pd.Timestamp) -> list:
        """
        Get sorted list of categories for a specific time bucket.
        
        Args:
            time_bucket: Time bucket timestamp
            
        Returns:
            Sorted list of category IDs for this bucket
        """
        categories = sorted([
            cat for tb, cat in self.fixed_supply.keys()
            if tb == time_bucket
        ])
        return categories

    def get_supply(self, time_bucket: pd.Timestamp, category_id: str) -> int:
        """
        Get fixed supply for a specific (time_bucket, category_id).
        
        Args:
            time_bucket: Time bucket timestamp
            category_id: Category ID
            
        Returns:
            Number of impressions (supply) for this bucket-category
        """
        return self.fixed_supply.get((time_bucket, category_id), 0)

