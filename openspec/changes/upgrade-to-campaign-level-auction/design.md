# Design: Campaign-Level Auction with Multi-Country Multi-Variant Simulation

**Change ID:** `upgrade-to-campaign-level-auction`  
**Date:** 2026-01-13  
**Status:** Draft

---

## Overview

This design document details the technical implementation of campaign-level auction-based allocation simulator with multi-country segmentation and multi-variant testing.

**Key Architectural Changes:**
1. Campaign-level tracking (not user-level)
2. Country-based segmentation
3. Multi-variant execution (default + cap-2)
4. Impression-level data processing
5. Dynamic PPV handling (paid→free transitions)

---

## Architecture

### High-Level Data Flow

```
Input Data (CSV)
      ↓
[Data Loader]
  ├─ Parse impression-level data
  ├─ Calculate campaign start times
  ├─ Validate schemas
  └─ Group by country
      ↓
[Country Splitter]
  ├─ Split data by country_id
  ├─ Create independent datasets
  └─ For each country:
      ↓
  [Variant Executor]
    ├─ Run Variant 1: Default (no caps)
    │   ├─ Initialize state
    │   ├─ Extract supply
    │   ├─ Calculate prices
    │   ├─ Run hour-by-hour simulation
    │   └─ Generate reports
    │
    └─ Run Variant 2: Cap-2 (max 2 per user)
        ├─ Initialize state
        ├─ Extract supply
        ├─ Calculate prices
        ├─ Run hour-by-hour simulation (with cap enforcement)
        └─ Generate reports
            ↓
[Report Aggregator]
  ├─ Aggregate by user_id
  ├─ Aggregate by ad_id
  ├─ Validate supply conservation
  ├─ Validate budget constraints
  └─ Generate 20 CSV files
```

---

## Module Structure

### Proposed Directory Structure

```
simulator/
├── src/
│   ├── campaign_tracker.py         (NEW) - Campaign lifecycle management
│   ├── country_splitter.py         (NEW) - Country segmentation
│   ├── variant_executor.py         (NEW) - Multi-variant orchestration
│   ├── cap_enforcer.py             (NEW) - User cap logic
│   ├── impression_loader.py        (NEW) - Impression-level data loading
│   ├── schemas_v2.py               (NEW) - Updated schemas
│   ├── data_loader.py              (MODIFY) - Add impression-level support
│   ├── sim_state.py                (MODIFY) - Campaign-level state
│   ├── auction_ranking.py          (MODIFY) - Campaign pressure calculation
│   ├── allocation_engine.py        (MODIFY) - Campaign allocation
│   ├── billing.py                  (MODIFY) - Campaign billing
│   ├── simulator.py                (MODIFY) - Country/variant orchestration
│   ├── reporting.py                (MODIFY) - Dual aggregation reports
│   └── ...
```

---

## Key Components

### 1. Campaign Tracker

**Purpose:** Manage campaign lifecycle, calculate start times, track active campaigns

**Core Class:**
```python
@dataclass
class Campaign:
    """Represents a single campaign with 24-hour budget window."""
    campaign_id: str
    ad_id: int
    user_id: int
    category_id: int
    country_id: int
    
    # Time window
    start_time: pd.Timestamp  # Calculated: end_day - 24h
    end_time: pd.Timestamp    # From end_day
    
    # Budget
    budget_planned: float     # price_per_day
    budget_spent_factual: float  # spending from data
    budget_spent_simulated: float = 0.0  # Tracked during simulation
    
    # Status
    is_default: bool = False  # True if budget_planned == 0
    pressure: float = 0.0     # Calculated per hour
    
    def is_active(self, current_hour: pd.Timestamp) -> bool:
        """Check if campaign is active at given hour."""
        return self.start_time <= current_hour < self.end_time
    
    def calculate_pressure(self, current_hour: pd.Timestamp) -> float:
        """Calculate pressure score for ranking."""
        if self.budget_planned == 0:
            return 0.0  # Default/free campaign
        
        remaining_budget = self.budget_planned - self.budget_spent_simulated
        remaining_hours = (self.end_time - current_hour).total_seconds() / 3600
        
        return remaining_budget / max(remaining_hours, 1.0)
```

**Key Methods:**
- `load_campaigns(budgets_df) -> List[Campaign]`
- `get_active_campaigns(hour, country, category) -> List[Campaign]`
- `update_campaign_spend(campaign_id, spend) -> None`

---

### 2. Country Splitter

**Purpose:** Segment data by country for independent simulations

**Core Logic:**
```python
def split_by_country(
    impressions_df: pd.DataFrame,
    campaigns: List[Campaign],
    countries: List[int] = [12, 13]
) -> Dict[int, Tuple[pd.DataFrame, List[Campaign]]]:
    """
    Split data by country_id.
    
    Returns:
        {country_id: (impressions_df, campaigns_list)}
    """
    result = {}
    
    for country_id in countries:
        # Filter impressions
        country_impressions = impressions_df[
            impressions_df.country_id == country_id
        ].copy()
        
        # Filter campaigns
        country_campaigns = [
            c for c in campaigns
            if c.country_id == country_id
        ]
        
        result[country_id] = (country_impressions, country_campaigns)
    
    return result
```

---

### 3. Variant Executor

**Purpose:** Orchestrate different simulation variants (default, cap-2)

**Core Logic:**
```python
class VariantExecutor:
    """Execute simulation with specific variant rules."""
    
    def __init__(self, variant: str, config: dict):
        self.variant = variant  # 'default' or 'cap2'
        self.config = config
        self.cap_enforcer = CapEnforcer(max_per_user=2) if variant == 'cap2' else None
    
    def run_simulation(
        self,
        impressions_df: pd.DataFrame,
        campaigns: List[Campaign],
        country_id: int
    ) -> SimulationResults:
        """
        Run simulation for this variant.
        """
        # Initialize state
        state = CampaignState(campaigns, country_id, self.variant)
        
        # Extract supply (all impressions: ppv + default)
        state.extract_supply(impressions_df)
        
        # Calculate prices (per category)
        state.calculate_prices(impressions_df, campaigns)
        
        # Run hour-by-hour
        results = []
        for hour in state.get_time_buckets():
            for category in state.get_categories():
                
                # Get active campaigns
                active = state.get_active_campaigns(hour, category)
                
                # Calculate pressure
                for campaign in active:
                    campaign.pressure = campaign.calculate_pressure(hour)
                
                # Rank campaigns
                ranked = self.rank_campaigns(active)
                
                # Allocate supply
                supply = state.get_supply(hour, category)
                price = state.get_price(category)
                
                if self.variant == 'cap2':
                    allocation = self.cap_enforcer.allocate_with_cap(
                        ranked, supply, price
                    )
                else:
                    allocation = allocate_supply_default(
                        ranked, supply, price
                    )
                
                results.append(allocation)
        
        return SimulationResults(
            variant=self.variant,
            country_id=country_id,
            allocations=results,
            campaigns=campaigns
        )
```

---

### 4. Cap Enforcer

**Purpose:** Enforce user caps (max N campaigns per user)

**Core Logic:**
```python
class CapEnforcer:
    """Enforce user-level campaign caps during allocation."""
    
    def __init__(self, max_per_user: int = 2):
        self.max_per_user = max_per_user
    
    def allocate_with_cap(
        self,
        ranked_campaigns: List[Campaign],
        supply: int,
        price: float
    ) -> AllocationResult:
        """
        Allocate supply with user cap enforcement.
        
        Max N campaigns per user can be active simultaneously.
        """
        user_active_count = {}  # {user_id: count}
        allocations = {}
        remaining_supply = supply
        
        for campaign in ranked_campaigns:
            user_id = campaign.user_id
            
            # Check cap
            if user_active_count.get(user_id, 0) >= self.max_per_user:
                continue  # Skip: user already has max campaigns active
            
            # Calculate affordable
            remaining_budget = campaign.budget_planned - campaign.budget_spent_simulated
            max_affordable = int(remaining_budget / price) if price > 0 else 0
            
            # Allocate
            allocated = min(max_affordable, remaining_supply)
            
            if allocated > 0:
                allocations[campaign.campaign_id] = allocated
                campaign.budget_spent_simulated += allocated * price
                remaining_supply -= allocated
                
                # Update active count
                user_active_count[user_id] = user_active_count.get(user_id, 0) + 1
            
            if remaining_supply == 0:
                break
        
        return AllocationResult(
            allocations=allocations,
            supply_used=supply - remaining_supply,
            supply_total=supply
        )
```

---

## Data Processing

### Impression-Level Loading

**Challenge:** Each row = 1 impression (not aggregated)

**Solution:**
```python
def load_impression_level_data(path: str) -> pd.DataFrame:
    """
    Load impression-level data efficiently.
    
    Optimizations:
    - Read in chunks if file >100MB
    - Use category dtype for string columns
    - Parse datetime once
    """
    # Define dtypes for efficiency
    dtypes = {
        'campaign_id': 'category',
        'ad_id': 'int32',
        'user_id': 'int32',
        'category_id': 'int16',
        'country_id': 'int8',
        'feed_id': 'int16',
        'ppv_label': 'category'
    }
    
    # Load with optimizations
    df = pd.read_csv(
        path,
        dtype=dtypes,
        parse_dates=['hour'],
        encoding='utf-8'
    )
    
    logger.info(f"Loaded {len(df):,} impressions")
    
    return df
```

### Supply Extraction (All Impressions)

**Key Change:** Include both ppv AND default impressions

```python
def extract_supply_all_impressions(
    impressions_df: pd.DataFrame
) -> Dict[Tuple, int]:
    """
    Extract supply per (hour, category, country).
    
    Supply = ALL impressions (ppv + default), not just ppv.
    """
    supply = (
        impressions_df
        .groupby(['hour', 'category_id', 'country_id'], sort=True)
        .size()  # Count all rows
        .to_dict()
    )
    
    logger.info(f"Extracted supply for {len(supply)} hour-category-country combinations")
    
    return supply
```

### Price Calculation (PPV Only)

**Key:** Use only PPV impressions for price, not default

```python
def calculate_category_prices(
    impressions_df: pd.DataFrame,
    campaigns: List[Campaign]
) -> Dict[int, float]:
    """
    Calculate price per impression per category.
    
    Formula: SUM(spending) / COUNT(ppv impressions)
    
    Note: Only PPV impressions used for price calculation!
    """
    # Filter to PPV impressions only
    ppv_impressions = impressions_df[
        impressions_df.ppv_label == 'ppv'
    ]
    
    # Group by category
    category_prices = {}
    
    for category_id in ppv_impressions.category_id.unique():
        # Count PPV impressions
        impressions_count = len(
            ppv_impressions[ppv_impressions.category_id == category_id]
        )
        
        # Get campaigns in this category
        category_campaigns = [
            c for c in campaigns
            if c.category_id == category_id
        ]
        
        # Sum spending
        total_spending = sum(c.budget_spent_factual for c in category_campaigns)
        
        # Calculate price
        if impressions_count > 0:
            price = total_spending / impressions_count
        else:
            price = 0.50  # Fallback
        
        category_prices[category_id] = price
    
    return category_prices
```

---

## Aggregation Logic

### User-Level Aggregation

```python
def aggregate_by_user(
    simulation_results: SimulationResults,
    factual_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Aggregate results by user_id.
    
    Shows total across all campaigns per user.
    """
    # Factual aggregation
    factual_user = factual_df.groupby('user_id').agg({
        'campaign_id': 'nunique',  # Number of campaigns
        'hour': 'count',           # Total impressions
    }).rename(columns={
        'campaign_id': 'factual_campaigns',
        'hour': 'factual_impressions'
    })
    
    # Calculate factual spend per user
    for user_id in factual_user.index:
        user_campaigns = [
            c for c in simulation_results.campaigns
            if c.user_id == user_id
        ]
        factual_user.loc[user_id, 'factual_spend'] = sum(
            c.budget_spent_factual for c in user_campaigns
        )
    
    # Simulated aggregation
    simulated_user = {}
    for alloc in simulation_results.allocations:
        for campaign_id, impressions in alloc.allocations.items():
            campaign = simulation_results.get_campaign(campaign_id)
            user_id = campaign.user_id
            
            if user_id not in simulated_user:
                simulated_user[user_id] = {
                    'simulated_impressions': 0,
                    'simulated_spend': 0,
                    'simulated_campaigns': set()
                }
            
            simulated_user[user_id]['simulated_impressions'] += impressions
            simulated_user[user_id]['simulated_spend'] += impressions * alloc.price
            simulated_user[user_id]['simulated_campaigns'].add(campaign_id)
    
    # Merge
    result = factual_user.merge(
        pd.DataFrame(simulated_user).T,
        left_index=True,
        right_index=True,
        how='outer'
    )
    
    # Add variant and country
    result['variant'] = simulation_results.variant
    result['country_id'] = simulation_results.country_id
    
    return result
```

### Ad-Level Aggregation

Similar logic but grouped by `ad_id` instead of `user_id`.

---

## Performance Considerations

### Memory Optimization

**Challenge:** Impression-level data can be 10-100x larger

**Solutions:**
1. **Chunked Loading:** Process large files in chunks
2. **Efficient Dtypes:** Use int8/int16/category where possible
3. **Drop Unused Columns:** After initial processing
4. **Groupby Operations:** Use pandas built-in aggregations

### Execution Time

**Target:** <10 minutes for 1-day simulation

**Optimizations:**
1. **Vectorized Operations:** Use pandas/numpy instead of loops
2. **Pre-computed Lookups:** Cache prices, supply per hour
3. **Early Termination:** Stop allocation when supply=0
4. **Parallel Country Processing:** (Future) Run countries in parallel

---

## Testing Strategy

### Unit Tests
- Campaign time window calculations
- Pressure score calculations
- User cap enforcement logic
- Aggregation logic (user-level, ad-level)

### Integration Tests
- Full simulation for small dataset (10 campaigns, 2 hours)
- Supply conservation validation
- Budget constraint validation
- Variant comparison (default vs cap-2)

### Data Validation Tests
- Schema validation
- Country segmentation correctness
- Price calculation verification

---

## Migration from Lite MVP

### Backward Compatibility

**Breaking Changes:**
- Input CSV format changed (user→campaign, aggregated→impression-level)
- Output file structure changed (20 files instead of 4)
- Cannot reuse Lite MVP data directly

**Mitigation:**
- Provide data transformation scripts
- Document migration guide
- Keep Lite MVP code for reference

### Incremental Rollout

1. **Phase 1:** Validate with 1-day data
2. **Phase 2:** Scale to 7-day data
3. **Phase 3:** Add more variants/countries
4. **Phase 4:** Production pilot (if validated)

---

## Open Questions

1. **Parallel Execution:** Should we run countries in parallel?
   - **Decision:** Start sequential, add parallel if needed

2. **Report Format:** JSON vs CSV for metadata?
   - **Decision:** Stick with CSV for consistency

3. **Logging Detail:** How verbose should simulation logs be?
   - **Decision:** INFO level for progress, DEBUG for details

---

## References

- **Proposal:** `proposal.md`
- **Glossary:** `GLOSSARY.md`
- **Spec:** `specs/campaign-allocation-simulation/spec.md`
- **Previous Design:** `../add-auction-allocation-simulation/design.md`

---

**Status:** Draft  
**Date:** 2026-01-13
