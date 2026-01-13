# Task 04: Auction Ranking (Pressure-Based)

**Status**: ✅ Complete  
**Depends on**: Task 03 (Simulation Core State)  
**Traceable to**: `requirements.md` - Step 4.2 (Calculate Pressure Scores), Step 4.3 (Rank Ad Placers)

---

## Goal

Implement pressure-based ranking algorithm for ad placers with deterministic tie-breaking.

---

## Inputs

From Task 03:
- `SimulationState.remaining_budget` dict
- Current `time_bucket` (datetime)
- `simulation_end` (datetime from config)
- `bucket_duration_minutes` (int from config)

---

## Outputs

### Module: `src/auction_ranking.py`

**Functions**:
```python
def calculate_pressure_score(
    remaining_budget: float,
    remaining_time_pressure: float
) -> float:
    """Calculate pressure score: remaining_budget / max(remaining_time_pressure, 1)"""
    
def calculate_remaining_time_pressure(
    current_time_bucket: datetime,
    simulation_end: datetime,
    bucket_duration_minutes: int
) -> float:
    """Calculate remaining time pressure component"""
    
def rank_ad_placers(
    eligible_users: list[str],
    remaining_budget: dict[str, float],
    remaining_time_pressure: float
) -> list[str]:
    """
    Rank ad placers by pressure score (descending).
    Tie-break by user_id (lexicographic ascending).
    Returns sorted list of user_ids.
    """
```

---

## Acceptance Checks

### Pressure Score Calculation
- [ ] Formula correct: `remaining_budget / max(remaining_time_pressure, 1)`
- [ ] Handles remaining_time_pressure = 0 (uses max(_, 1))
- [ ] Returns float (not integer)
- [ ] Handles negative remaining_budget (should not occur, but handle gracefully)

### Remaining Time Pressure Calculation
- [ ] Formula: `(simulation_end - current_time_bucket) / bucket_duration`
- [ ] Returns float (time in bucket units)
- [ ] Handles case where current_time_bucket >= simulation_end (returns 0)

### Ranking
- [ ] Ad placers sorted by pressure score descending (highest first)
- [ ] Tie-breaking uses user_id lexicographic ascending
- [ ] Returns deterministic order (same input → same output)
- [ ] Empty input returns empty list
- [ ] Single user returns single-element list

### Determinism (REQ-DET-002)
- [ ] Multiple runs with same data produce identical ranking
- [ ] Tie-breaking is explicit and documented
- [ ] No hash-based ordering (use sorted())

### Testing
- [ ] Unit test: calculate_pressure_score with various inputs
- [ ] Unit test: calculate_remaining_time_pressure with various time buckets
- [ ] Unit test: rank_ad_placers with no ties
- [ ] Unit test: rank_ad_placers with ties (verify user_id tie-breaking)
- [ ] Unit test: rank_ad_placers with identical pressure scores for all users
- [ ] Unit test: rank_ad_placers with empty input
- [ ] Determinism test: run ranking 100 times, verify identical output

**Maps to**:
- AC-006: Calculate pressure scores using specified formula
- AC-007: Rank ad placers by pressure score (descending)
- AC-DET-002: Tie-breaking uses deterministic user_id ordering

---

## Changed Files Expectation

**New files**:
- `simulator/src/auction_ranking.py` (~100 lines)
- `simulator/tests/test_auction_ranking.py` (~200 lines)

**Modified files**: None

---

## Notes

- **Determinism critical**: This is where REQ-DET-002 is enforced
- Pressure score formula is core hypothesis being tested
- Tie-breaking by user_id ensures repeatability
- Use `sorted()` with explicit key for deterministic ordering

