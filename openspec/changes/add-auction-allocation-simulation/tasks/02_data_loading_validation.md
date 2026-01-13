# Task 02: Data Loading and Validation

**Status**: ✅ Complete  
**Depends on**: Task 01 (Project Setup)  
**Traceable to**: `requirements.md` - Input Schemas, Step 1 (Data Ingestion and Validation)

---

## Goal

Implement CSV data loading with strict schema validation for all 4 input files, enforcing the frozen input schemas.

---

## Inputs

### Required Input Files (from spec)
1. `factual_paid_impressions.csv`
2. `ad_placer_budgets.csv`
3. `time_bucket_config.csv`
4. `category_metadata.csv`

### Schemas (from requirements.md)
- Exact column names, types, and required flags
- UTF-8 encoding requirement
- Missing required fields → validation error

---

## Outputs

### Module: `src/data_loader.py`

**Functions**:
```python
def load_factual_impressions(path: str) -> pd.DataFrame:
    """Load and validate factual_paid_impressions.csv"""
    
def load_ad_placer_budgets(path: str) -> pd.DataFrame:
    """Load and validate ad_placer_budgets.csv"""
    
def load_time_bucket_config(path: str) -> dict:
    """Load and validate time_bucket_config.csv (single row → dict)"""
    
def load_category_metadata(path: str) -> pd.DataFrame:
    """Load and validate category_metadata.csv"""
```

### Module: `src/validators.py`

**Functions**:
```python
def validate_schema(df: pd.DataFrame, schema: dict) -> None:
    """Validate dataframe matches schema (columns, types, required)"""
    
def validate_no_missing_required(df: pd.DataFrame, required_cols: list) -> None:
    """Check no missing values in required columns"""
    
def validate_datetime_format(series: pd.Series) -> None:
    """Validate ISO 8601 datetime format"""
```

---

## Acceptance Checks

### Functional
- [ ] All 4 CSV loaders implemented and working
- [ ] Schema validation checks column names exactly
- [ ] Schema validation checks data types (string, int, decimal, bool, datetime)
- [ ] Required field validation aborts on missing values
- [ ] Datetime parsing validates ISO 8601 format
- [ ] UTF-8 encoding enforced on load

### Error Handling
- [ ] `ValidationError` raised on missing columns
- [ ] `ValidationError` raised on wrong data types
- [ ] `ValidationError` raised on missing required values
- [ ] Error messages include: filename, column name, expected vs actual
- [ ] Clear error message shows which validation failed

### Testing
- [ ] Unit tests for each loader with valid data (pass)
- [ ] Unit tests for each loader with invalid schema (fail)
- [ ] Unit tests for missing required fields (fail)
- [ ] Unit tests for wrong data types (fail)
- [ ] Integration test: load all 4 files successfully

**Maps to**:
- AC-001: Load all input CSV files without error
- AC-002: Validate input schemas and abort on missing/invalid data
- AC-ERROR-001: Clear error messages for invalid input schemas
- AC-ERROR-002: Clear error messages for missing required files

---

## Changed Files Expectation

**New files**:
- `simulator/src/data_loader.py` (~150 lines)
- `simulator/src/validators.py` (~100 lines)
- `simulator/src/schemas.py` (~80 lines, schema definitions)
- `simulator/tests/test_data_loader.py` (~200 lines)
- `simulator/tests/test_validators.py` (~150 lines)
- `simulator/tests/fixtures/valid_*.csv` (4 test fixture files)
- `simulator/tests/fixtures/invalid_*.csv` (4 test fixture files)

**Modified files**: None

---

## Notes

- **Determinism**: DataFrame loading should preserve row order (use `pd.read_csv` without shuffling)
- **Schema definitions**: Store in `schemas.py` as constants for reuse
- All validation must happen before any processing (fail fast)
- Test fixtures should be minimal but valid examples

