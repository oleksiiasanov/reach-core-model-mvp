# Task 07: Simulation Orchestrator (Main Loop)

**Status**: ✅ Complete  
**Depends on**: Tasks 03, 04, 05, 06  
**Traceable to**: `requirements.md` - Step 4 (Simulation Loop), Algorithm Steps

---

## Goal

Implement main simulation orchestrator that runs the bucket-by-bucket simulation loop, coordinating all components.

---

## Inputs

From previous tasks:
- Loaded input data (Task 02)
- `SimulationState` (Task 03)
- `rank_ad_placers()` (Task 04)
- `allocate_impressions_for_bucket_category()` (Task 05)
- Budget tracking (Task 06)

---

## Outputs

### Module: `src/simulator.py`

**Classes**:
```python
class AuctionSimulator:
    """Main simulation orchestrator"""
    
    def __init__(self, config: dict):
        self.state: SimulationState = None
        self.config: dict = config
        self.results: list[AllocationResult] = []
        
    def run(
        self,
        factual_df: pd.DataFrame,
        budgets_df: pd.DataFrame,
        config_dict: dict
    ) -> SimulationResults:
        """
        Run full simulation.
        Returns: SimulationResults with all allocations and metrics.
        """
        
    def run_time_bucket(
        self,
        time_bucket: datetime,
        categories: list[str]
    ) -> list[AllocationResult]:
        """Run simulation for one time bucket across all categories"""
        
    def identify_eligible_users(
        self,
        time_bucket: datetime,
        category_id: str
    ) -> list[str]:
        """Identify users with remaining budget and ads in category"""
```

### Data Structure: Simulation Results
```python
@dataclass
class SimulationResults:
    allocations: list[AllocationResult]
    budget_snapshots: list[BudgetSnapshot]
    factual_baseline: dict
    metadata: dict  # simulation parameters, timestamps, etc.
```

---

## Acceptance Checks

### Main Loop (Step 4)
- [ ] Time buckets processed in chronological order
- [ ] For each time bucket: process all categories
- [ ] For each category: identify eligible users, rank, allocate
- [ ] State updates after each bucket
- [ ] Progress logging (INFO level)

### Eligible User Identification (Step 4.1)
- [ ] Filter users with `remaining_budget > 0`
- [ ] Filter users with ads in current category (from factual data)
- [ ] Return list of eligible user_ids
- [ ] Handle case with no eligible users (skip allocation, log warning)

### Orchestration Flow
- [ ] Step 1: Initialize simulation state
- [ ] Step 2: Extract fixed supply
- [ ] Step 3: Calculate factual baseline
- [ ] Step 4: Run simulation loop (bucket by bucket)
- [ ] Step 5: Generate comparison (next task)
- [ ] Step 6: Run validation checks (next task)

### Determinism (REQ-DET-001)
- [ ] Time buckets sorted before iteration
- [ ] Categories sorted before iteration within bucket
- [ ] Same inputs produce same results (integration test)
- [ ] No non-deterministic operations

### Error Handling
- [ ] Abort on critical errors (supply conservation, budget constraint)
- [ ] Log warnings for non-critical issues (no eligible users)
- [ ] Collect and report all errors at end
- [ ] Clean error messages with context (bucket, category, user)

### Testing
- [ ] Unit test: run_time_bucket with simple data
- [ ] Unit test: identify_eligible_users with various scenarios
- [ ] Integration test: run full simulation with small dataset
- [ ] Integration test: verify determinism (run twice, compare results)
- [ ] Integration test: verify all steps execute in order

**Maps to**:
- AC-005: Process time buckets in chronological order
- AC-DET-001: Running simulation twice produces identical outputs

---

## Changed Files Expectation

**New files**:
- `simulator/src/simulator.py` (~250 lines)
- `simulator/tests/test_simulator.py` (~300 lines)
- `simulator/tests/fixtures/small_simulation_dataset/` (test fixtures)

**Modified files**: None

---

## Notes

- **Orchestrator is the main entry point** for simulation
- Keep orchestration logic clean - delegate to specialized modules
- Determinism is critical - verify in integration tests
- Progress logging helps with debugging and monitoring long runs

