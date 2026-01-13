# Auction-Based Paid Impressions Allocation Simulator

**Version 1.0.0**

An offline simulation tool that validates the hypothesis of using auction-based, budget-driven allocation for paid impressions in a classifieds marketplace category feed.

## Overview

This simulator implements a **Lite MVP** to test whether replacing the current paid impressions allocation algorithm with an auction-based, budget-pacing model improves value delivery for advertisers.

### What It Does

- **Loads** historical paid impressions data (factual baseline)
- **Simulates** auction-based reallocation using pressure-based ranking
- **Redistributes** the same fixed supply of impressions among advertisers
- **Validates** supply conservation and budget constraints
- **Generates** comparison reports (factual vs simulated)

### What It Doesn't Do

- ❌ Does NOT simulate organic ranking
- ❌ Does NOT simulate feed ranking or UI behavior  
- ❌ Does NOT change total impression volume (supply is conserved)
- ❌ Does NOT apply seller caps or other constraints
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

### Verify Installation

```bash
python3 run_simulation.py --version
# Output: run_simulation.py 1.0.0

python3 -c "import pandas; print(f'pandas {pandas.__version__}')"
# Output: pandas 2.x.x
```

## Quick Start

### Generate Demo Data and Run Simulation

```bash
# Step 1: Generate synthetic demo data
python3 scripts/generate_demo_data.py \
  --output-dir data/inputs/demo \
  --num-users 20 \
  --num-categories 5 \
  --num-buckets 24

# Step 2: Run simulation with demo data
python3 run_simulation.py \
  --input-dir data/inputs/demo \
  --output-dir data/outputs

# Step 3: View results
cat data/outputs/comparison_per_user.csv | head
cat data/outputs/supply_conservation.csv | head
```

**Expected output**: Simulation completes successfully with 4 CSV reports generated.

### Run Complete End-to-End Demo

```bash
python3 demo_end_to_end.py
```

This demonstrates the complete workflow: data generation → simulation → reporting.

## Input Requirements

The simulator requires 2 CSV files in the input directory.

**🎉 New Feature:** The `spend` column is now **optional** - the simulator can auto-calculate it from your budgets! See `SIMPLIFIED_DATA_PREP.md` for details.

### 1. factual_paid_impressions.csv

Historical paid impressions data (aggregated per time bucket, category, and user).

**Required columns:**
- `time_bucket` (datetime, ISO 8601): Time bucket timestamp
- `category_id` (string): Category identifier
- `user_id` (string): Ad placer user ID
- `paid_impressions` (integer): Number of paid impressions delivered

**Optional columns:**
- `spend` (float): Amount spent (dollars) - **auto-calculated if missing**

**Example (with spend):**
```csv
time_bucket,category_id,user_id,paid_impressions,spend
2025-01-06T10:00:00Z,cat_transport,user_001,300,150.00
2025-01-06T10:00:00Z,cat_transport,user_002,200,100.00
2025-01-06T10:00:00Z,cat_jobs,user_001,150,112.50
```

**Example (without spend - auto-calculated):**
```csv
time_bucket,category_id,user_id,paid_impressions
2025-01-06T10:00:00Z,cat_transport,user_001,300
2025-01-06T10:00:00Z,cat_transport,user_002,200
2025-01-06T10:00:00Z,cat_jobs,user_001,150
```

### 2. ad_placer_budgets.csv

Advertiser budgets for the simulation period.

**Required columns:**
- `user_id` (string): Ad placer user ID
- `budget_planned` (float): Total planned budget (dollars)

**Optional columns:**
- `budget_spent_start` (float): Budget already spent at simulation start - **defaults to 0**
- `plan_reached` (boolean): Whether user reached their impression plan - **defaults to true**
  - `true` = spent 100% of budget (reached plan)
  - `false` = spent ~80% of budget (didn't reach plan)
  - Used for auto-calculating spend when not provided

**Example (full):**
```csv
user_id,budget_planned,budget_spent_start,plan_reached
user_001,500.00,0.00,true
user_002,300.00,0.00,false
user_003,150.00,0.00,true
```

**Example (minimal - recommended):**
```csv
user_id,budget_planned,plan_reached
user_001,500.00,true
user_002,300.00,false
user_003,150.00,true
```

**Example (simplest):**
```csv
user_id,budget_planned
user_001,500.00
user_002,300.00
user_003,150.00
```

## Output Files

The simulator generates 4 CSV reports in the output directory:

### 1. comparison_per_user.csv

Factual vs simulated comparison per user.

**Columns:**
- `user_id`: Ad placer user ID
- `factual_impressions`: Impressions in factual data
- `simulated_impressions`: Impressions in simulation
- `delta_impressions`: Difference (simulated - factual)
- `factual_spend`: Spend in factual data
- `simulated_spend`: Spend in simulation
- `delta_spend`: Difference (simulated - factual)
- `budget_planned`: Planned budget
- `factual_budget_utilization`: Utilization in factual data (ratio)
- `simulated_budget_utilization`: Utilization in simulation (ratio)

### 2. supply_conservation.csv

Supply conservation validation per (time_bucket, category_id).

**Columns:**
- `time_bucket`: Time bucket timestamp
- `category_id`: Category identifier
- `factual_supply`: Impressions in factual data
- `simulated_supply`: Impressions in simulation
- `delta`: Difference (simulated - factual)
- `supply_conserved`: Boolean (true/false)

**Critical**: ALL rows must have `delta = 0` and `supply_conserved = true`.

### 3. aggregate_metrics.csv

Summary statistics comparing factual vs simulated.

**Metrics included:**
- `total_impressions_factual`: Total impressions (factual)
- `total_impressions_simulated`: Total impressions (simulated)
- `total_spend_factual`: Total spend (factual)
- `total_spend_simulated`: Total spend (simulated)
- `avg_budget_utilization_factual`: Average budget utilization (factual)
- `avg_budget_utilization_simulated`: Average budget utilization (simulated)
- `pct_advertisers_improved`: % of advertisers with more impressions
- `pct_advertisers_degraded_20pct`: % of advertisers losing >20% impressions

### 4. budget_validation.csv

Budget constraint validation per user.

**Columns:**
- `user_id`: Ad placer user ID
- `budget_planned`: Planned budget
- `budget_spent`: Actual spend in simulation
- `remaining_budget`: Remaining budget
- `budget_violated`: Boolean (true/false)

**Critical**: ALL rows must have `budget_violated = false`.

## Usage

### Basic Usage

```bash
python3 run_simulation.py --input-dir <input_dir> --output-dir <output_dir>
```

### Options

- `-i, --input-dir`: Input directory containing CSV files (required)
- `-o, --output-dir`: Output directory for CSV reports (required)
- `-v, --verbose`: Enable verbose (DEBUG) logging
- `--help`: Show help message
- `--version`: Show version

### Examples

**Run with demo data:**
```bash
python3 run_simulation.py -i data/inputs/demo -o data/outputs
```

**Run with custom data and verbose logging:**
```bash
python3 run_simulation.py \
  --input-dir data/inputs/prod_2025_01_06 \
  --output-dir data/outputs/sim_001 \
  --verbose
```

**Generate demo data first:**
```bash
# Generate demo data
python3 scripts/generate_demo_data.py --output-dir data/inputs/demo

# Run simulation
python3 run_simulation.py -i data/inputs/demo -o data/outputs
```

## Algorithm

The simulator implements the following auction-based allocation algorithm:

### High-Level Steps

1. **Initialize State**
   - Extract fixed supply per (time_bucket, category_id)
   - Calculate price per impression per category (from factual data)
   - Initialize budgets for all ad placers

2. **For Each Time Bucket** (in chronological order):
   
   a. **For Each Category** (in alphabetical order):
      
      - **Identify Eligible Users**: Users with remaining_budget > 0
      
      - **Calculate Pressure Scores**: `pressure = remaining_budget / remaining_time_pressure`
      
      - **Rank Users**: Sort by pressure (descending), tie-break by user_id (ascending)
      
      - **Allocate Impressions**: 
        - Iterate through ranked users
        - For each user: `allocate = min(floor(budget / price), supply_remaining)`
        - Update remaining_budget and supply_remaining
      
      - **Validate Supply Conservation**: Total allocated must equal factual supply

3. **Generate Comparison Reports**
   - Compare factual vs simulated allocation per user
   - Validate supply conservation per bucket-category
   - Calculate aggregate metrics
   - Validate budget constraints

### Key Formulas

**Pressure Score:**
```
pressure = remaining_budget / max(remaining_time_pressure, 1)
```

**Remaining Time Pressure:**
```
time_pressure = (simulation_end - current_time) / bucket_duration
```

**Max Affordable Impressions:**
```
max_affordable = floor(remaining_budget / price_per_impression)
```

**Allocation:**
```
allocated = min(max_affordable, supply_remaining)
```

## Validation

### Supply Conservation

**Requirement**: The total number of simulated impressions must exactly equal the factual total.

- **Per bucket-category**: `sum(simulated) == sum(factual)`
- **Globally**: `sum(all simulated) == sum(all factual)`
- **Validation**: `supply_conservation.csv` must show `delta = 0` for ALL rows

### Budget Constraints

**Requirement**: No ad placer can spend more than their planned budget.

- **Per user**: `budget_spent <= budget_planned`
- **Validation**: `budget_validation.csv` must show `budget_violated = false` for ALL rows

### Determinism

**Requirement**: Running the simulation twice with the same inputs produces identical outputs.

- All operations use deterministic sorting (time buckets, categories, user_ids)
- Tie-breaking uses lexicographic ordering
- No hash-based ordering or randomness

## Testing

### Run All Tests

```bash
# Run all unit and integration tests
python3 -m pytest tests/ -v

# Run with coverage
python3 -m pytest tests/ --cov=src --cov-report=html
```

### Run Specific Test Modules

```bash
# Test data loading
python3 -m pytest tests/test_data_loader.py -v

# Test allocation engine
python3 -m pytest tests/test_allocation_engine.py -v

# Test simulator orchestrator
python3 -m pytest tests/test_simulator.py -v
```

### Run Demos

```bash
# Demo: Ranking algorithm
python3 demo_ranking.py

# Demo: Allocation with supply conservation
python3 demo_allocation.py

# Demo: Billing and budget pacing
python3 demo_billing_timeline.py

# Demo: Full simulation
python3 demo_full_simulation.py

# Demo: CSV report generation
python3 demo_csv_reports.py

# Demo: End-to-end workflow
python3 demo_end_to_end.py
```

## Troubleshooting

### Common Errors

#### Error: "Missing required input files"

**Cause**: Required CSV files not found in input directory.

**Solution**: Ensure `factual_paid_impressions.csv` and `ad_placer_budgets.csv` exist in the input directory.

```bash
ls -lh data/inputs/demo/
# Should show both required files
```

#### Error: "Supply not fully allocated"

**Cause**: Insufficient budget across all eligible users to allocate all factual impressions.

**Solution**: Increase advertiser budgets in `ad_placer_budgets.csv`. Total budget capacity should be at least 150% of total factual spend.

```bash
# Check total factual spend
python3 -c "import pandas as pd; df = pd.read_csv('data/inputs/demo/factual_paid_impressions.csv'); print(f'Total spend: ${df[\"spend\"].sum():.2f}')"

# Ensure total budget > total spend
```

#### Error: "Budget constraint violated"

**Cause**: A user spent more than their planned budget (should not happen if allocation logic is correct).

**Solution**: This indicates a bug in the allocation engine. Check allocation_engine.py logic.

#### Error: "Column not found: paid_impressions"

**Cause**: CSV column name mismatch.

**Solution**: Ensure your CSV files use the exact column names specified in the schemas (see Input Requirements section).

### Enable Verbose Logging

For detailed debugging information:

```bash
python3 run_simulation.py -i data/inputs/demo -o data/outputs --verbose
```

This shows DEBUG-level logs including:
- Data loading details
- Supply extraction per bucket-category
- Ranking decisions
- Allocation details
- Budget updates

## Architecture

### Module Structure

```
simulator/
├── src/
│   ├── config.py              # Configuration and Python version check
│   ├── errors.py              # Custom exception classes
│   ├── logger.py              # Logging setup
│   ├── schemas.py             # Input CSV schemas
│   ├── validators.py          # Data validation functions
│   ├── data_loader.py         # CSV loading functions
│   ├── sim_state.py           # Simulation state management
│   ├── auction_ranking.py     # Pressure-based ranking algorithm
│   ├── allocation_engine.py   # Impression allocation with supply conservation
│   ├── billing.py             # Billing calculations and budget tracking
│   ├── simulator.py           # Main simulation orchestrator
│   ├── reporting.py           # CSV report generation
│   └── demo_data_generator.py # Synthetic data generator
├── tests/                     # Unit and integration tests
├── scripts/
│   └── generate_demo_data.py  # CLI for demo data generation
├── data/
│   ├── inputs/                # Input CSV files
│   └── outputs/               # Output CSV files
├── run_simulation.py          # Main CLI
├── demo_*.py                  # Demonstration scripts
└── README.md                  # This file
```

### Data Flow

```
Input CSVs
    ↓
Data Loader (validation)
    ↓
Simulation State (initialize)
    ↓
For each time bucket:
    For each category:
        Identify eligible users
        ↓
        Rank by pressure score
        ↓
        Allocate impressions
        ↓
        Update budgets
    ↓
Validate constraints
    ↓
Generate CSV reports
    ↓
Output CSVs
```

## References

### OpenSpec Documentation

- **Proposal**: `openspec/changes/add-auction-allocation-simulation/proposal.md`
- **Design**: `openspec/changes/add-auction-allocation-simulation/design.md`
- **Specs**: `openspec/changes/add-auction-allocation-simulation/specs/`
- **Glossary**: `openspec/changes/add-auction-allocation-simulation/GLOSSARY.md`
- **Tasks**: `openspec/changes/add-auction-allocation-simulation/tasks/`

### Key Concepts

- **Category Feed**: The specific feed type being simulated (marketplace classifieds)
- **Paid Impressions Supply**: Fixed number of impressions per (time_bucket, category_id)
- **PPV**: Pay Per View (billing per impression)
- **Reach Profile**: Treated as PPV-equivalent at user level
- **Pressure-Based Ranking**: Algorithm that prioritizes users with high remaining_budget and low remaining_time
- **Supply Conservation**: Critical requirement that total simulated equals total factual

## License

Internal use only. Not for public distribution.

## Support

For questions or issues:
1. Check this README
2. Review OpenSpec documentation
3. Check `GLOSSARY.md` for term definitions
4. Run demos to understand components
5. Contact the development team

---

**Version**: 1.0.0  
**Last Updated**: 2026-01-13  
**Status**: Complete and Ready for Validation
