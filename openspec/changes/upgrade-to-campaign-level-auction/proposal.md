# Change Proposal: Upgrade to Campaign-Level Auction with Multi-Country Multi-Variant Simulation

**Change ID:** `upgrade-to-campaign-level-auction`  
**Date:** 2026-01-13  
**Status:** Draft  
**Type:** Major Enhancement  
**Previous Version:** `add-auction-allocation-simulation` (Lite MVP)

---

## Problem Statement

The current Lite MVP simulator operates at **user-level** with simplified assumptions that don't match production reality:

1. **Allocation Unit Mismatch:** Current simulator allocates at `user_id` level, but production operates at **campaign level** where:
   - Each ad (`ad_id`) can have multiple campaigns with different budgets
   - Same ad can be restarted multiple times per day
   - Each campaign has its own 24-hour budget cycle starting at arbitrary time

2. **Missing Country Segmentation:** Production has different traffic patterns, ads, and competition across countries, but simulator treats all as one pool

3. **Simplified PPV Model:** Current model treats PPV as static user-level flag, but production has **dynamic PPV** where:
   - Campaigns transition from paid (ppv) to free (default) when budget exhausted
   - Free ads compete with paid ads for remaining supply
   - Need to model this transition to validate hypothesis

4. **No User Caps:** Production may implement limits (e.g., max 2 campaigns per user), but current simulator can't test this

5. **Fixed Time Windows:** Current simulator assumes all campaigns start at 00:00, but production campaigns start at arbitrary times throughout the day

**Impact:** Current simulator cannot accurately validate auction algorithm for production deployment.

---

## Hypothesis

**Primary Hypothesis:**  
Campaign-level auction-based allocation with pressure-based pacing will improve value delivery and budget utilization compared to current allocation, even with:
- Campaigns starting at arbitrary times (not fixed 00:00)
- Dynamic PPV→default transitions within same hour
- Country-specific competition dynamics
- Potential user caps (max campaigns per user)

**Sub-Hypotheses:**
1. Auction performs well across different countries with varying traffic patterns
2. User caps (limit 2 campaigns/user) don't significantly degrade overall efficiency
3. Treating default (free) ads as "PPV with $0 budget" provides fair allocation of remaining supply

---

## What Changes

### High-Level Changes

**From (Lite MVP):**
- User-level allocation (`user_id`)
- One budget per user per day
- Fixed hourly buckets (00:00, 01:00, ...)
- Static PPV flag
- Single simulation (no variants)
- Aggregated data (impressions pre-summed)

**To (Campaign-Level):**
- **Campaign-level allocation** (`campaign_id`)
- **Budget per campaign** (24-hour window from start time)
- **Arbitrary start times** (campaigns can start anytime)
- **Dynamic PPV** (paid → free transition when budget exhausted)
- **Multi-country split** (separate simulations per country)
- **Multi-variant** (default + cap-2 per country)
- **Impression-level data** (each row = 1 impression)

---

## Scope

### In Scope

**Core Changes:**
1. **Campaign-Level Tracking**
   - Allocation unit: `campaign_id` (not `user_id`)
   - Track budget per campaign over 24-hour window
   - Calculate start time: `start_time = end_day - 24 hours`
   - Handle multiple campaigns per ad (restarts)

2. **Country Segmentation**
   - Separate simulations for each `country_id`
   - Independent supply per country
   - Independent results per country
   - Currently: countries 12, 13 (2 countries)

3. **Multi-Variant Simulation**
   - **Variant 1 "default":** No user caps (unlimited campaigns per user)
   - **Variant 2 "cap-2":** Maximum 2 active campaigns per user simultaneously
   - Run both variants for each country
   - Total: 2 countries × 2 variants = 4 simulation runs

4. **Dynamic PPV Handling**
   - Default (free) campaigns = PPV campaigns with `budget_planned = $0`
   - All campaigns compete in same auction
   - Paid campaigns ranked by pressure score
   - Free campaigns ranked last (pressure = 0)
   - Supply: ALL impressions (ppv + default), not just ppv

5. **Flexible Time Windows**
   - Campaigns start at arbitrary times (not fixed 00:00)
   - 24-hour duration per campaign
   - Filter active campaigns per hour: `start_time <= hour < end_time`

6. **Dual Aggregation Reports**
   - Report 1: Aggregated by `user_id`
   - Report 2: Aggregated by `ad_id`
   - Both with fact vs sim comparison

7. **Multi-Feed Preparation**
   - Store `feed_id` in data (currently one feed: 6500)
   - Design to scale to ~15 feeds in future
   - One simulation aggregating supply cross-feed

**Data Model Changes:**
- Input: Impression-level data (each row = 1 impression, not aggregated)
- Campaign identification: `campaign_id` (unique per campaign)
- Time precision: Exact start/end times (not just date)
- Country tracking: `country_id` for segmentation

---

### Out of Scope (Future Enhancements)

- **Not in this iteration:**
  - Second-price auction (still first-price)
  - Dynamic pricing (still fixed price per category)
  - Quality score / relevance ranking
  - Cross-feed optimization (treat feeds as one supply pool)
  - Organic impressions simulation
  - Feed-specific allocation strategies
  - Historical pattern-based pacing
  - Real-time bidding simulation

---

## Data Model

### Input Files

#### 1. `factual_paid_impressions.csv` (NEW FORMAT - impression-level)

**Changed from:** Aggregated data (time_bucket, category_id, user_id, paid_impressions, spend)  
**Changed to:** Impression-level data (each row = 1 impression)

```csv
campaign_id,ad_id,user_id,category_id,country_id,feed_id,hour,ppv_label
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
camp_001,77438482,14757958,1572,12,6500,2026-01-12 23:00:00,default
camp_002,79327855,17404877,1361,12,6500,2026-01-12 22:00:00,ppv
```

**Columns:**
- `campaign_id` (string, required): Unique campaign identifier - **NEW**
- `ad_id` (integer, required): Ad identifier
- `user_id` (integer, required): Ad placer user ID
- `category_id` (integer, required): Category identifier
- `country_id` (integer, required): Country identifier - **NEW**
- `feed_id` (integer, required): Feed identifier - **NEW**
- `hour` (datetime, required): Hour when impression received
- `ppv_label` (string, required): 'ppv' (paid) or 'default' (free) - **NEW**

**Key changes:**
- Each row = 1 impression (not aggregated!)
- `campaign_id` identifies specific campaign run
- `ppv_label` shows paid vs free status at impression time
- `country_id` for country segmentation
- `feed_id` for future multi-feed support

#### 2. `campaign_budgets.csv` (RENAMED from ad_placer_budgets.csv)

**Changed from:** User-level budgets  
**Changed to:** Campaign-level budgets with time windows

```csv
campaign_id,ad_id,user_id,operationdate,end_day,price_per_day,spending
camp_001,77438482,14757958,2026-01-12,2026-01-12 16:02:53,1500.0,1500.0
camp_002,79327855,17404877,2026-01-12,2026-01-12 18:30:00,2000.0,2000.0
camp_003,77438482,14757958,2026-01-12,2026-01-12 22:45:00,800.0,660.0
```

**Columns:**
- `campaign_id` (string, required): Unique campaign identifier - **NEW**
- `ad_id` (integer, required): Ad identifier - **NEW**
- `user_id` (integer, required): Ad placer user ID - **NEW**
- `operationdate` (date, required): Operation date
- `end_day` (datetime, required): Predicted campaign end time (24h after start) - **NEW**
- `price_per_day` (float, required): Budget for this campaign
- `spending` (float, required): Actual amount spent

**Derived fields:**
- `start_time = end_day - 24 hours` (calculated in simulator)
- `duration = 24 hours` (fixed)

**Key changes:**
- One row per campaign (not per user)
- `campaign_id` for uniqueness
- `end_day` for precise time window calculation
- Multiple rows for same `ad_id` = restarts

---

### Output Files (per country × variant)

**Total: 4 combinations × 5 files = 20 CSV files**

#### Structure:
```
outputs/
├── country_12_default/
│   ├── comparison_per_user.csv
│   ├── comparison_per_ad.csv
│   ├── supply_conservation.csv
│   ├── aggregate_metrics.csv
│   └── budget_validation.csv
├── country_12_cap2/
│   └── (same 5 files)
├── country_13_default/
│   └── (same 5 files)
└── country_13_cap2/
    └── (same 5 files)
```

#### 1. comparison_per_user.csv (NEW AGGREGATION)

```csv
user_id,country_id,variant,factual_campaigns,simulated_campaigns,factual_impressions,simulated_impressions,delta_impressions,factual_spend,simulated_spend,delta_spend,budget_utilization_factual,budget_utilization_simulated
14757958,12,default,3,3,1200,1500,300,4500.0,5250.0,750.0,0.95,1.05
14757958,12,cap2,3,2,1200,800,-400,4500.0,2800.0,-1700.0,0.95,0.62
```

**Shows:** User-level aggregation across all campaigns

#### 2. comparison_per_ad.csv (NEW!)

```csv
ad_id,user_id,country_id,variant,factual_campaigns,simulated_campaigns,factual_impressions,simulated_impressions,delta_impressions,factual_spend,simulated_spend,delta_spend
77438482,14757958,12,default,2,2,800,1050,250,2500.0,3675.0,1175.0
77438482,14757958,12,cap2,2,1,800,400,-400,2500.0,1400.0,-1100.0
```

**Shows:** Ad-level aggregation (may have multiple campaigns per ad)

#### 3-5. supply_conservation, aggregate_metrics, budget_validation

Similar to Lite MVP but with:
- Country and variant dimensions added
- Campaign-level tracking in budget_validation
- Supply includes both ppv and default impressions

---

## Algorithm Changes

### Auction Algorithm (Campaign-Level)

```python
# For each hour in simulation period:
for hour in time_buckets:
    for country_id in [12, 13]:  # Each country separately
        for category_id in categories:
            
            # 1. Get active campaigns at this hour
            active_campaigns = [
                c for c in all_campaigns
                if c.start_time <= hour < c.end_time  # Active in this hour
                and c.country_id == country_id
                and c.category_id == category_id
            ]
            
            # 2. Calculate pressure for each campaign
            for campaign in active_campaigns:
                if campaign.budget_planned > 0:
                    # Paid campaign
                    remaining_budget = campaign.budget_planned - campaign.spent_to_date
                    remaining_hours = (campaign.end_time - hour).total_seconds() / 3600
                    pressure = remaining_budget / max(remaining_hours, 1.0)
                else:
                    # Free/default campaign (budget exhausted or always free)
                    pressure = 0.0  # Lowest priority
                
                campaign.pressure = pressure
            
            # 3. Rank campaigns: paid by pressure DESC, then free campaigns
            ranked = sorted(
                active_campaigns,
                key=lambda c: (c.pressure, -c.campaign_id),  # Deterministic tie-break
                reverse=True
            )
            
            # 4. Get supply (ALL impressions: ppv + default)
            supply = count_impressions(hour, country_id, category_id)
            
            # 5. Allocate - VARIANT 1: Default (no user caps)
            allocate_default(ranked, supply, price_per_impression)
            
            # 6. Allocate - VARIANT 2: Cap-2 (max 2 campaigns per user)
            allocate_cap2(ranked, supply, price_per_impression, max_per_user=2)
```

### Key Algorithm Features

**1. Pressure Calculation:**
```python
pressure = remaining_budget / max(remaining_hours, 1.0)
```
- Higher pressure = more urgent (less time, more budget)
- Free campaigns: pressure = 0 (always lowest priority)

**2. Active Campaign Filter:**
```python
start_time <= current_hour < end_time
```
- Only campaigns active in this specific hour
- Handles arbitrary start times

**3. User Cap Enforcement (Variant 2):**
```python
user_active_count = {}
for campaign in ranked:
    if user_active_count.get(campaign.user_id, 0) >= 2:
        continue  # Skip: user already has 2 active campaigns
    
    # Allocate...
    if allocated > 0:
        user_active_count[campaign.user_id] += 1
```

**4. Supply = All Impressions:**
- Include both `ppv_label='ppv'` AND `ppv_label='default'`
- Paid campaigns get priority (higher pressure)
- Free campaigns get leftover supply

---

## Acceptance Criteria

### Must Have (Critical)

1. **Campaign-Level Allocation:**
   - ✅ Allocation at `campaign_id` level (not `user_id`)
   - ✅ Each campaign tracked independently with own budget
   - ✅ Multiple campaigns per ad supported (restarts)

2. **Country Segmentation:**
   - ✅ Separate simulations for countries 12 and 13
   - ✅ No cross-country allocation
   - ✅ Results clearly labeled by country

3. **Multi-Variant Execution:**
   - ✅ Both variants run for each country (default + cap-2)
   - ✅ Results comparable between variants
   - ✅ 20 output CSV files generated (4 combinations × 5 files)

4. **Arbitrary Time Windows:**
   - ✅ Campaigns can start at any time (not just 00:00)
   - ✅ Start time calculated: `start_time = end_day - 24h`
   - ✅ Active campaign filtering works correctly per hour

5. **Supply Conservation:**
   - ✅ Total simulated impressions = total factual impressions per (hour, country, category)
   - ✅ Supply includes ALL impressions (ppv + default)
   - ✅ Delta = 0 for all hour-country-category combinations

6. **Budget Constraints:**
   - ✅ No campaign exceeds `price_per_day` budget
   - ✅ Free campaigns (budget=$0) don't incur charges
   - ✅ Budget validation per campaign in output

7. **Dual Aggregation Reports:**
   - ✅ `comparison_per_user.csv` shows user-level results
   - ✅ `comparison_per_ad.csv` shows ad-level results
   - ✅ Both include variant comparison

8. **Deterministic Results:**
   - ✅ Same input → same output (reproducible)
   - ✅ Tie-breaking by campaign_id

### Nice to Have (Lower Priority)

- Visualization of pressure scores over time
- Analysis of PPV→default transition timing
- User cap impact analysis (default vs cap-2 comparison)
- Cross-country comparison summary

---

## Risks & Assumptions

### Risks

1. **Data Volume:** Impression-level data = 10-100x more rows than aggregated
   - **Mitigation:** Efficient pandas operations, potential batching

2. **Complexity:** 4 simulation runs (2 countries × 2 variants) = 4x processing time
   - **Mitigation:** Parallel execution per country (future), optimize core loop

3. **Price Calculation:** `SUM(spending) / COUNT(ppv impressions)` may be unstable with low volumes
   - **Mitigation:** Fallback to default price if division by zero

4. **User Cap Impact:** Cap-2 may significantly reduce efficiency in high-user-concentration categories
   - **Mitigation:** Comparative analysis in reports

### Assumptions

1. **24-Hour Campaigns:** All campaigns run for exactly 24 hours
   - Reality: Users can stop early, but we model planned 24h window

2. **Fixed Category Price:** Price per impression same for all campaigns in category
   - Reality: Could vary by demand, but simplified for MVP

3. **Free Campaigns = $0 Budget:** Default impressions modeled as PPV with budget=$0
   - Allows unified auction logic

4. **No Cross-Feed Optimization:** Treat all feeds as one supply pool
   - Future: May need feed-specific strategies

5. **Country Independence:** No cross-country supply sharing
   - Reality: Platform is country-segmented

6. **Hour Granularity:** Time buckets are full hours (not minutes)
   - Reality: Campaigns start at any minute, but we bucket to hours

---

## Success Criteria

### Hypothesis Validation

**Primary Success:** Auction-based allocation shows ≥5% improvement in at least 3 of 4 metrics compared to factual:
1. Budget utilization (% of planned budget spent)
2. Impressions per dollar (efficiency)
3. % of campaigns reaching >80% budget utilization
4. Gini coefficient (fairness of distribution)

**Per-Country Success:** Both countries show positive results (not just aggregate)

**Variant Comparison:** Cap-2 shows <10% degradation vs default in overall efficiency

### Technical Success

- ✅ All 20 output CSVs generated successfully
- ✅ 100% supply conservation (delta=0 all buckets)
- ✅ 0% budget violations
- ✅ Simulation completes in <10 minutes for 1-day data
- ✅ Deterministic (identical results on re-run)

---

## Migration Path

### Phase 1: This Change (Campaign-Level MVP)
- Implement campaign-level allocation
- Multi-country multi-variant
- Validate with 1-day historical data

### Phase 2: Scale Validation (Future)
- Test with 7-day, 30-day periods
- More countries (if applicable)
- More complex user caps (3, 5, unlimited)

### Phase 3: Multi-Feed (Future)
- Extend to all ~15 feeds
- Cross-feed supply optimization
- Feed-specific strategies

### Phase 4: Production Pilot (Future - if validated)
- A/B test in production
- Limited rollout (single country/category)
- Monitor real user behavior

---

## Non-Goals

- Real-time auction implementation (still offline simulation)
- Multi-feed optimization (treat as single pool)
- Dynamic pricing / bidding
- Quality/relevance scoring
- Organic impression simulation
- User behavior modeling
- Production deployment (validation only)

---

## References

- **Previous Proposal:** `openspec/changes/add-auction-allocation-simulation/` (Lite MVP)
- **Glossary:** `GLOSSARY.md` (this proposal)
- **Design Doc:** `design.md` (this proposal)
- **Spec:** `specs/campaign-allocation-simulation/spec.md`

---

**Status:** Draft - Ready for Review  
**Next Steps:** Review → Approve → Create Tasks → Implement

