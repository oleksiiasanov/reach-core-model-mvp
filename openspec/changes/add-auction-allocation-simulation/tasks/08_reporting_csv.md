# Task 08: Reporting and CSV Output Generation

**Status**: ✅ Complete  
**Depends on**: Task 07 (Simulation Orchestrator)  
**Traceable to**: `requirements.md` - Output Schemas, Step 5 (Comparison Generation), Step 6 (Validation Checks)

---

## Goal

Implement CSV output generation for all 4 required output files with exact schemas from frozen spec.

---

## Inputs

From Task 07:
- `SimulationResults` object
- `factual_baseline` dict
- `budget_snapshots` list
- Original factual data for comparison

---

## Outputs

### Module: `src/reporting.py`

**Functions**:
```python
def generate_comparison_per_user(
    simulation_results: SimulationResults,
    factual_baseline: dict,
    output_path: str
) -> None:
    """Generate comparison_per_user.csv"""
    
def generate_supply_conservation(
    simulation_results: SimulationResults,
    fixed_supply: dict,
    output_path: str
) -> None:
    """Generate supply_conservation.csv"""
    
def generate_aggregate_metrics(
    simulation_results: SimulationResults,
    factual_baseline: dict,
    output_path: str
) -> None:
    """Generate aggregate_metrics.csv"""
    
def generate_budget_validation(
    budget_snapshots: list[BudgetSnapshot],
    budgets_df: pd.DataFrame,
    output_path: str
) -> None:
    """Generate budget_validation.csv"""
    
def generate_all_reports(
    simulation_results: SimulationResults,
    output_dir: str
) -> dict[str, str]:
    """Generate all 4 CSV reports. Returns {report_name: file_path}"""
```

---

## Acceptance Checks

### Output 1: comparison_per_user.csv
- [ ] All columns present and correctly named (per spec)
- [ ] Every user from factual data appears
- [ ] Delta calculations correct: `simulated - factual`
- [ ] Budget utilization calculated for both fact and sim
- [ ] UTF-8 encoding
- [ ] CSV header row included

### Output 2: supply_conservation.csv
- [ ] All columns present and correctly named (per spec)
- [ ] One row per `(time_bucket, category_id)` combination
- [ ] `delta = simulated - factual` calculated correctly
- [ ] `supply_conserved = (delta == 0)` boolean
- [ ] **ALL rows must have delta = 0** (critical requirement)

### Output 3: aggregate_metrics.csv
- [ ] All required metrics present (8 metrics from spec)
- [ ] `total_impressions_factual` and `total_impressions_simulated`
- [ ] `total_spend_factual` and `total_spend_simulated`
- [ ] `avg_budget_utilization_factual` and `avg_budget_utilization_simulated`
- [ ] `pct_advertisers_improved` (% with better value delivery)
- [ ] `pct_advertisers_degraded_20pct` (% losing >20% impressions)
- [ ] Metric values calculated correctly
- [ ] Metric units specified

### Output 4: budget_validation.csv
- [ ] All columns present and correctly named (per spec)
- [ ] One row per user (ad placer)
- [ ] `budget_violated = (simulated_spend > budget_planned)`
- [ ] `remaining_budget = budget_planned - simulated_spend`
- [ ] **ALL rows must have budget_violated = false** (critical requirement)

### General CSV Requirements
- [ ] UTF-8 encoding for all files
- [ ] Header row in all files
- [ ] No extra whitespace in cells
- [ ] Decimal precision consistent (2 places for currency)
- [ ] ISO 8601 format for datetimes
- [ ] Boolean values as `true`/`false` (lowercase)

### Validation (Step 6)
- [ ] Supply conservation validated (all deltas = 0)
- [ ] Budget constraints validated (no violations)
- [ ] Validation errors raised if requirements not met
- [ ] Validation summary logged (INFO level)

### Testing
- [ ] Unit test: generate each report with simple data
- [ ] Unit test: verify column names match spec exactly
- [ ] Unit test: verify data types match spec
- [ ] Integration test: generate all reports from simulation results
- [ ] Integration test: validate supply conservation output
- [ ] Integration test: validate budget validation output

**Maps to**:
- AC-009: Generate all required output CSV files
- AC-010: Output comparison table with all specified columns
- AC-SUPPLY-004: supply_conservation.csv shows delta = 0 for all rows
- AC-BUDGET-002: budget_validation.csv shows budget_violated = false for all rows
- AC-COMP-001 through AC-COMP-004: Comparison requirements

---

## Changed Files Expectation

**New files**:
- `simulator/src/reporting.py` (~300 lines)
- `simulator/tests/test_reporting.py` (~350 lines)

**Modified files**: None

---

## Notes

- **Exact schema match required**: Column names, types, order per spec
- Supply conservation and budget validation outputs are **critical** - simulation fails if requirements not met
- Aggregate metrics enable hypothesis validation
- All CSV files use UTF-8 encoding (consistent with inputs)

