"""
CSV report generation for Campaign-Level Auction Simulator V2.

Generates 5 required output files per (country, variant):
1. comparison_per_user.csv - Fact vs sim comparison per user
2. comparison_per_ad.csv - Fact vs sim comparison per ad (NEW!)
3. supply_conservation.csv - Supply conservation validation
4. aggregate_metrics.csv - Summary statistics
5. budget_validation.csv - Budget constraint validation (campaign-level)

Total: 2 countries × 2 variants × 5 reports = 20 CSV files
"""

from typing import Dict, List
from pathlib import Path
import pandas as pd

from .logger import setup_logger
from .aggregation_v2 import aggregate_by_user, aggregate_by_ad
from .allocation_engine_v2 import CampaignAllocationResult
from .sim_state_v2 import CampaignSimulationState
from .campaign_tracker import Campaign

logger = setup_logger(__name__)


# ============================================================================
# REPORT GENERATION
# ============================================================================

def generate_comparison_per_user(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
    output_path: Path,
) -> None:
    """
    Generate comparison_per_user.csv.
    
    Uses aggregation_v2.aggregate_by_user() for user-level aggregation.
    
    Args:
        allocation_results: List of allocation results
        state: Simulation state
        campaigns: List of campaigns
        output_path: Path to output CSV file
    """
    logger.info(f"Generating comparison_per_user.csv for country {state.country_id}, variant {state.variant}...")
    
    # Use aggregation function
    df = aggregate_by_user(allocation_results, state, campaigns)
    
    # Write to CSV
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"✓ Generated comparison_per_user.csv with {len(df)} rows")


def generate_comparison_per_ad(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
    output_path: Path,
) -> None:
    """
    Generate comparison_per_ad.csv (NEW in V2).
    
    Uses aggregation_v2.aggregate_by_ad() for ad-level aggregation.
    
    Args:
        allocation_results: List of allocation results
        state: Simulation state
        campaigns: List of campaigns
        output_path: Path to output CSV file
    """
    logger.info(f"Generating comparison_per_ad.csv for country {state.country_id}, variant {state.variant}...")
    
    # Use aggregation function
    df = aggregate_by_ad(allocation_results, state, campaigns)
    
    # Write to CSV
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"✓ Generated comparison_per_ad.csv with {len(df)} rows")


def generate_supply_conservation(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    output_path: Path,
) -> None:
    """
    Generate supply_conservation.csv.
    
    Validates supply conservation per (hour, category_id).
    ALL rows must have delta = 0.
    
    Args:
        allocation_results: List of allocation results
        state: Simulation state
        output_path: Path to output CSV file
    """
    logger.info(f"Generating supply_conservation.csv for country {state.country_id}, variant {state.variant}...")
    
    # Get fixed supply from state
    fixed_supply = state.fixed_supply
    
    # Calculate simulated supply per hour-category
    sim_supply = {}
    for result in allocation_results:
        key = (result.hour, result.category_id)
        sim_supply[key] = result.supply_used
    
    # Build rows
    rows = []
    all_keys = set(fixed_supply.keys()) | set(sim_supply.keys())
    
    for key in sorted(all_keys):
        hour, category_id = key
        factual = fixed_supply.get(key, 0)
        simulated = sim_supply.get(key, 0)
        delta = simulated - factual
        conservation_rate = (1.0 if factual > 0 else 0.0) if delta == 0 else (simulated / factual if factual > 0 else 0.0)
        
        rows.append({
            "hour": hour.isoformat(),
            "category_id": category_id,
            "country_id": state.country_id,
            "variant": state.variant,
            "factual_supply": factual,
            "simulated_supply": simulated,
            "delta": delta,
            "conservation_rate": conservation_rate,
        })
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    # Validate all supply conserved
    violations = [r for r in rows if r["delta"] != 0]
    if violations:
        logger.error(f"Supply conservation violated in {len(violations)} hour-categories!")
        raise ValueError(f"Supply conservation validation failed: {len(violations)} violations")
    
    logger.info(f"✓ Generated supply_conservation.csv with {len(rows)} rows (all conserved)")


def generate_aggregate_metrics(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
    output_path: Path,
) -> None:
    """
    Generate aggregate_metrics.csv.
    
    Summary statistics comparing factual vs simulated allocation.
    
    Args:
        allocation_results: List of allocation results
        state: Simulation state
        campaigns: List of campaigns
        output_path: Path to output CSV file
    """
    logger.info(f"Generating aggregate_metrics.csv for country {state.country_id}, variant {state.variant}...")
    
    # Calculate totals
    total_impressions_factual = sum(
        b["total_impressions"] for b in state.factual_baseline.values()
    )
    total_impressions_simulated = sum(
        sum(result.allocations.values()) for result in allocation_results
    )
    
    total_spend_factual = sum(
        b["total_spend"] for b in state.factual_baseline.values()
    )
    
    # Calculate simulated spend
    price_lookup = state.price_per_impression
    total_spend_simulated = 0.0
    for result in allocation_results:
        category_id = result.category_id
        price = price_lookup.get(category_id, 0.0)
        for impressions in result.allocations.values():
            total_spend_simulated += impressions * price
    
    # Calculate budget utilization
    num_campaigns = len(state.factual_baseline)
    if num_campaigns > 0:
        avg_utilization_factual = sum(
            b["budget_utilization"] for b in state.factual_baseline.values()
        ) / num_campaigns
        
        # Calculate simulated utilization
        total_budget_planned = sum(state.budget_planned.values())
        avg_utilization_simulated = (
            total_spend_simulated / total_budget_planned
            if total_budget_planned > 0 else 0.0
        )
    else:
        avg_utilization_factual = 0.0
        avg_utilization_simulated = 0.0
    
    # Count active users
    campaign_lookup = {c.campaign_id: c for c in campaigns}
    active_users = set()
    for result in allocation_results:
        for campaign_id in result.allocations.keys():
            campaign = campaign_lookup.get(campaign_id)
            if campaign:
                active_users.add(campaign.user_id)
    active_users_count = len(active_users)
    
    # Build metrics row
    row = {
        "country_id": state.country_id,
        "variant": state.variant,
        "total_impressions_factual": total_impressions_factual,
        "total_impressions_simulated": total_impressions_simulated,
        "total_spend_factual": round(total_spend_factual, 2),
        "total_spend_simulated": round(total_spend_simulated, 2),
        "avg_budget_utilization_factual": round(avg_utilization_factual, 4),
        "avg_budget_utilization_simulated": round(avg_utilization_simulated, 4),
        "campaigns_count": num_campaigns,
        "active_users_count": active_users_count,
        "gini_coefficient": 0.0,  # TODO: Calculate Gini coefficient
    }
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame([row])
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"✓ Generated aggregate_metrics.csv")


def generate_budget_validation(
    state: CampaignSimulationState,
    campaigns: List[Campaign],
    output_path: Path,
) -> None:
    """
    Generate budget_validation.csv (campaign-level).
    
    Validates budget constraints per campaign.
    ALL rows must have violated = false.
    
    Args:
        state: Simulation state
        campaigns: List of campaigns
        output_path: Path to output CSV file
    """
    logger.info(f"Generating budget_validation.csv for country {state.country_id}, variant {state.variant}...")
    
    # Build rows from campaign budgets
    rows = []
    for campaign in campaigns:
        campaign_id = campaign.campaign_id
        budget_planned = state.budget_planned.get(campaign_id, 0.0)
        budget_spent = state.budget_spent_simulated.get(campaign_id, 0.0)
        budget_remaining = budget_planned - budget_spent
        utilization = (
            budget_spent / budget_planned if budget_planned > 0 else 0.0
        )
        violated = (budget_spent > budget_planned + 0.01)  # Small epsilon
        
        rows.append({
            "campaign_id": campaign_id,
            "ad_id": campaign.ad_id,
            "user_id": campaign.user_id,
            "country_id": state.country_id,
            "variant": state.variant,
            "budget_planned": round(budget_planned, 2),
            "budget_spent_simulated": round(budget_spent, 2),
            "budget_remaining": round(budget_remaining, 2),
            "utilization": round(utilization, 4),
            "violated": str(violated).lower(),
        })
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    # Validate no violations
    violations = [r for r in rows if r["violated"] == "true"]
    if violations:
        logger.error(f"Budget constraints violated for {len(violations)} campaigns!")
        raise ValueError(f"Budget validation failed: {len(violations)} violations")
    
    logger.info(f"✓ Generated budget_validation.csv with {len(rows)} rows (no violations)")


# ============================================================================
# BATCH REPORT GENERATION
# ============================================================================

def generate_all_reports_for_country_variant(
    allocation_results: List[CampaignAllocationResult],
    state: CampaignSimulationState,
    campaigns: List[Campaign],
    output_dir: Path,
) -> Dict[str, Path]:
    """
    Generate all 5 CSV reports for one (country, variant) combination.
    
    Args:
        allocation_results: List of allocation results
        state: Simulation state
        campaigns: List of campaigns
        output_dir: Directory to write CSV files (e.g., outputs/country_12_default/)
        
    Returns:
        Dict mapping report name to file path
    """
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    
    reports = {}
    
    # 1. Comparison per user
    user_path = output_dir / "comparison_per_user.csv"
    generate_comparison_per_user(allocation_results, state, campaigns, user_path)
    reports["comparison_per_user"] = user_path
    
    # 2. Comparison per ad (NEW!)
    ad_path = output_dir / "comparison_per_ad.csv"
    generate_comparison_per_ad(allocation_results, state, campaigns, ad_path)
    reports["comparison_per_ad"] = ad_path
    
    # 3. Supply conservation
    supply_path = output_dir / "supply_conservation.csv"
    generate_supply_conservation(allocation_results, state, supply_path)
    reports["supply_conservation"] = supply_path
    
    # 4. Aggregate metrics
    metrics_path = output_dir / "aggregate_metrics.csv"
    generate_aggregate_metrics(allocation_results, state, campaigns, metrics_path)
    reports["aggregate_metrics"] = metrics_path
    
    # 5. Budget validation
    budget_path = output_dir / "budget_validation.csv"
    generate_budget_validation(state, campaigns, budget_path)
    reports["budget_validation"] = budget_path
    
    logger.info(f"✓ Generated all 5 reports for country {state.country_id}, variant {state.variant}")
    
    return reports


def generate_all_reports_multi_country_variant(
    all_results: Dict[tuple, Dict],
    base_output_dir: Path,
) -> Dict[tuple, Dict[str, Path]]:
    """
    Generate all 20 CSV files (2 countries × 2 variants × 5 reports).
    
    Args:
        all_results: Dict mapping (country_id, variant) -> {
            'allocation_results': List[CampaignAllocationResult],
            'state': CampaignSimulationState,
            'campaigns': List[Campaign],
        }
        base_output_dir: Base output directory (e.g., outputs/)
        
    Returns:
        Dict mapping (country_id, variant) -> {report_name: path}
    """
    logger.info("=" * 70)
    logger.info("GENERATING ALL CSV REPORTS (20 files)")
    logger.info("=" * 70)
    
    all_reports = {}
    
    for (country_id, variant), data in all_results.items():
        # Create subdirectory: outputs/country_12_default/, etc.
        variant_dir = base_output_dir / f"country_{country_id}_{variant}"
        
        reports = generate_all_reports_for_country_variant(
            allocation_results=data["allocation_results"],
            state=data["state"],
            campaigns=data["campaigns"],
            output_dir=variant_dir,
        )
        
        all_reports[(country_id, variant)] = reports
    
    total_files = sum(len(reports) for reports in all_reports.values())
    logger.info("=" * 70)
    logger.info(f"ALL REPORTS GENERATED: {total_files} files")
    logger.info("=" * 70)
    
    return all_reports

