# Task 09: Synthetic Demo Data Generator

**Status**: ✅ Complete  
**Depends on**: Tasks 01-08 (all prior tasks)  
**Traceable to**: `requirements.md` - Testing Strategy, Determinism Requirements

---

## Goal

Create synthetic demo dataset generator for testing, demos, and documentation. Enables full end-to-end simulation without real data.

---

## Inputs

- Configuration parameters:
  - Number of users (ad placers)
  - Number of categories
  - Number of time buckets
  - Date range
  - Budget distributions

---

## Outputs

### Module: `src/demo_data_generator.py`

**Functions**:
```python
def generate_factual_paid_impressions(
    num_users: int,
    num_categories: int,
    num_buckets: int,
    start_date: datetime
) -> pd.DataFrame:
    """Generate synthetic factual_paid_impressions.csv data"""
    
def generate_ad_placer_budgets(
    user_ids: list[str],
    budget_range: tuple[float, float]
) -> pd.DataFrame:
    """Generate synthetic ad_placer_budgets.csv data"""
    
def generate_time_bucket_config(
    start_date: datetime,
    end_date: datetime,
    bucket_duration_minutes: int
) -> dict:
    """Generate synthetic time_bucket_config.csv data"""
    
def generate_category_metadata(
    category_ids: list[str]
) -> pd.DataFrame:
    """Generate synthetic category_metadata.csv data"""
    
def generate_full_demo_dataset(
    output_dir: str,
    config: dict
) -> None:
    """Generate all 4 input CSV files for demo"""
```

### CLI Script: `scripts/generate_demo_data.py`

```bash
# Usage example
python scripts/generate_demo_data.py \
  --output-dir data/inputs/demo \
  --num-users 50 \
  --num-categories 10 \
  --num-buckets 24 \
  --start-date 2025-01-06
```

---

## Acceptance Checks

### Data Generation
- [ ] Generated data matches input schemas exactly
- [ ] All required columns present
- [ ] Data types match schema
- [ ] No missing values in required fields
- [ ] ISO 8601 datetime format
- [ ] Category IDs use leaf node format (e.g., `transport.used_cars.bmw`)

### Data Characteristics
- [ ] Realistic budget distributions (varied but plausible)
- [ ] Realistic impression distributions (varied by category and time)
- [ ] Some users with high budgets, some with low
- [ ] Some categories with high impressions, some with low
- [ ] Varied PPV flag distribution (not all true/false)

### Determinism
- [ ] Generator supports fixed seed for reproducibility
- [ ] Same seed → same dataset (byte-for-byte)
- [ ] Default seed documented

### CLI
- [ ] CLI accepts all configuration parameters
- [ ] CLI validates parameters before generation
- [ ] CLI writes to specified output directory
- [ ] CLI reports success/failure clearly
- [ ] CLI has `--help` documentation

### Testing
- [ ] Unit test: generate each input file independently
- [ ] Unit test: verify schemas match spec
- [ ] Integration test: generate full dataset, load with data_loader
- [ ] Integration test: run full simulation with generated data
- [ ] Integration test: verify supply conservation with generated data

**Maps to**:
- AC-DET-001: Deterministic results (generator enables testing)
- AC-001: Load all input CSV files (tests with generated data)

---

## Changed Files Expectation

**New files**:
- `simulator/src/demo_data_generator.py` (~250 lines)
- `simulator/scripts/generate_demo_data.py` (~100 lines, CLI wrapper)
- `simulator/tests/test_demo_data_generator.py` (~200 lines)
- `simulator/data/inputs/demo/` (directory for generated demo data)

**Modified files**:
- `simulator/README.md` (add demo data generation instructions)

---

## Notes

- **Not for production**: Demo data only, not real allocation
- Useful for:
  - Testing without real data
  - Demos and documentation
  - Onboarding new developers
  - Quick iteration during development
- Keep data generation logic simple (avoid over-engineering)
- Seed should be configurable for reproducibility

