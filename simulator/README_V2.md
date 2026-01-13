# Campaign-Level Auction Simulator V2

**Version 2.0.0**

An offline simulation tool that validates auction-based allocation at the **campaign level** with multi-country and multi-variant support.

## Overview

This simulator implements **Campaign-Level Auction V2** to test whether replacing current paid impressions allocation with an auction-based, budget-pacing model improves value delivery for advertisers.

### Key Features (V2)

- ✅ **Campaign-Level Allocation** - Tracks individual campaigns (not just users)
- ✅ **Multi-Country Support** - Separate simulations for countries 12 and 13
- ✅ **Multi-Variant Testing** - Default (no caps) and Cap-2 (max 2 campaigns per user)
- ✅ **Impression-Level Data** - Each row = 1 impression (not aggregated)
- ✅ **Dynamic PPV Handling** - Models paid→free transitions
- ✅ **20 CSV Reports** - 2 countries × 2 variants × 5 reports
- ✅ **Dual Aggregation** - User-level and ad-level comparison

### What It Does

- **Loads** impression-level data (each row = 1 impression)
- **Tracks** campaigns with 24-hour budget windows
- **Splits** data by country for independent simulations
- **Runs** both variants (default, cap-2) per country
- **Allocates** impressions using pressure-based auction
- **Generates** 20 CSV reports with fact vs sim comparison

### What It Doesn't Do

- ❌ Does NOT simulate organic ranking
- ❌ Does NOT simulate feed ranking or UI behavior
- ❌ Does NOT change total impression volume (supply is conserved)
- ❌ Does NOT affect production systems (offline simulation only)

## Installation

### Prerequisites

- **Python 3.10+** (required)
- **pip** (Python package manager)

### Setup

```bash
# Navigate to simulator directory
cd simulator

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Run Simulation with Real Data

```bash
# Step 1: Prepare your data (see Data Preparation below)
# Place CSV files in data/inputs/

# Step 2: Run simulation
python3 run_simulation_v2.py \
  --input-dir data/inputs \
  --output-dir data/outputs

# Step 3: View results
ls data/outputs/
# Output:
# country_12_default/
# country_12_cap2/
# country_13_default/
# country_13_cap2/
```

**Expected output**: 20 CSV files generated (4 combinations × 5 reports).

### Run with Specific Countries/Variants

```bash
# Run only country 12, default variant
python3 run_simulation_v2.py \
  -i data/inputs \
  -o data/outputs \
  --countries 12 \
  --variants default

# Run only cap-2 variant for all countries
python3 run_simulation_v2.py \
  -i data/inputs \
  -o data/outputs \
  --variants cap2
```

## Input Requirements

The simulator requires 2 CSV files in the input directory.

### 1. factual_paid_impressions.csv (IMPRESSION-LEVEL)

**Each row = 1 impression** (not aggregated!)

**Required columns:**
- `campaign_id` (string) - Unique campaign identifier
- `ad_id` (integer) - Ad identifier
- `user_id` (integer) - Ad placer user ID
- `category_id` (integer) - Category identifier
- `country_id` (integer) - Country identifier (12 or 13)
- `feed_id` (integer) - Feed identifier (currently 6500)
- `hour` (datetime) - Hour when impression received (YYYY-MM-DD HH:MM:SS)
- `ppv_label` (string) - 'ppv' (paid) or 'default' (free)

**Example:**
```csv
campaign_id,ad_id,user_id,category_id,country_id,feed_id,hour,ppv_label
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
camp_001,77438482,14757958,1572,12,6500,2026-01-12 23:00:00,default
```

### 2. campaign_budgets.csv

**Budget per campaign** (not per user).

**Required columns:**
- `campaign_id` (string) - Unique campaign identifier
- `ad_id` (integer) - Ad identifier
- `user_id` (integer) - Ad placer user ID
- `operationdate` (date) - Operation date
- `end_day` (datetime) - Predicted campaign end time (YYYY-MM-DD HH:MM:SS)
- `price_per_day` (float) - Budget for this campaign
- `spending` (float) - Actual amount spent

**Example:**
```csv
campaign_id,ad_id,user_id,operationdate,end_day,price_per_day,spending
camp_001,77438482,14757958,2026-01-12,2026-01-12 16:02:53,1500.0,1500.0
camp_002,79327855,17404877,2026-01-12,2026-01-12 18:30:00,2000.0,2000.0
```

**Note:** `end_day` is used to calculate `start_time = end_day - 24 hours`.

## Output Structure

The simulator generates **20 CSV files** organized by country and variant:

```
outputs/
├── country_12_default/
│   ├── comparison_per_user.csv      # User-level aggregation
│   ├── comparison_per_ad.csv        # Ad-level aggregation (NEW!)
│   ├── supply_conservation.csv      # Supply validation
│   ├── aggregate_metrics.csv        # Summary statistics
│   └── budget_validation.csv        # Budget constraint validation
├── country_12_cap2/
│   └── (same 5 files)
├── country_13_default/
│   └── (same 5 files)
└── country_13_cap2/
    └── (same 5 files)
```

### Report Descriptions

1. **comparison_per_user.csv** - Aggregates all campaigns per user
2. **comparison_per_ad.csv** - Aggregates all campaigns per ad (NEW in V2!)
3. **supply_conservation.csv** - Validates supply = factual per (hour, category)
4. **aggregate_metrics.csv** - Summary statistics per country-variant
5. **budget_validation.csv** - Validates budget constraints per campaign

## Algorithm

### Pressure-Based Ranking

Campaigns are ranked by **pressure score**:

```
pressure = remaining_budget / max(remaining_hours, 1.0)
```

- **Higher pressure** = more urgent (less time, more budget)
- **Default campaigns** (budget=0) have pressure=0 (lowest priority)

### Allocation Process

For each hour and category:

1. **Get active campaigns** - Filter by time window (`start_time <= hour < end_time`)
2. **Calculate pressure** - For each active campaign
3. **Rank campaigns** - By pressure (descending), tie-break by campaign_id
4. **Apply variant filter** - Cap-2 variant enforces max 2 campaigns per user
5. **Allocate supply** - Distribute impressions to ranked campaigns
6. **Update budgets** - Track spend per campaign

### Supply Conservation

- **Supply = ALL impressions** (ppv + default), not just ppv
- **Total simulated = Total factual** per (hour, category, country)
- **Delta = 0** for all combinations (strict requirement)

## Data Preparation

### SQL Export Templates

See `SIMPLIFIED_DATA_PREP.md` for complete SQL templates.

**Key points:**
- Export impression-level data (each row = 1 impression)
- Include `campaign_id`, `country_id`, `ppv_label`
- Export campaign budgets with `end_day` (predicted end time)

## Usage

### Basic Usage

```bash
python3 run_simulation_v2.py \
  --input-dir data/inputs \
  --output-dir data/outputs
```

### Advanced Options

```bash
# Select specific countries
python3 run_simulation_v2.py \
  -i data/inputs \
  -o data/outputs \
  --countries 12 13

# Select specific variants
python3 run_simulation_v2.py \
  -i data/inputs \
  -o data/outputs \
  --variants default cap2

# Verbose logging
python3 run_simulation_v2.py \
  -i data/inputs \
  -o data/outputs \
  --verbose
```

## Validation

The simulator automatically validates:

- ✅ **Supply Conservation** - All supply allocated (delta=0)
- ✅ **Budget Constraints** - No campaign exceeds budget
- ✅ **Deterministic Results** - Same input → same output

## Testing

Run end-to-end tests:

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_e2e_campaign_v2.py -v
```

## Troubleshooting

### Common Issues

**Issue:** `FileNotFoundError: Missing required input files`
- **Solution:** Ensure `factual_paid_impressions.csv` and `campaign_budgets.csv` exist in input directory

**Issue:** `ValidationError: Invalid ppv_label values`
- **Solution:** Ensure `ppv_label` is exactly 'ppv' or 'default' (case-sensitive)

**Issue:** `SupplyConservationError: Supply not fully allocated`
- **Solution:** Check that campaigns have sufficient budget to allocate all supply

## Differences from V1 (Lite MVP)

| Feature | V1 (Lite MVP) | V2 (Campaign-Level) |
|---------|---------------|---------------------|
| Allocation Unit | `user_id` | `campaign_id` |
| Data Granularity | Aggregated | Impression-level |
| Countries | Combined | Separate (12, 13) |
| Variants | 1 (default) | 2 (default, cap-2) |
| Output Files | 4 CSVs | 20 CSVs |
| Aggregation | User only | User + Ad |
| Time Windows | Fixed (00:00) | Arbitrary start times |

## References

- **OpenSpec Proposal:** `openspec/changes/upgrade-to-campaign-level-auction/proposal.md`
- **Design Document:** `openspec/changes/upgrade-to-campaign-level-auction/design.md`
- **Previous Version:** See `README.md` for Lite MVP (V1) documentation

## License

[Your License Here]

