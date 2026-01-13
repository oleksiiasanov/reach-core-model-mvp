# Task 06: Billing and Budget Pacing Tracking

**Status**: ✅ Complete  
**Depends on**: Task 05 (Allocation Engine)  
**Traceable to**: `requirements.md` - Step 4.5 (Update Budget Tracking), Budget Terms (GLOSSARY)

---

## Goal

Implement billing calculations and budget pacing tracking throughout the simulation.

---

## Inputs

From Task 05:
- `AllocationResult` for each `(time_bucket, category_id)`
- `price_per_impression[category_id]`
- Current `remaining_budget[user_id]`

---

## Outputs

### Module: `src/billing.py`

**Functions**:
```python
def calculate_spend(
    impressions: int,
    price_per_impression: float
) -> Decimal:
    """Calculate spend for impressions: impressions × price"""
    
def update_budget_spent(
    user_id: str,
    spend: Decimal,
    state: SimulationState
) -> None:
    """Update budget_spent_to_date and remaining_budget"""
    
def get_budget_utilization(
    user_id: str,
    state: SimulationState,
    budgets_df: pd.DataFrame
) -> float:
    """Calculate budget utilization: budget_spent / budget_planned"""
```

### Data Structure: Budget Tracking
```python
@dataclass
class BudgetSnapshot:
    user_id: str
    time_bucket: datetime
    budget_planned: Decimal
    budget_spent: Decimal
    remaining_budget: Decimal
    utilization: float  # 0.0 to 1.0
```

---

## Acceptance Checks

### Billing Calculations
- [ ] Spend formula correct: `impressions × price_per_impression`
- [ ] Use `Decimal` for monetary amounts (avoid float precision issues)
- [ ] Rounding to 2 decimal places for currency (cents)
- [ ] Handle zero impressions (spend = 0)

### Budget Updates (Step 4.5)
- [ ] `budget_spent_to_date` incremented by spend amount
- [ ] `remaining_budget` decremented by spend amount
- [ ] Updates happen atomically (both or neither)
- [ ] Updates happen immediately after allocation

### Budget Utilization
- [ ] Formula correct: `budget_spent / budget_planned`
- [ ] Returns float between 0.0 and 1.0 (or >1.0 if overspent, should not happen)
- [ ] Handles budget_planned = 0 (return 0.0 or error)

### Budget Constraint Validation (AC-BUDGET-001 through AC-BUDGET-004)
- [ ] After every update: `remaining_budget >= 0`
- [ ] After simulation: `budget_spent <= budget_planned` for all users
- [ ] `BudgetConstraintError` raised if budget exceeded
- [ ] Validation happens at end of each time bucket

### Tracking
- [ ] Budget snapshots recorded per time bucket (for analysis)
- [ ] Snapshots include all required fields
- [ ] Snapshots stored in deterministic order (sorted by user_id)

### Testing
- [ ] Unit test: calculate_spend with various prices and impressions
- [ ] Unit test: update_budget_spent updates both fields correctly
- [ ] Unit test: get_budget_utilization calculates correctly
- [ ] Unit test: budget constraint validation catches overspend
- [ ] Integration test: full budget tracking through multi-bucket simulation

**Maps to**:
- AC-BUDGET-001: No advertiser exceeds budget
- AC-BUDGET-002: budget_validation.csv shows no violations
- AC-BUDGET-003: Remaining budget non-negative
- AC-BUDGET-004: Budget tracking updates correctly

---

## Changed Files Expectation

**New files**:
- `simulator/src/billing.py` (~100 lines)
- `simulator/tests/test_billing.py` (~200 lines)

**Modified files**:
- `simulator/src/sim_state.py` (add budget_snapshots storage)
- `simulator/src/errors.py` (add BudgetConstraintError if not present)

---

## Notes

- **Use Decimal for money**: Avoid float precision issues with currency
- Budget tracking is critical for hypothesis validation
- Pacing tracking enables analysis of spend distribution over time
- Validation should be strict: any budget violation is a critical error

