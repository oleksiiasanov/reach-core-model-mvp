# Requirements: Auction-Based Allocation Simulation

## Overview

This document specifies the requirements for the Lite MVP simulator that validates auction-based allocation of paid impressions in the category feed.

## Input Schemas

All inputs are CSV files with UTF-8 encoding. Missing required fields cause validation error.

### Input 1: Factual Paid Impressions

**File**: `factual_paid_impressions.csv`

**Purpose**: Historical paid impressions data per category per time bucket (source of fixed supply)

| Column | Type | Required | Description | Example |
|--------|------|----------|-------------|---------|
| `time_bucket` | ISO 8601 datetime | Yes | Start timestamp of time bucket | `2025-01-06T10:00:00Z` |
| `category_id` | string | Yes | Leaf category ID in category tree | `transport.used_cars.bmw` |
| `user_id` | string | Yes | Ad placer user ID | `user_12345` |
| `ad_id` | string | Yes | Individual ad ID | `ad_67890` |
| `impressions` | integer | Yes | Number of paid impressions delivered | `150` |
| `spend` | decimal | Yes | Amount spent on these impressions | `75.00` |
| `ppv_flag` | boolean | Yes | Whether ad had PPV flag enabled | `true` |

**Aggregation**: System will aggregate to `(time_bucket, category_id)` level for fixed supply extraction.

### Input 2: Ad Placer Budgets

**File**: `ad_placer_budgets.csv`

**Purpose**: Budget information per ad placer for simulation period

| Column | Type | Required | Description | Example |
|--------|------|----------|-------------|---------|
| `user_id` | string | Yes | Ad placer user ID | `user_12345` |
| `budget_planned` | decimal | Yes | Total budget allocated for period | `5000.00` |
| `budget_spent_start` | decimal | Yes | Spend at start of simulation period | `2000.00` |

**Derived**: `remaining_budget = budget_planned - budget_spent_start`

### Input 3: Time Bucket Configuration

**File**: `time_bucket_config.csv`

**Purpose**: Define time bucket parameters for simulation

| Column | Type | Required | Description | Example |
|--------|------|----------|-------------|---------|
| `simulation_start` | ISO 8601 datetime | Yes | Start of simulation period | `2025-01-06T00:00:00Z` |
| `simulation_end` | ISO 8601 datetime | Yes | End of simulation period | `2025-01-07T00:00:00Z` |
| `bucket_duration_minutes` | integer | Yes | Duration of each time bucket in minutes | `60` |

**Note**: Single-row file defining simulation parameters.

### Input 4: Category Metadata

**File**: `category_metadata.csv`

**Purpose**: Category information for price calculation

| Column | Type | Required | Description | Example |
|--------|------|----------|-------------|---------|
| `category_id` | string | Yes | Leaf category ID | `transport.used_cars.bmw` |
| `category_name` | string | No | Human-readable name | `BMW` |
| `parent_category` | string | No | Parent in category tree | `transport.used_cars` |

**Note**: Used for reporting and price per impression calculation grouping.

---

## Output Schemas

All outputs are CSV files with UTF-8 encoding.

### Output 1: Per-User Comparison Table

**File**: `comparison_per_user.csv`

**Purpose**: Side-by-side comparison of factual vs simulated allocation per user

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `user_id` | string | Ad placer user ID | `user_12345` |
| `category_id` | string | Leaf category ID | `transport.used_cars.bmw` |
| `time_bucket` | ISO 8601 datetime | Time bucket | `2025-01-06T10:00:00Z` |
| `factual_impressions` | integer | Impressions delivered (factual) | `150` |
| `simulated_impressions` | integer | Impressions allocated (simulated) | `175` |
| `delta_impressions` | integer | Difference (sim - fact) | `25` |
| `factual_spend` | decimal | Spend (factual) | `75.00` |
| `simulated_spend` | decimal | Spend (simulated) | `87.50` |
| `delta_spend` | decimal | Difference (sim - fact) | `12.50` |
| `factual_budget_utilization` | decimal | Budget used % (factual) | `0.60` |
| `simulated_budget_utilization` | decimal | Budget used % (simulated) | `0.70` |

### Output 2: Supply Conservation Validation

**File**: `supply_conservation.csv`

**Purpose**: Verify supply conservation per category per time bucket

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `time_bucket` | ISO 8601 datetime | Time bucket | `2025-01-06T10:00:00Z` |
| `category_id` | string | Leaf category ID | `transport.used_cars.bmw` |
| `factual_total_impressions` | integer | Total impressions (factual) | `5000` |
| `simulated_total_impressions` | integer | Total impressions (simulated) | `5000` |
| `delta` | integer | Difference (sim - fact) | `0` |
| `supply_conserved` | boolean | Whether supply == supply | `true` |

**Requirement**: `delta MUST equal 0` for all rows (supply conservation).

### Output 3: Aggregate Metrics

**File**: `aggregate_metrics.csv`

**Purpose**: Overall simulation metrics and hypothesis validation

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `metric_name` | string | Metric identifier | `total_impressions_factual` |
| `metric_value` | decimal | Metric value | `125000.00` |
| `metric_unit` | string | Unit of measurement | `impressions` |

**Required metrics**:
- `total_impressions_factual`
- `total_impressions_simulated`
- `total_spend_factual`
- `total_spend_simulated`
- `avg_budget_utilization_factual`
- `avg_budget_utilization_simulated`
- `pct_advertisers_improved` (% with better value delivery)
- `pct_advertisers_degraded_20pct` (% losing >20% impressions)

### Output 4: Budget Constraint Validation

**File**: `budget_validation.csv`

**Purpose**: Verify no budget overruns in simulation

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `user_id` | string | Ad placer user ID | `user_12345` |
| `budget_planned` | decimal | Total budget | `5000.00` |
| `simulated_spend` | decimal | Simulated spend | `4850.00` |
| `budget_remaining` | decimal | Remaining budget | `150.00` |
| `budget_violated` | boolean | Whether spend > budget | `false` |

**Requirement**: `budget_violated MUST be false` for all rows.

---

## Deterministic Requirements

### REQ-DET-001: Repeatable Results
**Requirement**: Running the simulator multiple times with identical inputs MUST produce identical outputs.

**Implementation**:
- No random number generation
- No non-deterministic operations (e.g., hash ordering without sort)
- Fixed iteration order over data structures
- Timestamps from input data only

**Validation**: Run simulation twice, compare outputs byte-for-byte.

### REQ-DET-002: Explicit Tie-Breaking
**Requirement**: When multiple ad placers have identical pressure scores, tie-breaking MUST use deterministic ordering.

**Implementation**: Sort by `user_id` (lexicographic) when pressure values are equal.

---

## Algorithm Steps

The simulator MUST follow these steps in order:

### Step 1: Data Ingestion and Validation

1. Load all input CSV files
2. Validate required columns present
3. Validate data types match schema
4. Check for missing values in required fields
5. Abort if validation fails with error report

### Step 2: Fixed Supply Extraction

For each `(time_bucket, category_id)` combination:
1. Aggregate `impressions` from factual data
2. Store as `fixed_supply[time_bucket][category_id] = sum(impressions)`
3. Calculate `price_per_impression[category_id] = sum(spend) / sum(impressions)`

### Step 3: Factual Baseline Calculation

For each `user_id`:
1. Aggregate factual impressions per `(time_bucket, category_id)`
2. Calculate factual spend: `impressions × price_per_impression[category_id]`
3. Calculate factual budget utilization: `total_spend / budget_planned`
4. Store baseline metrics for comparison

### Step 4: Simulation Loop (Bucket by Bucket)

For each `time_bucket` in chronological order:

#### 4.1: Identify Eligible Ad Placers
- Filter to ad placers with `remaining_budget > 0`
- Filter to ad placers with ads in categories active in this time bucket

#### 4.2: Calculate Pressure Scores
For each eligible ad placer:
```
remaining_budget = budget_planned - budget_spent_to_date
remaining_time_pressure = (simulation_end - time_bucket) / bucket_duration
pressure_score = remaining_budget / max(remaining_time_pressure, 1)
```

#### 4.3: Rank Ad Placers (Pressure-Based)
- Sort ad placers by `pressure_score` (descending)
- Tie-break by `user_id` (lexicographic ascending)

#### 4.4: Allocate Impressions (Category by Category)

For each `category_id` in this time bucket:

1. Get `available_supply = fixed_supply[time_bucket][category_id]`
2. Get `price = price_per_impression[category_id]`
3. Initialize `allocated_impressions = {}`

4. **Allocation loop** (iterate through ranked ad placers):
   - For each ad placer in rank order:
     - `budget_available = remaining_budget[user_id]`
     - `max_affordable = floor(budget_available / price)`
     - `max_allocatable = min(max_affordable, available_supply)`
     - `allocated = max_allocatable`
     - `allocated_impressions[user_id] = allocated`
     - `available_supply -= allocated`
     - `cost = allocated × price`
     - `remaining_budget[user_id] -= cost`
     - If `available_supply == 0`, break loop

5. Record allocations for this `(time_bucket, category_id)`

#### 4.5: Update Budget Tracking
- Update `budget_spent_to_date` for all ad placers allocated in this bucket

### Step 5: Comparison Generation

For each `user_id`:
1. Join factual and simulated allocations on `(user_id, time_bucket, category_id)`
2. Calculate deltas: `sim - fact`
3. Calculate budget utilization for both
4. Output to `comparison_per_user.csv`

### Step 6: Validation Checks

1. **Supply Conservation**: For each `(time_bucket, category_id)`:
   - Verify `sum(simulated_impressions) == sum(factual_impressions)`
   - Output to `supply_conservation.csv`

2. **Budget Constraints**: For each `user_id`:
   - Verify `simulated_spend <= budget_planned`
   - Output to `budget_validation.csv`

3. **Aggregate Metrics**: Calculate and output required metrics

---

## Acceptance Criteria Checklist

### Functional Requirements

- [ ] **AC-001**: System loads all input CSV files without error
- [ ] **AC-002**: System validates input schemas and aborts on missing/invalid data
- [ ] **AC-003**: System extracts fixed supply per `(time_bucket, category_id)`
- [ ] **AC-004**: System calculates price per impression per category correctly
- [ ] **AC-005**: System processes time buckets in chronological order
- [ ] **AC-006**: System calculates pressure scores using specified formula
- [ ] **AC-007**: System ranks ad placers by pressure score (descending)
- [ ] **AC-008**: System allocates impressions respecting budget constraints
- [ ] **AC-009**: System generates all required output CSV files
- [ ] **AC-010**: System outputs comparison table with all specified columns

### Determinism Requirements

- [ ] **AC-DET-001**: Running simulation twice produces identical outputs (byte-for-byte)
- [ ] **AC-DET-002**: Tie-breaking uses deterministic `user_id` ordering
- [ ] **AC-DET-003**: No random number generation in algorithm
- [ ] **AC-DET-004**: Data structure iteration order is fixed (sorted)

### Supply Conservation Requirements

- [ ] **AC-SUPPLY-001**: Total simulated impressions equals total factual impressions
- [ ] **AC-SUPPLY-002**: Per-bucket supply conservation: `sim == fact` for all buckets
- [ ] **AC-SUPPLY-003**: Per-category supply conservation: `sim == fact` for all categories
- [ ] **AC-SUPPLY-004**: `supply_conservation.csv` shows `delta = 0` for all rows

### Budget Constraint Requirements

- [ ] **AC-BUDGET-001**: No ad placer exceeds their `budget_planned`
- [ ] **AC-BUDGET-002**: `budget_validation.csv` shows `budget_violated = false` for all rows
- [ ] **AC-BUDGET-003**: Remaining budget is non-negative for all ad placers
- [ ] **AC-BUDGET-004**: Budget tracking updates correctly after each allocation

### Comparison Requirements

- [ ] **AC-COMP-001**: Every user in factual data appears in comparison table
- [ ] **AC-COMP-002**: Delta calculations are correct: `sim - fact`
- [ ] **AC-COMP-003**: Budget utilization calculated correctly for both fact and sim
- [ ] **AC-COMP-004**: Aggregate metrics include all required metrics

### Performance Requirements

- [ ] **AC-PERF-001**: Simulation completes within reasonable time (TBD based on data size)
- [ ] **AC-PERF-002**: Memory usage is acceptable for expected data volumes

### Error Handling Requirements

- [ ] **AC-ERROR-001**: Clear error messages for invalid input schemas
- [ ] **AC-ERROR-002**: Clear error messages for missing required files
- [ ] **AC-ERROR-003**: Clear error messages for data validation failures
- [ ] **AC-ERROR-004**: Simulation aborts on critical errors (no partial results)

---

## Explicitly Out of Scope

The following are **NOT** requirements for this MVP simulator:

### Not Simulated
- ❌ Organic ranking or organic impression allocation
- ❌ Feed ranking algorithms
- ❌ User behavior changes (clicks, engagement)
- ❌ UI/UX behavior
- ❌ Other feed types (only category feed)
- ❌ Ad relevance or targeting quality

### Not Supported
- ❌ Second-price auction mechanisms
- ❌ Seller caps or advertiser constraints
- ❌ Dynamic pricing (fixed price only)
- ❌ Ad-level allocation (user-level only)
- ❌ Real-time processing (offline batch only)
- ❌ Incremental updates (full simulation only)

### Not Included
- ❌ Production deployment
- ❌ API endpoints
- ❌ Database integration
- ❌ Monitoring or alerting
- ❌ A/B testing framework
- ❌ User-facing UI

---

## Glossary Reference

For detailed term definitions, see:
- `openspec/project.md` - Platform-wide glossary
- `openspec/changes/add-auction-allocation-simulation/GLOSSARY.md` - Comprehensive glossary
- `openspec/changes/add-auction-allocation-simulation/design.md` - Technical context

