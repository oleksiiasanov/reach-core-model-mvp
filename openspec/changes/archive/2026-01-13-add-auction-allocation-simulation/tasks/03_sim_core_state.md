# Task 03: Simulation Core State Management

**Status**: ✅ Complete  
**Depends on**: Task 02 (Data Loading)  
**Traceable to**: `requirements.md` - Step 2 (Fixed Supply Extraction), Step 3 (Factual Baseline)

---

## Goal

Implement core simulation state management: fixed supply extraction, price calculation, and factual baseline metrics.

---

## Inputs

From Task 02:
- Loaded `factual_paid_impressions` DataFrame
- Loaded `category_metadata` DataFrame
- Loaded `time_bucket_config` dict

---

## Outputs

### Module: `src/sim_state.py`

**Classes**:
```python
class SimulationState:
    """Core simulation state container"""
    
    def __init__(self, config: dict):
        self.fixed_supply: dict = {}  # {(time_bucket, category_id): impressions}
        self.price_per_impression: dict = {}  # {category_id: price}
        self.factual_baseline: dict = {}  # {user_id: metrics}
        self.remaining_budget: dict = {}  # {user_id: amount}
        self.budget_spent_to_date: dict = {}  # {user_id: amount}
        
    def extract_fixed_supply(self, factual_df: pd.DataFrame) -> None:
        """Extract and store fixed supply per (time_bucket, category_id)"""
        
    def calculate_prices(self, factual_df: pd.DataFrame) -> None:
        """Calculate price_per_impression per category"""
        
    def compute_factual_baseline(self, factual_df: pd.DataFrame, budgets_df: pd.DataFrame) -> None:
        """Compute factual metrics for comparison"""
        
    def initialize_budgets(self, budgets_df: pd.DataFrame) -> None:
        """Initialize remaining_budget from ad_placer_budgets"""
```

---

## Acceptance Checks

### Fixed Supply Extraction (Step 2)
- [ ] Supply aggregated correctly: `sum(impressions)` per `(time_bucket, category_id)`
- [ ] All time buckets from input data captured
- [ ] All categories from input data captured
- [ ] Supply stored in deterministic structure (sorted keys)

### Price Calculation (Step 2)
- [ ] Price formula correct: `sum(spend) / sum(impressions)` per category
- [ ] Division by zero handled (skip category if impressions = 0)
- [ ] Prices stored per `category_id`
- [ ] Prices are decimal/float (not integer division)

### Factual Baseline (Step 3)
- [ ] Baseline aggregates impressions per `(user_id, time_bucket, category_id)`
- [ ] Baseline calculates spend: `impressions × price_per_impression[category_id]`
- [ ] Baseline calculates budget utilization: `total_spend / budget_planned`
- [ ] All users from factual data included

### Budget Initialization
- [ ] `remaining_budget` = `budget_planned - budget_spent_start`
- [ ] `budget_spent_to_date` initialized to `budget_spent_start`
- [ ] All users from budgets file included

### Testing
- [ ] Unit test: extract_fixed_supply with simple data
- [ ] Unit test: calculate_prices with simple data
- [ ] Unit test: compute_factual_baseline with simple data
- [ ] Unit test: initialize_budgets with simple data
- [ ] Integration test: full state initialization

**Maps to**:
- AC-003: Extract fixed supply per (time_bucket, category_id)
- AC-004: Calculate price per impression per category correctly

---

## Changed Files Expectation

**New files**:
- `simulator/src/sim_state.py` (~200 lines)
- `simulator/tests/test_sim_state.py` (~250 lines)
- `simulator/tests/fixtures/simple_factual.csv` (test fixture)
- `simulator/tests/fixtures/simple_budgets.csv` (test fixture)

**Modified files**: None

---

## Notes

- **Determinism**: Use sorted keys when iterating over dicts
- **Supply conservation**: This step doesn't allocate, just extracts factual supply
- Store all state in `SimulationState` class for easy passing between functions
- Price calculation should handle edge cases (zero impressions)

