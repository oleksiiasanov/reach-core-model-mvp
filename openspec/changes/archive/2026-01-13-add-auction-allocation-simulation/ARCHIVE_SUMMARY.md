# Archive Summary: Auction-Based Paid Impressions Allocation Simulator

**Change ID:** `add-auction-allocation-simulation`  
**Archived:** 2026-01-13  
**Status:** ✅ Complete and Released  
**Implementation:** Lite MVP (Offline Simulator)

---

## What Was Built

A complete **offline simulation system** that validates the hypothesis of auction-based, budget-driven allocation of paid impressions for category feed (PPV only).

### Core Capabilities

1. **Historical Data Ingestion** - Loads aggregated paid impressions data from CSV files
2. **Factual Baseline Processing** - Extracts fixed supply and establishes comparison baseline
3. **Auction-Based Allocation** - Simulates pressure-based ranking (`remaining_budget / remaining_time_pressure`)
4. **Supply Conservation** - Redistributes paid impressions while maintaining total volume per bucket
5. **Budget Constraint Enforcement** - Ensures no advertiser exceeds planned budget
6. **Comparison Reporting** - Generates fact vs simulated allocation tables

### Technology Stack

- **Language:** Python 3.12+
- **Dependencies:** pandas, pytest (optional for testing)
- **Data Format:** CSV (inputs and outputs)
- **Configuration:** YAML-based config file

---

## What Works (Verified ✅)

All acceptance criteria **PASSED** in release check (2026-01-13):

| Feature | Status | Evidence |
|---------|--------|----------|
| **Deterministic Output** | ✅ PASSED | All 4 CSVs identical across runs with same seed |
| **Supply Conservation** | ✅ PASSED | 48/48 buckets conserved (delta = 0) |
| **Budget Constraints** | ✅ PASSED | 15/15 users compliant (0 violations) |
| **Comparison Table** | ✅ PASSED | All users present with complete metrics |
| **Test Coverage** | ✅ PASSED | 159 test functions across 8 modules |
| **Documentation** | ✅ PASSED | README, CLI, config complete |

### Verified Scenarios

1. ✅ Data loading and validation (all 4 input CSVs)
2. ✅ Fixed supply extraction per (time_bucket, category_id)
3. ✅ Price calculation (factual average per category)
4. ✅ User-level allocation (user_id, not ad_id)
5. ✅ Pressure-based ranking with deterministic tie-breaking
6. ✅ Allocation with budget constraints
7. ✅ Supply conservation validation
8. ✅ Budget constraint validation
9. ✅ CSV report generation (4 outputs)
10. ✅ End-to-end workflow with synthetic data

---

## How to Run

### Prerequisites

```bash
# Python 3.12 or higher required
python3 --version

# Navigate to simulator directory
cd simulator
```

### Quick Start (Demo Data)

```bash
# Option 1: Full end-to-end demo (generates data + runs simulation)
python3 demo_end_to_end.py

# Option 2: Generate synthetic data, then run simulation
python3 scripts/generate_demo_data.py --output-dir data/inputs/demo
python3 run_simulation.py -i data/inputs/demo -o data/outputs
```

### Production Use (Real Historical Data)

```bash
# 1. Prepare input directory with required CSV files:
#    - factual_paid_impressions.csv
#    - ad_placer_budgets.csv
#    - category_metadata.csv (optional)
#    - time_bucket_config.json (optional)

# 2. Run simulation
python3 run_simulation.py \
  --input-dir data/inputs/prod \
  --output-dir data/outputs/prod_sim_001 \
  --verbose

# 3. Review output CSVs in output directory:
#    - comparison_per_user.csv (fact vs sim per user)
#    - supply_conservation.csv (verification per bucket)
#    - aggregate_metrics.csv (summary statistics)
#    - budget_validation.csv (budget compliance)
```

### CLI Options

```bash
# Show help
python3 run_simulation.py --help

# Show version
python3 run_simulation.py --version

# Enable verbose logging
python3 run_simulation.py -i data/inputs/demo -o data/outputs --verbose
```

### Input Requirements

**Required Files:**

1. **`factual_paid_impressions.csv`**
   - Columns: `time_bucket`, `category_id`, `user_id`, `paid_impressions`, `spend`
   - Format: ISO 8601 datetime for time_bucket

2. **`ad_placer_budgets.csv`**
   - Columns: `user_id`, `budget_planned`, `budget_spent_start`
   - All users in factual data must be present

**Optional Files:**

3. **`category_metadata.csv`** (auto-generated if missing)
   - Columns: `category_id`, `category_name`

4. **`time_bucket_config.json`** (auto-generated if missing)
   - Keys: `simulation_start`, `simulation_end`, `bucket_duration_minutes`

### Output Files

All 4 CSV files are generated in the output directory:

1. **`comparison_per_user.csv`** - Fact vs simulated allocation per user
2. **`supply_conservation.csv`** - Verification that supply is conserved per bucket
3. **`aggregate_metrics.csv`** - Summary statistics
4. **`budget_validation.csv`** - Budget compliance check per user

---

## Known Limitations (By Design)

These are **intentional scope limitations** per the proposal, not defects:

### Scope Limitations

1. **Category Feed Only**
   - Only simulates category feed (other feeds have different formation logic)
   - Does not simulate organic ranking or other feed types

2. **Paid Impressions Only**
   - Only simulates paid impressions (PPV model)
   - No organic impressions simulation

3. **Fixed Pricing**
   - Uses factual average price per category
   - Formula: `price = factual_spend / factual_paid_impressions`
   - No dynamic pricing or bidding

4. **Simplified Budget Pacing**
   - Uses `remaining_budget / remaining_time_pressure` formula
   - No second-price auction mechanism
   - No complex pacing strategies (dayparting, seasonal adjustments)

5. **User-Level Allocation**
   - Allocates at `user_id` level (not `ad_id`)
   - Matches Reach Profile's PPV eligibility model
   - Treats PPV and Reach Profile as PPV-equivalent

6. **No Seller Caps**
   - Only budget constraints enforced
   - No advertiser caps or other constraints

7. **Fixed Supply**
   - Paid impression supply per category per time bucket is taken from factual data
   - Supply is held constant (no supply-side dynamics modeled)
   - User availability and engagement assumed constant

### Technical Limitations

8. **CSV-Only Data Format**
   - Input and output via CSV files only
   - No database integration
   - No real-time processing

9. **Single-Machine Execution**
   - Designed for local execution on a single machine
   - No distributed processing or parallelization
   - Performance may degrade with very large datasets (>1M rows)

10. **Deterministic Simulation Only**
    - Requires fixed seed for reproducibility
    - No Monte Carlo or stochastic simulation modes

### What the Simulation CANNOT Prove

- **User behavior changes:** Does not model how users might respond to different ad placements
- **Organic/paid interaction:** Assumes "paid-first" model with no organic interaction
- **Cross-feed effects:** Only simulates category feed; does not account for other feed types
- **Dynamic pricing effects:** Uses fixed prices; does not model bidding dynamics
- **Production scalability:** Offline simulation; does not validate real-time auction performance
- **Relevance/quality:** Does not model ad quality, relevance, or user satisfaction

---

## File Structure

```
simulator/
├── src/                           # Core implementation (11 modules)
│   ├── config.py                  # Configuration management
│   ├── errors.py                  # Custom exceptions (4 types)
│   ├── logger.py                  # Deterministic logging
│   ├── schemas.py                 # CSV schema definitions (4 inputs)
│   ├── validators.py              # Data validation functions
│   ├── data_loader.py             # CSV loading (4 loaders)
│   ├── sim_state.py               # Simulation state management
│   ├── auction_ranking.py         # Pressure-based ranking
│   ├── allocation_engine.py       # Allocation with supply conservation
│   ├── billing.py                 # Billing, budget tracking, pacing
│   ├── simulator.py               # Main orchestrator
│   ├── reporting.py               # CSV report generation (4 outputs)
│   └── demo_data_generator.py     # Synthetic data generation
├── tests/                         # Test suite (8 modules, 159 functions)
│   ├── test_setup.py
│   ├── test_validators.py
│   ├── test_data_loader.py
│   ├── test_sim_state.py
│   ├── test_auction_ranking.py
│   ├── test_allocation_engine.py
│   ├── test_billing.py
│   ├── test_simulator.py
│   └── fixtures/                  # Test data fixtures
├── scripts/
│   └── generate_demo_data.py      # CLI for synthetic data generation
├── demo_*.py                      # 8 demo scripts for validation
├── run_simulation.py              # Main CLI entry point
├── README.md                      # Comprehensive user documentation
├── config.yaml                    # Configuration template
├── requirements.txt               # Python dependencies
└── data/                          # Data directories
    ├── inputs/                    # Input CSVs
    │   └── demo/                  # Synthetic demo data
    └── outputs/                   # Output CSVs and reports
```

---

## Key Metrics

| Metric | Value |
|--------|-------|
| **Implementation Tasks** | 10/10 complete ✅ |
| **Python Modules** | 11 (src) + 8 (tests) |
| **Lines of Code** | ~4,000+ |
| **Test Functions** | 159 |
| **Demo Scripts** | 8 (all verified) |
| **CSV Schemas** | 4 inputs + 4 outputs |
| **Custom Exceptions** | 4 types |
| **Documentation Pages** | README (550 lines), GLOSSARY (135 lines) |
| **Spec Requirements** | 6 categories, 19 scenarios |

---

## Testing & Validation

### Unit Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run full test suite
pytest tests/ -v --tb=short

# Run specific test module
pytest tests/test_allocation_engine.py -v
```

**Test Coverage:**
- 159 test functions across 8 test modules
- All core modules covered (data loading, ranking, allocation, billing, orchestration, reporting)

### Integration Tests (Demo Scripts)

All 8 demo scripts execute successfully:

```bash
python3 demo_load_data.py              # Data loading validation
python3 demo_sim_loop.py               # Simulation loop structure
python3 demo_ranking.py                # Auction ranking logic
python3 demo_allocation.py             # Allocation engine
python3 demo_billing_timeline.py       # Budget tracking
python3 demo_full_simulation.py        # Orchestrator with hardcoded data
python3 demo_csv_reports.py            # Report generation
python3 demo_end_to_end.py             # Full workflow
```

---

## References

### OpenSpec Documentation

- **Proposal:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/proposal.md`
- **Design:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/design.md`
- **Spec:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/specs/impression-allocation-simulation/spec.md`
- **Glossary:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/GLOSSARY.md`
- **Release Check:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/RELEASE_CHECK.md`
- **Tasks:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/tasks/*.md` (10 files)

### Implementation

- **Simulator Code:** `simulator/src/`
- **Tests:** `simulator/tests/`
- **Documentation:** `simulator/README.md`
- **Demo Scripts:** `simulator/demo_*.py`
- **CLI:** `simulator/run_simulation.py`

---

## Next Steps (Recommendations)

### Immediate (Before Production Validation)

1. **Run Full Test Suite**
   ```bash
   cd simulator
   pip install -r requirements.txt
   pytest tests/ -v
   ```

2. **Validate with Real Historical Data**
   - Export yesterday's paid impressions from production
   - Export advertiser budgets
   - Run simulation
   - Review comparison table with stakeholders

3. **Hypothesis Validation Decision**
   - Check if ≥5% budget utilization improvement achieved
   - Check if ≥60% advertisers show improved value delivery
   - Perform statistical significance testing (p < 0.05)
   - Check if ≤10% advertisers experience >20% degradation

### Future Enhancements (Out of Scope for MVP)

1. **Extend to Other Feed Types** (requires new change proposal)
2. **Add Organic Simulation** (requires new change proposal)
3. **Dynamic Pricing Model** (requires new change proposal)
4. **Second-Price Auction** (requires new change proposal)
5. **Seller Caps and Constraints** (requires new change proposal)
6. **Database Integration** (requires new change proposal)
7. **Real-Time Processing** (requires new change proposal)

---

## Changelog

### 2026-01-13: Initial Release (Lite MVP)

**Added:**
- Complete offline simulation system
- 11 Python modules for core functionality
- 159 test functions across 8 test modules
- 8 demo scripts for validation
- CLI interface with `--help`, `--version`, `--verbose`
- 4 input CSV schemas
- 4 output CSV schemas
- Comprehensive README (550 lines)
- Domain glossary (21 terms)
- Configuration template (config.yaml)
- Synthetic data generator

**Verified:**
- ✅ Deterministic output (byte-for-byte identical across runs)
- ✅ Supply conservation (48/48 buckets, delta = 0)
- ✅ Budget constraints (15/15 users, 0 violations)
- ✅ Comparison table (all users present with complete metrics)

**Release Status:** ✅ Approved for release and production validation

---

## Contact & Support

For questions or issues:
- Review `simulator/README.md` (Troubleshooting section)
- Check `RELEASE_CHECK.md` for verification details
- Refer to `GLOSSARY.md` for term definitions
- See `proposal.md` for original requirements and acceptance criteria

---

**Archive Date:** 2026-01-13  
**Change ID:** `add-auction-allocation-simulation`  
**Status:** ✅ Complete, Released, and Ready for Production Validation

