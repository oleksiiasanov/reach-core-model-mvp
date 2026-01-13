# Task 05: Allocation Engine with Supply Conservation

**Status**: ✅ Complete  
**Depends on**: Task 04 (Auction Ranking)  
**Traceable to**: `requirements.md` - Step 4.4 (Allocate Impressions), Supply Conservation Requirements

---

## Goal

Implement core allocation engine that distributes impressions to ranked ad placers while strictly conserving supply.

---

## Inputs

From previous tasks:
- Ranked list of `user_ids` (from Task 04)
- `fixed_supply[(time_bucket, category_id)]` (from Task 03)
- `price_per_impression[category_id]` (from Task 03)
- `remaining_budget[user_id]` (from SimulationState)

---

## Outputs

### Module: `src/allocation_engine.py`

**Functions**:
```python
def allocate_impressions_for_bucket_category(
    ranked_users: list[str],
    available_supply: int,
    price: float,
    remaining_budget: dict[str, float]
) -> dict[str, int]:
    """
    Allocate impressions to ranked users for one (time_bucket, category_id).
    Returns: {user_id: impressions_allocated}
    Modifies: remaining_budget dict (updates in-place)
    """
    
def validate_supply_conservation(
    allocated: dict[str, int],
    original_supply: int
) -> None:
    """
    Verify sum(allocated) == original_supply.
    Raises SupplyConservationError if violated.
    """
```

### Data Structure: Allocation Result
```python
@dataclass
class AllocationResult:
    time_bucket: datetime
    category_id: str
    allocations: dict[str, int]  # {user_id: impressions}
    supply_used: int
    supply_available: int
```

---

## Acceptance Checks

### Allocation Logic (Step 4.4)
- [ ] Iterate through ranked users in order (rank preserved)
- [ ] For each user: calculate `budget_available = remaining_budget[user_id]`
- [ ] For each user: calculate `max_affordable = floor(budget_available / price)`
- [ ] For each user: calculate `max_allocatable = min(max_affordable, available_supply)`
- [ ] Allocate `max_allocatable` to user
- [ ] Update `available_supply -= allocated`
- [ ] Update `remaining_budget[user_id] -= (allocated × price)`
- [ ] Stop when `available_supply == 0`

### Supply Conservation (AC-SUPPLY-001 through AC-SUPPLY-004)
- [ ] `sum(allocations.values()) == original_supply` for each bucket-category
- [ ] Supply conservation validated after each allocation
- [ ] `SupplyConservationError` raised if violated
- [ ] All supply must be allocated (no leftover if eligible users remain)

### Budget Constraints (AC-BUDGET-001 through AC-BUDGET-003)
- [ ] No user allocated more impressions than they can afford
- [ ] `remaining_budget[user_id]` never goes negative
- [ ] Budget updates happen atomically with allocation

### Edge Cases
- [ ] Handle available_supply = 0 (no allocation)
- [ ] Handle no eligible users (supply remains unallocated - error condition)
- [ ] Handle price = 0 (should not occur, but handle gracefully)
- [ ] Handle remaining_budget = 0 for all users (stop allocation)

### Testing
- [ ] Unit test: allocate with sufficient budget (all supply allocated)
- [ ] Unit test: allocate with insufficient budget (partial allocation)
- [ ] Unit test: supply conservation validated correctly
- [ ] Unit test: budget updates correctly
- [ ] Unit test: edge case - supply = 0
- [ ] Unit test: edge case - no eligible users
- [ ] Integration test: multi-user allocation with ranking

**Maps to**:
- AC-008: Allocate impressions respecting budget constraints
- AC-SUPPLY-001: Total simulated == total factual
- AC-SUPPLY-002: Per-bucket supply conservation
- AC-SUPPLY-003: Per-category supply conservation
- AC-BUDGET-001: No advertiser exceeds budget

---

## Changed Files Expectation

**New files**:
- `simulator/src/allocation_engine.py` (~150 lines)
- `simulator/tests/test_allocation_engine.py` (~300 lines)

**Modified files**:
- `simulator/src/errors.py` (add SupplyConservationError if not present)

---

## Notes

- **Critical**: Supply conservation is a hard requirement (delta = 0)
- Allocation must be deterministic (same inputs → same allocations)
- Budget updates happen immediately after allocation (not batched)
- Use `math.floor()` for `max_affordable` calculation (no fractional impressions)

