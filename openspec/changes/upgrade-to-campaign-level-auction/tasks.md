# Implementation Tasks: Campaign-Level Auction

## Overview

High-level task breakdown for implementing campaign-level auction with multi-country multi-variant simulation.

---

## Phase 1: Data Model & Infrastructure

### Task 01: Update Schemas for Impression-Level Data
- [ ] Create schemas_v2.py with new CSV formats
- [ ] Add campaign_id, country_id, feed_id, ppv_label columns
- [ ] Update validators for impression-level data
- [ ] Add schema tests

**Files:** `src/schemas_v2.py`, `src/validators.py`, `tests/test_schemas_v2.py`

### Task 02: Implement Campaign Tracker
- [ ] Create Campaign dataclass with time window
- [ ] Implement start_time calculation (end_day - 24h)
- [ ] Add is_active() method
- [ ] Add calculate_pressure() method
- [ ] Add campaign loading from budgets

**Files:** `src/campaign_tracker.py`, `tests/test_campaign_tracker.py`

### Task 03: Create Impression-Level Data Loader
- [ ] Implement efficient CSV loading (chunked if needed)
- [ ] Add dtype optimizations (category, int8/16)
- [ ] Validate campaign_id, country_id presence
- [ ] Add data loader tests

**Files:** `src/impression_loader.py`, `tests/test_impression_loader.py`

---

## Phase 2: Country & Variant Infrastructure

### Task 04: Implement Country Splitter
- [ ] Create country_splitter module
- [ ] Split impressions by country_id
- [ ] Split campaigns by country_id
- [ ] Return dict {country_id: (impressions, campaigns)}

**Files:** `src/country_splitter.py`, `tests/test_country_splitter.py`

### Task 05: Create Variant Executor
- [ ] Implement VariantExecutor class
- [ ] Support 'default' and 'cap2' variants
- [ ] Orchestrate simulation per variant
- [ ] Return variant-specific results

**Files:** `src/variant_executor.py`, `tests/test_variant_executor.py`

### Task 06: Implement Cap Enforcer
- [ ] Create CapEnforcer class (max N per user)
- [ ] Implement allocate_with_cap() method
- [ ] Track user_active_count per hour
- [ ] Add cap enforcement tests

**Files:** `src/cap_enforcer.py`, `tests/test_cap_enforcer.py`

---

## Phase 3: Core Algorithm Updates

### Task 07: Update Simulation State for Campaigns
- [ ] Modify SimulationState to track campaigns (not users)
- [ ] Update supply extraction (all impressions: ppv + default)
- [ ] Update price calculation (ppv impressions only)
- [ ] Add campaign filtering by time window

**Files:** `src/sim_state.py`, `tests/test_sim_state.py`

### Task 08: Update Auction Ranking for Campaigns
- [ ] Modify rank_eligible_users → rank_eligible_campaigns
- [ ] Update pressure calculation per campaign
- [ ] Add default campaign handling (pressure=0)
- [ ] Deterministic tie-breaking by campaign_id

**Files:** `src/auction_ranking.py`, `tests/test_auction_ranking.py`

### Task 09: Update Allocation Engine
- [ ] Modify allocation for campaign_id
- [ ] Update budget tracking per campaign
- [ ] Integrate cap enforcer for cap-2 variant
- [ ] Update allocation tests

**Files:** `src/allocation_engine.py`, `tests/test_allocation_engine.py`

---

## Phase 4: Reporting & Aggregation

### Task 10: Implement Dual Aggregation
- [ ] Create aggregate_by_user() function
- [ ] Create aggregate_by_ad() function
- [ ] Add variant and country dimensions
- [ ] Add aggregation tests

**Files:** `src/aggregation.py`, `tests/test_aggregation.py`

### Task 11: Update Reporting Module
- [ ] Generate comparison_per_user.csv
- [ ] Generate comparison_per_ad.csv (NEW)
- [ ] Update supply_conservation with country dimension
- [ ] Update aggregate_metrics with variants
- [ ] Create 20 CSV outputs (4 combinations × 5 files)

**Files:** `src/reporting.py`, `tests/test_reporting.py`

---

## Phase 5: Orchestration & CLI

### Task 12: Update Main Simulator Orchestrator
- [ ] Integrate country splitting
- [ ] Loop through countries
- [ ] Execute both variants per country
- [ ] Collect results from all combinations

**Files:** `src/simulator.py`, `tests/test_simulator.py`

### Task 13: Update CLI & Configuration
- [ ] Update run_simulation.py for new format
- [ ] Add country selection options
- [ ] Add variant selection options
- [ ] Update progress logging

**Files:** `run_simulation.py`, `config.yaml`

---

## Phase 6: Testing & Documentation

### Task 14: Create End-to-End Tests
- [ ] Generate test impression-level data
- [ ] Run full simulation (2 countries, 2 variants)
- [ ] Validate 20 output files
- [ ] Verify supply conservation & budget constraints

**Files:** `tests/test_e2e_campaign.py`, `demo_campaign_simulation.py`

### Task 15: Update Documentation
- [ ] Update README.md with new data format
- [ ] Add campaign-level workflow guide
- [ ] Update SQL export examples
- [ ] Create migration guide from Lite MVP

**Files:** `README.md`, `MIGRATION_GUIDE.md`

---

## Estimated Effort

| Phase | Tasks | Estimated Days |
|-------|-------|----------------|
| Phase 1 | 3 tasks | 3-4 days |
| Phase 2 | 3 tasks | 3-4 days |
| Phase 3 | 3 tasks | 4-5 days |
| Phase 4 | 2 tasks | 2-3 days |
| Phase 5 | 2 tasks | 2-3 days |
| Phase 6 | 2 tasks | 2-3 days |
| **Total** | **15 tasks** | **16-22 days** |

---

## Dependencies

```
01 → 02 → 03
04 → 05 → 06
07 → 08 → 09
10 → 11
12 → 13
14 → 15

Critical Path: 01 → 02 → 07 → 08 → 09 → 12 → 14
```

---

## Success Criteria

- ✅ All 15 tasks completed
- ✅ All tests passing
- ✅ 20 CSV outputs generated correctly
- ✅ Supply conservation: 100% (delta=0)
- ✅ Budget violations: 0
- ✅ Documentation complete
