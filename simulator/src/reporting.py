"""
CSV report generation for simulation results.

Generates 4 required output files:
1. comparison_per_user.csv - Fact vs sim comparison per user
2. supply_conservation.csv - Supply conservation validation
3. aggregate_metrics.csv - Summary statistics
4. budget_validation.csv - Budget constraint validation
"""

from typing import Dict, List
from pathlib import Path
import pandas as pd
from decimal import Decimal

from .simulator import SimulationResults
from .billing import BudgetSnapshot
from .logger import setup_logger

logger = setup_logger(__name__)


def generate_comparison_per_user(
    simulation_results: SimulationResults,
    output_path: str,
) -> None:
    """
    Generate comparison_per_user.csv.
    
    Compares factual vs simulated allocation per user with delta calculations.
    
    Args:
        simulation_results: Complete simulation results
        output_path: Path to output CSV file
    """
    logger.info("Generating comparison_per_user.csv...")
    
    # Extract factual baseline
    factual_baseline = simulation_results.factual_baseline
    
    # Calculate simulated totals per user
    sim_impressions_by_user = {}
    sim_spend_by_user = {}
    
    for alloc in simulation_results.allocations:
        category_id = alloc.category_id
        price = simulation_results.simulation_state.price_per_impression.get(category_id, 0.0)
        
        for user_id, impressions in alloc.allocations.items():
            sim_impressions_by_user[user_id] = sim_impressions_by_user.get(user_id, 0) + impressions
            sim_spend_by_user[user_id] = sim_spend_by_user.get(user_id, 0.0) + (impressions * price)
    
    # Build comparison rows
    rows = []
    all_users = set(factual_baseline.keys()) | set(sim_impressions_by_user.keys())
    
    for user_id in sorted(all_users):
        factual = factual_baseline.get(user_id, {})
        factual_impressions = factual.get("total_impressions", 0)
        factual_spend = factual.get("total_spend", 0.0)
        factual_budget_planned = factual.get("budget_planned", 0.0)
        
        sim_impressions = sim_impressions_by_user.get(user_id, 0)
        sim_spend = sim_spend_by_user.get(user_id, 0.0)
        
        # Calculate deltas
        delta_impressions = sim_impressions - factual_impressions
        delta_spend = sim_spend - factual_spend
        
        # Calculate budget utilization
        factual_utilization = (factual_spend / factual_budget_planned) if factual_budget_planned > 0 else 0.0
        sim_utilization = (sim_spend / factual_budget_planned) if factual_budget_planned > 0 else 0.0
        
        rows.append({
            "user_id": user_id,
            "factual_impressions": factual_impressions,
            "simulated_impressions": sim_impressions,
            "delta_impressions": delta_impressions,
            "factual_spend": round(factual_spend, 2),
            "simulated_spend": round(sim_spend, 2),
            "delta_spend": round(delta_spend, 2),
            "budget_planned": round(factual_budget_planned, 2),
            "factual_budget_utilization": round(factual_utilization, 4),
            "simulated_budget_utilization": round(sim_utilization, 4),
        })
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"✓ Generated comparison_per_user.csv with {len(rows)} rows")


def generate_supply_conservation(
    simulation_results: SimulationResults,
    output_path: str,
) -> None:
    """
    Generate supply_conservation.csv.
    
    Validates supply conservation per (time_bucket, category_id).
    ALL rows must have delta = 0.
    
    Args:
        simulation_results: Complete simulation results
        output_path: Path to output CSV file
    """
    logger.info("Generating supply_conservation.csv...")
    
    # Get fixed supply from state
    fixed_supply = simulation_results.simulation_state.fixed_supply
    
    # Calculate simulated supply per bucket-category
    sim_supply = {}
    for alloc in simulation_results.allocations:
        key = (alloc.time_bucket, alloc.category_id)
        sim_supply[key] = alloc.supply_used
    
    # Build rows
    rows = []
    all_keys = set(fixed_supply.keys()) | set(sim_supply.keys())
    
    for key in sorted(all_keys):
        time_bucket, category_id = key
        factual = fixed_supply.get(key, 0)
        simulated = sim_supply.get(key, 0)
        delta = simulated - factual
        supply_conserved = (delta == 0)
        
        rows.append({
            "time_bucket": time_bucket.isoformat(),
            "category_id": category_id,
            "factual_supply": factual,
            "simulated_supply": simulated,
            "delta": delta,
            "supply_conserved": str(supply_conserved).lower(),
        })
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    # Validate all supply conserved
    violations = [r for r in rows if r["delta"] != 0]
    if violations:
        logger.error(f"Supply conservation violated in {len(violations)} bucket-categories!")
        raise ValueError(f"Supply conservation validation failed: {len(violations)} violations")
    
    logger.info(f"✓ Generated supply_conservation.csv with {len(rows)} rows (all conserved)")


def generate_aggregate_metrics(
    simulation_results: SimulationResults,
    output_path: str,
) -> None:
    """
    Generate aggregate_metrics.csv.
    
    Summary statistics comparing factual vs simulated allocation.
    
    Args:
        simulation_results: Complete simulation results
        output_path: Path to output CSV file
    """
    logger.info("Generating aggregate_metrics.csv...")
    
    factual_baseline = simulation_results.factual_baseline
    
    # Calculate factual totals
    total_impressions_factual = sum(u.get("total_impressions", 0) for u in factual_baseline.values())
    total_spend_factual = sum(u.get("total_spend", 0.0) for u in factual_baseline.values())
    
    # Calculate simulated totals
    total_impressions_simulated = simulation_results.get_total_impressions_sim()
    total_spend_simulated = float(simulation_results.get_total_spend_sim())
    
    # Calculate budget utilization
    num_users = len(factual_baseline)
    if num_users > 0:
        avg_utilization_factual = sum(
            u.get("total_spend", 0.0) / u.get("budget_planned", 1.0)
            for u in factual_baseline.values()
        ) / num_users
        
        # Get simulated utilization from pacing metrics
        avg_utilization_simulated = sum(
            m.utilization for m in simulation_results.pacing_metrics
        ) / len(simulation_results.pacing_metrics) if simulation_results.pacing_metrics else 0.0
    else:
        avg_utilization_factual = 0.0
        avg_utilization_simulated = 0.0
    
    # Calculate improvement metrics
    improved_count = 0
    degraded_20pct_count = 0
    
    for user_id, factual in factual_baseline.items():
        factual_impr = factual.get("total_impressions", 0)
        
        # Find simulated impressions
        sim_impr = 0
        for alloc in simulation_results.allocations:
            sim_impr += alloc.allocations.get(user_id, 0)
        
        # Check improvement (more impressions = better)
        if sim_impr > factual_impr:
            improved_count += 1
        
        # Check degradation >20%
        if factual_impr > 0:
            pct_change = ((sim_impr - factual_impr) / factual_impr)
            if pct_change < -0.20:  # Lost more than 20%
                degraded_20pct_count += 1
    
    pct_improved = (improved_count / num_users * 100) if num_users > 0 else 0.0
    pct_degraded_20pct = (degraded_20pct_count / num_users * 100) if num_users > 0 else 0.0
    
    # Build metrics
    rows = [
        {"metric": "total_impressions_factual", "value": total_impressions_factual, "unit": "impressions"},
        {"metric": "total_impressions_simulated", "value": total_impressions_simulated, "unit": "impressions"},
        {"metric": "total_spend_factual", "value": round(total_spend_factual, 2), "unit": "dollars"},
        {"metric": "total_spend_simulated", "value": round(total_spend_simulated, 2), "unit": "dollars"},
        {"metric": "avg_budget_utilization_factual", "value": round(avg_utilization_factual, 4), "unit": "ratio"},
        {"metric": "avg_budget_utilization_simulated", "value": round(avg_utilization_simulated, 4), "unit": "ratio"},
        {"metric": "pct_advertisers_improved", "value": round(pct_improved, 2), "unit": "percent"},
        {"metric": "pct_advertisers_degraded_20pct", "value": round(pct_degraded_20pct, 2), "unit": "percent"},
    ]
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"✓ Generated aggregate_metrics.csv with {len(rows)} metrics")


def generate_budget_validation(
    simulation_results: SimulationResults,
    output_path: str,
) -> None:
    """
    Generate budget_validation.csv.
    
    Validates budget constraints per user.
    ALL rows must have budget_violated = false.
    
    Args:
        simulation_results: Complete simulation results
        output_path: Path to output CSV file
    """
    logger.info("Generating budget_validation.csv...")
    
    # Build rows from pacing metrics
    rows = []
    for metrics in simulation_results.pacing_metrics:
        budget_planned = float(metrics.budget_planned)
        budget_spent = float(metrics.budget_spent)
        remaining_budget = budget_planned - budget_spent
        budget_violated = (budget_spent > budget_planned)
        
        rows.append({
            "user_id": metrics.user_id,
            "budget_planned": round(budget_planned, 2),
            "budget_spent": round(budget_spent, 2),
            "remaining_budget": round(remaining_budget, 2),
            "budget_violated": str(budget_violated).lower(),
        })
    
    # Create DataFrame and write to CSV
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8")
    
    # Validate no violations
    violations = [r for r in rows if r["budget_violated"] == "true"]
    if violations:
        logger.error(f"Budget constraints violated for {len(violations)} users!")
        raise ValueError(f"Budget validation failed: {len(violations)} violations")
    
    logger.info(f"✓ Generated budget_validation.csv with {len(rows)} rows (no violations)")


def generate_all_reports(
    simulation_results: SimulationResults,
    output_dir: str,
) -> Dict[str, str]:
    """
    Generate all 4 required CSV reports.
    
    Args:
        simulation_results: Complete simulation results
        output_dir: Directory to write CSV files
        
    Returns:
        Dict mapping report name to file path
    """
    logger.info("=" * 70)
    logger.info("GENERATING CSV REPORTS")
    logger.info("=" * 70)
    
    # Ensure output directory exists
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Generate each report
    reports = {}
    
    # 1. Comparison per user
    comparison_path = output_path / "comparison_per_user.csv"
    generate_comparison_per_user(simulation_results, str(comparison_path))
    reports["comparison_per_user"] = str(comparison_path)
    
    # 2. Supply conservation
    supply_path = output_path / "supply_conservation.csv"
    generate_supply_conservation(simulation_results, str(supply_path))
    reports["supply_conservation"] = str(supply_path)
    
    # 3. Aggregate metrics
    metrics_path = output_path / "aggregate_metrics.csv"
    generate_aggregate_metrics(simulation_results, str(metrics_path))
    reports["aggregate_metrics"] = str(metrics_path)
    
    # 4. Budget validation
    budget_path = output_path / "budget_validation.csv"
    generate_budget_validation(simulation_results, str(budget_path))
    reports["budget_validation"] = str(budget_path)
    
    logger.info("=" * 70)
    logger.info(f"ALL REPORTS GENERATED: {len(reports)} files")
    logger.info("=" * 70)
    
    return reports

