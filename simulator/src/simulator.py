"""
Main simulation orchestrator for auction-based paid impressions allocation.

Coordinates all simulation components to run bucket-by-bucket allocation
with strict supply conservation and budget constraints.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime
from decimal import Decimal
import pandas as pd

from .sim_state import SimulationState
from .auction_ranking import rank_eligible_users_for_bucket
from .allocation_engine import (
    allocate_impressions_for_bucket_category,
    AllocationResult,
)
from .billing import (
    calculate_spend,
    update_budget_spent,
    create_budget_snapshot,
    calculate_pacing_metrics,
    validate_budget_constraints,
    BudgetSnapshot,
    UserPacingMetrics,
)
from .errors import SimulationError, SupplyConservationError, BudgetConstraintError
from .logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class SimulationResults:
    """
    Complete simulation results with allocations, metrics, and metadata.
    
    Contains all data needed for analysis and comparison with factual baseline.
    """
    allocations: List[AllocationResult]
    budget_snapshots: List[BudgetSnapshot]
    pacing_metrics: List[UserPacingMetrics]
    factual_baseline: Dict
    metadata: Dict
    simulation_state: SimulationState  # Final state for inspection
    
    def get_total_impressions_sim(self) -> int:
        """Get total simulated impressions allocated."""
        return sum(sum(a.allocations.values()) for a in self.allocations)
    
    def get_total_spend_sim(self) -> Decimal:
        """Get total simulated spend."""
        total = Decimal("0.00")
        for alloc in self.allocations:
            category_id = alloc.category_id
            price = self.simulation_state.price_per_impression.get(category_id, 0.0)
            for user_id, impressions in alloc.allocations.items():
                total += calculate_spend(impressions, price)
        return total


class AuctionSimulator:
    """
    Main simulation orchestrator.
    
    Coordinates the full simulation workflow:
    1. Initialize state from input data
    2. Run bucket-by-bucket simulation loop
    3. Collect results and validate constraints
    4. Generate comparison metrics
    """
    
    def __init__(self, config: Dict):
        """
        Initialize simulator with configuration.
        
        Args:
            config: Configuration dict with simulation parameters
        """
        self.config = config
        self.state: Optional[SimulationState] = None
        self.results: List[AllocationResult] = []
        self.budget_snapshots: List[BudgetSnapshot] = []
        
        logger.info("AuctionSimulator initialized")
    
    def run(
        self,
        factual_df: pd.DataFrame,
        budgets_df: pd.DataFrame,
        time_bucket_config: Dict,
        category_metadata: Dict,
    ) -> SimulationResults:
        """
        Run full simulation from start to finish.
        
        Args:
            factual_df: Factual paid impressions data (spend column optional - will be auto-calculated)
            budgets_df: Ad placer budgets
            time_bucket_config: Time bucket configuration
            category_metadata: Category metadata
            
        Returns:
            SimulationResults with all allocations, metrics, and metadata
            
        Raises:
            SimulationError: If simulation fails
        """
        logger.info("=" * 70)
        logger.info("STARTING AUCTION-BASED ALLOCATION SIMULATION")
        logger.info("=" * 70)
        
        simulation_start = datetime.now()
        
        try:
            # Step 0: Auto-calculate spend if missing
            from .data_loader import auto_calculate_spend
            factual_df = auto_calculate_spend(factual_df, budgets_df)
            
            # Step 1: Initialize simulation state
            logger.info("Step 1: Initializing simulation state...")
            self.state = SimulationState(self.config)
            
            self.state.extract_fixed_supply(factual_df)
            logger.info(
                f"  Fixed supply extracted: "
                f"{len(self.state.fixed_supply)} bucket-category pairs"
            )
            
            self.state.calculate_prices(factual_df)
            logger.info(
                f"  Prices calculated: {len(self.state.price_per_impression)} categories"
            )
            
            self.state.compute_factual_baseline(factual_df, budgets_df)
            logger.info(
                f"  Factual baseline computed: {len(self.state.factual_baseline)} users"
            )
            
            self.state.initialize_budgets(budgets_df)
            logger.info(
                f"  Budgets initialized: {len(self.state.remaining_budget)} users"
            )
            
            # Step 2: Prepare simulation parameters
            logger.info("Step 2: Preparing simulation parameters...")
            
            simulation_start_time = pd.Timestamp(time_bucket_config["simulation_start"])
            simulation_end_time = pd.Timestamp(time_bucket_config["simulation_end"])
            bucket_duration_minutes = time_bucket_config["bucket_duration_minutes"]
            
            logger.info(f"  Simulation period: {simulation_start_time} to {simulation_end_time}")
            logger.info(f"  Bucket duration: {bucket_duration_minutes} minutes")
            
            # Step 3: Identify time buckets and categories
            time_buckets = self._get_time_buckets(factual_df)
            categories = self._get_categories(factual_df)
            
            logger.info(f"  Time buckets: {len(time_buckets)}")
            logger.info(f"  Categories: {len(categories)}")
            
            # Step 4: Run simulation loop
            logger.info("Step 4: Running simulation loop...")
            logger.info("-" * 70)
            
            for bucket_idx, time_bucket in enumerate(time_buckets, 1):
                logger.info(
                    f"Processing bucket {bucket_idx}/{len(time_buckets)}: "
                    f"{time_bucket}"
                )
                
                bucket_results = self.run_time_bucket(
                    time_bucket,
                    categories,
                    simulation_end_time,
                    bucket_duration_minutes,
                )
                
                self.results.extend(bucket_results)
                
                # Create budget snapshots for this bucket
                self._create_bucket_snapshots(
                    time_bucket,
                    budgets_df,
                    bucket_results,
                )
            
            logger.info("-" * 70)
            logger.info(f"Simulation loop complete: {len(self.results)} allocations")
            
            # Step 5: Calculate pacing metrics
            logger.info("Step 5: Calculating pacing metrics...")
            pacing_metrics = self._calculate_all_pacing_metrics(budgets_df)
            logger.info(f"  Pacing metrics calculated for {len(pacing_metrics)} users")
            
            # Step 6: Validate constraints
            logger.info("Step 6: Validating constraints...")
            self._validate_simulation(factual_df, budgets_df)
            logger.info("  All constraints validated ✓")
            
            # Step 7: Generate results
            simulation_end = datetime.now()
            duration = (simulation_end - simulation_start).total_seconds()
            
            logger.info("Step 7: Generating results...")
            
            results = SimulationResults(
                allocations=self.results,
                budget_snapshots=self.budget_snapshots,
                pacing_metrics=pacing_metrics,
                factual_baseline=self.state.factual_baseline,
                metadata={
                    "simulation_start": simulation_start.isoformat(),
                    "simulation_end": simulation_end.isoformat(),
                    "duration_seconds": duration,
                    "time_buckets": len(time_buckets),
                    "categories": len(categories),
                    "total_allocations": len(self.results),
                    "total_impressions_sim": sum(
                        sum(a.allocations.values()) for a in self.results
                    ),
                    "config": self.config,
                },
                simulation_state=self.state,
            )
            
            logger.info("=" * 70)
            logger.info("SIMULATION COMPLETE")
            logger.info(f"Duration: {duration:.2f} seconds")
            logger.info(f"Total impressions allocated: {results.get_total_impressions_sim():,}")
            logger.info(f"Total spend: ${results.get_total_spend_sim():.2f}")
            logger.info("=" * 70)
            
            return results
            
        except Exception as e:
            logger.error(f"Simulation failed: {e}")
            raise SimulationError(f"Simulation failed: {e}") from e
    
    def run_time_bucket(
        self,
        time_bucket: pd.Timestamp,
        categories: List[str],
        simulation_end: pd.Timestamp,
        bucket_duration_minutes: int,
    ) -> List[AllocationResult]:
        """
        Run simulation for one time bucket across all categories.
        
        Args:
            time_bucket: Current time bucket timestamp
            categories: List of category IDs to process
            simulation_end: End of simulation period
            bucket_duration_minutes: Duration of each bucket
            
        Returns:
            List of AllocationResult for this bucket
        """
        bucket_results = []
        
        for category_id in categories:
            # Check if this bucket-category has supply
            supply_key = (time_bucket, category_id)
            if supply_key not in self.state.fixed_supply:
                # No factual supply for this bucket-category, skip
                continue
            
            available_supply = self.state.fixed_supply[supply_key]
            
            if available_supply == 0:
                # Zero supply, skip allocation
                continue
            
            # Get price for category
            price = self.state.price_per_impression.get(category_id, 0.0)
            
            if price <= 0:
                logger.warning(
                    f"Invalid price for category {category_id}: {price}, skipping"
                )
                continue
            
            # Step 4.1: Identify eligible users
            eligible_users = self.identify_eligible_users(
                time_bucket,
                category_id,
            )
            
            if not eligible_users:
                # No eligible users with budget
                logger.warning(
                    f"  No eligible users for {time_bucket}/{category_id}, "
                    f"cannot allocate {available_supply} impressions"
                )
                # This will cause supply conservation error in allocation
                # Let allocation engine handle it
                continue
            
            # Step 4.2 & 4.3: Rank eligible users
            ranked_users = rank_eligible_users_for_bucket(
                eligible_users,
                self.state.remaining_budget,
                time_bucket,
                simulation_end,
                bucket_duration_minutes,
            )
            
            logger.debug(
                f"  {category_id}: {len(ranked_users)} users, "
                f"{available_supply} supply"
            )
            
            # Step 4.4: Allocate impressions
            # Note: allocate_impressions_for_bucket_category already updates remaining_budget
            try:
                allocations = allocate_impressions_for_bucket_category(
                    ranked_users,
                    available_supply,
                    price,
                    self.state.remaining_budget,
                )
                
                # Step 4.5: Update budget_spent_to_date tracking
                # (remaining_budget was already updated by allocation engine)
                for user_id, impressions in allocations.items():
                    spend = calculate_spend(impressions, price)
                    # Update cumulative spend tracking
                    current_spent = self.state.budget_spent_to_date.get(user_id, Decimal("0.00"))
                    self.state.budget_spent_to_date[user_id] = current_spent + spend
                
                # Create allocation result
                result = AllocationResult(
                    time_bucket=time_bucket,
                    category_id=category_id,
                    allocations=allocations,
                    supply_used=sum(allocations.values()),
                    supply_available=available_supply,
                )
                
                bucket_results.append(result)
                
            except (SupplyConservationError, BudgetConstraintError) as e:
                logger.error(
                    f"Allocation failed for {time_bucket}/{category_id}: {e}"
                )
                raise
        
        return bucket_results
    
    def identify_eligible_users(
        self,
        time_bucket: pd.Timestamp,
        category_id: str,
    ) -> List[str]:
        """
        Identify users eligible for allocation in this bucket-category.
        
        Eligible users must:
        - Have remaining_budget > 0
        - Have ads in this category (from factual data)
        
        Args:
            time_bucket: Current time bucket
            category_id: Category ID
            
        Returns:
            List of eligible user_ids
        """
        eligible = []
        
        # Get users who had impressions in this bucket-category factually
        # (This means they had ads in this category)
        bucket_category_key = (time_bucket, category_id)
        
        # Check all users with budget
        for user_id, remaining in self.state.remaining_budget.items():
            if remaining <= 0:
                # No budget left
                continue
            
            # Check if user had ads in this category factually
            # (We use factual baseline to determine category participation)
            if user_id in self.state.factual_baseline:
                user_factual = self.state.factual_baseline[user_id]
                # Simplified: if user had any impressions, they're eligible
                # In reality, we'd check category-specific participation
                # For MVP, we include all users with budget
                eligible.append(user_id)
        
        return eligible
    
    def _get_time_buckets(self, factual_df: pd.DataFrame) -> List[pd.Timestamp]:
        """
        Extract sorted list of time buckets from factual data.
        
        Ensures deterministic ordering (chronological).
        """
        time_buckets = sorted(factual_df["time_bucket"].unique())
        return time_buckets
    
    def _get_categories(self, factual_df: pd.DataFrame) -> List[str]:
        """
        Extract sorted list of categories from factual data.
        
        Ensures deterministic ordering (alphabetical).
        """
        categories = sorted(factual_df["category_id"].unique())
        return categories
    
    def _create_bucket_snapshots(
        self,
        time_bucket: pd.Timestamp,
        budgets_df: pd.DataFrame,
        bucket_results: List[AllocationResult],
    ) -> None:
        """
        Create budget snapshots for all users at this time bucket.
        
        Args:
            time_bucket: Current time bucket
            budgets_df: Budget data for all users
            bucket_results: Allocation results for this bucket
        """
        # Calculate impressions per user in this bucket
        impressions_by_user = {}
        for result in bucket_results:
            for user_id, impressions in result.allocations.items():
                impressions_by_user[user_id] = (
                    impressions_by_user.get(user_id, 0) + impressions
                )
        
        # Create snapshot for each user
        for _, row in budgets_df.iterrows():
            user_id = row["user_id"]
            budget_planned = Decimal(str(row["budget_planned"]))
            budget_spent = self.state.budget_spent_to_date.get(user_id, Decimal("0.00"))
            remaining_budget = Decimal(str(self.state.remaining_budget.get(user_id, 0.0)))
            impressions_allocated = impressions_by_user.get(user_id, 0)
            
            snapshot = create_budget_snapshot(
                user_id=user_id,
                time_bucket=time_bucket,
                budget_planned=budget_planned,
                budget_spent=budget_spent,
                remaining_budget=remaining_budget,
                impressions_allocated=impressions_allocated,
            )
            
            self.budget_snapshots.append(snapshot)
    
    def _calculate_all_pacing_metrics(
        self,
        budgets_df: pd.DataFrame,
    ) -> List[UserPacingMetrics]:
        """
        Calculate pacing metrics for all users.
        
        Args:
            budgets_df: Budget data for all users
            
        Returns:
            List of UserPacingMetrics
        """
        pacing_metrics = []
        
        for _, row in budgets_df.iterrows():
            user_id = row["user_id"]
            budget_planned = Decimal(str(row["budget_planned"]))
            
            # Get snapshots for this user
            user_snapshots = [
                s for s in self.budget_snapshots if s.user_id == user_id
            ]
            
            # Calculate metrics
            metrics = calculate_pacing_metrics(
                user_id,
                user_snapshots,
                budget_planned,
            )
            
            pacing_metrics.append(metrics)
        
        return pacing_metrics
    
    def _validate_simulation(
        self,
        factual_df: pd.DataFrame,
        budgets_df: pd.DataFrame,
    ) -> None:
        """
        Validate simulation results meet all constraints.
        
        Args:
            factual_df: Factual data for supply comparison
            budgets_df: Budget data for constraint checking
            
        Raises:
            SupplyConservationError: If supply not conserved
            BudgetConstraintError: If budget constraints violated
        """
        # Validate supply conservation
        factual_total = factual_df["paid_impressions"].sum()
        simulated_total = sum(sum(a.allocations.values()) for a in self.results)
        
        if factual_total != simulated_total:
            raise SupplyConservationError(
                f"Global supply conservation violated: "
                f"factual {factual_total}, simulated {simulated_total}"
            )
        
        logger.info(f"  Supply conservation: {factual_total} == {simulated_total} ✓")
        
        # Validate budget constraints
        validate_budget_constraints(
            self.state.budget_spent_to_date,
            budgets_df,
        )
        
        logger.info(f"  Budget constraints: all users within budget ✓")

