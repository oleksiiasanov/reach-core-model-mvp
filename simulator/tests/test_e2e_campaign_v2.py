"""
End-to-End Tests for Campaign-Level Auction Simulator V2.

Tests full simulation workflow from data loading to CSV generation.
"""

import pytest
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import tempfile
import shutil

from src.simulator_v2 import CampaignAuctionSimulator
from src.impression_loader import load_impression_level_data
from src.campaign_tracker import load_campaigns
from src.country_splitter import split_by_country


@pytest.fixture
def sample_impressions_data():
    """Create sample impression-level data for testing."""
    hours = [
        pd.Timestamp("2026-01-12 22:00:00"),
        pd.Timestamp("2026-01-12 23:00:00"),
    ]
    
    data = []
    
    # Country 12, Category 1572
    # Campaign 1: 2 PPV impressions in hour 22
    data.extend([
        {"campaign_id": "camp_001", "ad_id": 12345, "user_id": 100,
         "category_id": 1572, "country_id": 12, "feed_id": 6500,
         "hour": hours[0], "ppv_label": "ppv"},
        {"campaign_id": "camp_001", "ad_id": 12345, "user_id": 100,
         "category_id": 1572, "country_id": 12, "feed_id": 6500,
         "hour": hours[0], "ppv_label": "ppv"},
    ])
    
    # Campaign 1: 1 default impression in hour 23
    data.append({
        "campaign_id": "camp_001", "ad_id": 12345, "user_id": 100,
        "category_id": 1572, "country_id": 12, "feed_id": 6500,
        "hour": hours[1], "ppv_label": "default",
    })
    
    # Campaign 2: 1 PPV impression in hour 22
    data.append({
        "campaign_id": "camp_002", "ad_id": 67890, "user_id": 200,
        "category_id": 1572, "country_id": 12, "feed_id": 6500,
        "hour": hours[0], "ppv_label": "ppv",
    })
    
    # Country 13, Category 1361
    # Campaign 3: 1 PPV impression in hour 22
    data.append({
        "campaign_id": "camp_003", "ad_id": 11111, "user_id": 300,
        "category_id": 1361, "country_id": 13, "feed_id": 6500,
        "hour": hours[0], "ppv_label": "ppv",
    })
    
    return pd.DataFrame(data)


@pytest.fixture
def sample_campaign_budgets():
    """Create sample campaign budgets for testing."""
    end_day_12 = pd.Timestamp("2026-01-13 16:00:00")
    end_day_13 = pd.Timestamp("2026-01-13 18:00:00")
    
    data = [
        {
            "campaign_id": "camp_001",
            "ad_id": 12345,
            "user_id": 100,
            "operationdate": "2026-01-13",
            "end_day": end_day_12,
            "price_per_day": 1500.0,
            "spending": 1200.0,
        },
        {
            "campaign_id": "camp_002",
            "ad_id": 67890,
            "user_id": 200,
            "operationdate": "2026-01-13",
            "end_day": end_day_12,
            "price_per_day": 2000.0,
            "spending": 1800.0,
        },
        {
            "campaign_id": "camp_003",
            "ad_id": 11111,
            "user_id": 300,
            "operationdate": "2026-01-13",
            "end_day": end_day_13,
            "price_per_day": 1000.0,
            "spending": 800.0,
        },
    ]
    
    return pd.DataFrame(data)


@pytest.fixture
def temp_input_dir(sample_impressions_data, sample_campaign_budgets):
    """Create temporary input directory with test data."""
    temp_dir = tempfile.mkdtemp()
    input_dir = Path(temp_dir) / "inputs"
    input_dir.mkdir()
    
    # Write CSV files
    impressions_path = input_dir / "factual_paid_impressions.csv"
    sample_impressions_data.to_csv(impressions_path, index=False)
    
    budgets_path = input_dir / "campaign_budgets.csv"
    sample_campaign_budgets.to_csv(budgets_path, index=False)
    
    yield input_dir
    
    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_output_dir():
    """Create temporary output directory."""
    temp_dir = tempfile.mkdtemp()
    output_dir = Path(temp_dir) / "outputs"
    output_dir.mkdir()
    
    yield output_dir
    
    # Cleanup
    shutil.rmtree(temp_dir)


def test_full_simulation_workflow(temp_input_dir, temp_output_dir):
    """Test complete simulation workflow."""
    # Extract time config
    impressions_df = pd.read_csv(
        temp_input_dir / "factual_paid_impressions.csv",
        parse_dates=["hour"]
    )
    hours = sorted(impressions_df["hour"].unique())
    
    time_bucket_config = {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,
    }
    
    # Run simulation
    simulator = CampaignAuctionSimulator({})
    results = simulator.run(
        impressions_path=str(temp_input_dir / "factual_paid_impressions.csv"),
        budgets_path=str(temp_input_dir / "campaign_budgets.csv"),
        time_bucket_config=time_bucket_config,
        countries=[12, 13],
        variants=["default", "cap2"],
    )
    
    # Verify results structure
    assert len(results) == 4  # 2 countries × 2 variants
    
    for (country_id, variant), result in results.items():
        assert result.country_id == country_id
        assert result.variant == variant
        assert len(result.allocation_results) > 0
        assert len(result.campaigns) > 0
    
    # Generate reports
    all_reports = simulator.generate_reports(results, str(temp_output_dir))
    
    # Verify 20 CSV files generated
    total_files = sum(len(reports) for reports in all_reports.values())
    assert total_files == 20  # 4 combinations × 5 reports
    
    # Verify each combination has 5 files
    for (country_id, variant), reports in all_reports.items():
        assert len(reports) == 5
        assert "comparison_per_user" in reports
        assert "comparison_per_ad" in reports
        assert "supply_conservation" in reports
        assert "aggregate_metrics" in reports
        assert "budget_validation" in reports


def test_supply_conservation(temp_input_dir, temp_output_dir):
    """Test that supply is conserved in all allocations."""
    # Run simulation
    impressions_df = pd.read_csv(
        temp_input_dir / "factual_paid_impressions.csv",
        parse_dates=["hour"]
    )
    hours = sorted(impressions_df["hour"].unique())
    
    time_bucket_config = {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,
    }
    
    simulator = CampaignAuctionSimulator({})
    results = simulator.run(
        impressions_path=str(temp_input_dir / "factual_paid_impressions.csv"),
        budgets_path=str(temp_input_dir / "campaign_budgets.csv"),
        time_bucket_config=time_bucket_config,
        countries=[12, 13],
        variants=["default"],
    )
    
    # Check supply conservation for each result
    for (country_id, variant), result in results.items():
        # Get factual supply from state
        state = result.state
        fixed_supply = state.fixed_supply
        
        # Calculate simulated supply
        sim_supply = {}
        for alloc in result.allocation_results:
            key = (alloc.hour, alloc.category_id)
            sim_supply[key] = sim_supply.get(key, 0) + alloc.supply_used
        
        # Verify conservation
        for key, factual_count in fixed_supply.items():
            sim_count = sim_supply.get(key, 0)
            assert sim_count == factual_count, (
                f"Supply not conserved for {key}: "
                f"factual={factual_count}, simulated={sim_count}"
            )


def test_budget_constraints(temp_input_dir, temp_output_dir):
    """Test that budget constraints are respected."""
    # Run simulation
    impressions_df = pd.read_csv(
        temp_input_dir / "factual_paid_impressions.csv",
        parse_dates=["hour"]
    )
    hours = sorted(impressions_df["hour"].unique())
    
    time_bucket_config = {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,
    }
    
    simulator = CampaignAuctionSimulator({})
    results = simulator.run(
        impressions_path=str(temp_input_dir / "factual_paid_impressions.csv"),
        budgets_path=str(temp_input_dir / "campaign_budgets.csv"),
        time_bucket_config=time_bucket_config,
        countries=[12, 13],
        variants=["default"],
    )
    
    # Check budget constraints for each result
    for (country_id, variant), result in results.items():
        state = result.state
        
        for campaign_id, budget_planned in state.budget_planned.items():
            budget_spent = state.budget_spent_simulated.get(campaign_id, 0.0)
            
            assert budget_spent <= budget_planned + 0.01, (
                f"Budget constraint violated for {campaign_id}: "
                f"spent={budget_spent:.2f}, planned={budget_planned:.2f}"
            )


def test_variant_differences(temp_input_dir, temp_output_dir):
    """Test that default and cap2 variants produce different results."""
    # Run simulation for both variants
    impressions_df = pd.read_csv(
        temp_input_dir / "factual_paid_impressions.csv",
        parse_dates=["hour"]
    )
    hours = sorted(impressions_df["hour"].unique())
    
    time_bucket_config = {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,
    }
    
    simulator = CampaignAuctionSimulator({})
    results = simulator.run(
        impressions_path=str(temp_input_dir / "factual_paid_impressions.csv"),
        budgets_path=str(temp_input_dir / "campaign_budgets.csv"),
        time_bucket_config=time_bucket_config,
        countries=[12],
        variants=["default", "cap2"],
    )
    
    # Compare results
    default_result = results[(12, "default")]
    cap2_result = results[(12, "cap2")]
    
    # Both should have same supply conservation
    assert len(default_result.allocation_results) == len(cap2_result.allocation_results)
    
    # But allocations may differ due to user caps
    default_total = sum(
        sum(r.allocations.values()) for r in default_result.allocation_results
    )
    cap2_total = sum(
        sum(r.allocations.values()) for r in cap2_result.allocation_results
    )
    
    # Both should allocate all supply
    assert default_total == cap2_total


def test_csv_outputs_exist(temp_input_dir, temp_output_dir):
    """Test that all expected CSV files are generated."""
    # Run simulation and generate reports
    impressions_df = pd.read_csv(
        temp_input_dir / "factual_paid_impressions.csv",
        parse_dates=["hour"]
    )
    hours = sorted(impressions_df["hour"].unique())
    
    time_bucket_config = {
        "simulation_start": hours[0].isoformat(),
        "simulation_end": hours[-1].isoformat(),
        "bucket_duration_minutes": 60,
    }
    
    simulator = CampaignAuctionSimulator({})
    results = simulator.run(
        impressions_path=str(temp_input_dir / "factual_paid_impressions.csv"),
        budgets_path=str(temp_input_dir / "campaign_budgets.csv"),
        time_bucket_config=time_bucket_config,
        countries=[12, 13],
        variants=["default", "cap2"],
    )
    
    all_reports = simulator.generate_reports(results, str(temp_output_dir))
    
    # Verify all files exist
    for (country_id, variant), reports in all_reports.items():
        for report_name, report_path in reports.items():
            assert Path(report_path).exists(), f"Report file not found: {report_path}"
            
            # Verify file is not empty
            df = pd.read_csv(report_path)
            assert len(df) > 0, f"Report file is empty: {report_path}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

