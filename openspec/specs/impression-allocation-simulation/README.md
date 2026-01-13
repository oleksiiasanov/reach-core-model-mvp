# Impression Allocation Simulation

**Capability:** Offline simulation of auction-based paid impressions allocation  
**Status:** ✅ Implemented (2026-01-13)  
**Implementation:** `simulator/` directory

---

## Overview

This capability provides an offline simulation system to validate hypotheses about alternative paid impressions allocation algorithms without affecting production.

**Current Implementation:** Lite MVP - Auction-based allocation with pressure-based ranking for category feed (PPV only).

---

## Purpose

Validate whether auction-based, budget-driven allocation improves value delivery and budget utilization compared to the current allocation algorithm.

**Scope:**
- Category feed only (other feeds have different logic)
- Paid impressions only (PPV model)
- User-level allocation (user_id, not ad_id)
- Fixed supply from historical data
- Simplified budget pacing: `remaining_budget / remaining_time_pressure`

---

## Key Features

1. **Historical Data Ingestion** - Loads factual paid impressions from CSV
2. **Factual Baseline** - Extracts fixed supply and establishes comparison baseline
3. **Auction Simulation** - Pressure-based ranking with deterministic tie-breaking
4. **Supply Conservation** - Guarantees total volume unchanged per bucket
5. **Budget Constraints** - Ensures no advertiser exceeds planned budget
6. **Comparison Reporting** - Generates fact vs simulated metrics per user

---

## Implementation

**Location:** `/simulator/`

**Entry Point:** `simulator/run_simulation.py`

**Key Modules:**
- `src/data_loader.py` - CSV ingestion and validation
- `src/sim_state.py` - Simulation state management
- `src/auction_ranking.py` - Pressure-based ranking
- `src/allocation_engine.py` - Allocation with supply conservation
- `src/billing.py` - Budget tracking and pacing
- `src/simulator.py` - Main orchestrator
- `src/reporting.py` - CSV report generation

**Documentation:** `simulator/README.md`

---

## Usage

```bash
cd simulator

# Generate demo data and run simulation
python3 demo_end_to_end.py

# Run with custom data
python3 run_simulation.py \
  --input-dir data/inputs/prod \
  --output-dir data/outputs/prod_sim_001
```

See `simulator/README.md` for detailed usage instructions.

---

## Validation Status

**Release Check:** 2026-01-13 ✅ PASSED

- ✅ Deterministic output (all CSVs identical across runs)
- ✅ Supply conservation (48/48 buckets, delta = 0)
- ✅ Budget constraints (15/15 users, 0 violations)
- ✅ Comparison table (all users present)
- ✅ Test coverage (159 test functions)

See `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/RELEASE_CHECK.md` for full details.

---

## References

- **Spec:** `openspec/specs/impression-allocation-simulation/spec.md`
- **Archived Change:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/`
- **Implementation:** `simulator/`
- **Glossary:** `openspec/changes/archive/2026-01-13-add-auction-allocation-simulation/GLOSSARY.md`

---

**Created:** 2026-01-13  
**Status:** ✅ Active (Lite MVP)

