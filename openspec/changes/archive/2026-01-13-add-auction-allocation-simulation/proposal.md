# Change: Lite MVP - Auction-based reallocation of paid impressions in category feed (PPV-only)

## Background / Current System

### System Components
- **Users**: Platform users in two roles:
  - **Ad placers/sellers**: Users who create and publish classified ads
  - **Ad viewers/buyers**: Users who browse and view classified ads in feeds
- **Ads**: Classified listings created by users (e.g., items for sale, job postings, service offerings)
- **Categories**: Classifieds categories used to organize ads (e.g., transport, clothes, job search, job proposals, transfers, services)

### Category Feed (MVP Focus)
The category feed displays classified ads organized by category (e.g., browsing "transport" category to see vehicle listings, or "job search" to see job postings). Users browse these feeds to discover relevant ads.

**Important**: Each feed in the system has different formation logic. The category feed specifically uses a "paid-first" delivery model. This MVP focuses exclusively on the category feed; other feed types (which may have different logic) are out of scope.

### Current Paid Delivery Model (Category Feed Specific)
The category feed uses a "paid-first" delivery model:
1. **Paid impressions are delivered first** until the paid plan is fulfilled for each ad placer/advertiser
2. **Organic impressions are delivered second** after paid obligations are met
3. **Billing**: Per impression (ad placers pay for each impression their ad receives)

**Note**: 
- This "paid-first" logic is specific to the category feed, not platform-wide
- Other feeds may have different formation/delivery logic
- In this classifieds marketplace, one user places the ad (seller/advertiser), and another user sees it in the feed (buyer/viewer)

### Reach Profile and PPV Eligibility
- **Reach Profile**: A feature that enables X ads per hour per user to have the PPV (Pay Per View) flag
- **Effective allocation level**: Since Reach Profile controls which ads are PPV-eligible per hour per user, paid eligibility is effectively managed at the **user level** (user_id of the ad placer, not individual ad_id)
- **PPV flag**: Determines whether an ad is eligible for paid delivery to viewers

### Current Allocation Limitations
The current paid allocation algorithm may not optimally:
- Distribute impressions based on ad placer/advertiser budget pacing needs
- Align allocation with advertiser willingness to pay for visibility
- Maximize value delivery across all ad placers
- Achieve efficient spend pacing over time for classified ad promotion

## Why

We need to validate a hypothesis that switching from the current paid impressions allocation algorithm to an auction-based, budget-driven model will improve value delivery for ad placers (advertisers promoting their classified listings). This is a critical business decision that requires evidence-based validation before any production changes.

An auction-based approach with budget pacing could potentially:
- Better align impression allocation with ad placer budget pacing needs
- Improve budget utilization across ad promotion campaigns
- Increase overall value delivery to ad placers (better visibility for their listings)
- Achieve more efficient spend pacing over time

However, we cannot risk production changes without first validating this hypothesis through offline simulation using real historical data.

## What Changes

- **ADDED**: New offline simulation capability for auction-based allocation of paid impressions
- **ADDED**: Data ingestion pipeline for historical paid impressions per category over time
- **ADDED**: Auction allocation algorithm that simulates budget-driven, per-impression bidding
- **ADDED**: Comparison framework that generates fact vs simulated comparison tables per user
- **ADDED**: User-level allocation logic treating PPV and Reach Profile as PPV flag
- **ADDED**: Fixed pricing model using factual average price per impression

**Scope Limitations (Non-Goals)**:
- This is **simulation-only** - no production code changes
- Only simulates category feed (not other feeds)
- Only simulates paid impressions (not organic ranking or UI behavior)
- No real-time or production integration

## Impact

- **Affected specs**: New capability `impression-allocation-simulation`
- **Affected code**: New simulation module (to be implemented)
- **Data sources**: Historical paid impressions data (aggregated per category over time)
- **Output**: Comparison tables showing factual vs simulated allocation per user

## Hypothesis

Replacing current paid allocation with auction-based allocation using budget pacing will improve value delivery and spend pacing for advertisers.

**Specifically**:
- Auction-based allocation with budget pacing (`remaining_budget / remaining_time_pressure`) will achieve better budget utilization rates than the current "paid-first" allocation
- Redistributing the same paid impression supply using auction+pacing will improve value delivery metrics (impressions per dollar, budget utilization) for a majority of advertisers
- Budget pacing will lead to more efficient spend distribution over time compared to current allocation

**Key Constraints (MVP)**:
- Allocation unit is `user_id` (not `ad_id`) - matches Reach Profile's user-level PPV eligibility
- Paid impressions supply per category and time bucket is fixed from factual data
- Simulation redistributes paid impressions only; total volume remains unchanged (supply conservation)
- Budget pacing uses simplified logic: `remaining_budget / remaining_time_pressure`
- No second-price auction mechanism
- Reach Profile is treated as PPV-equivalent at user level
- No organic simulation, no feed ranking simulation, no seller caps

## Scope (MVP)

### What This MVP Simulates
1. **Use factual aggregated paid impressions supply** per category per time bucket from yesterday
2. **Redistribute that fixed supply** among advertisers using auction+pacing logic
3. **User-level allocation** (user_id) matching Reach Profile's PPV eligibility model
4. **Budget pacing** using simplified formula: `remaining_budget / remaining_time_pressure`
5. **Fixed pricing** per impression (derived from factual data)

### What This MVP Does NOT Simulate
- **No organic ranking simulation**: Organic impressions are not modeled
- **No user behavior simulation**: User engagement, clicks, or behavior changes are not modeled
- **No feed ranking simulation**: Feed ordering or ranking algorithms are not modeled
- **No seller caps**: Advertiser-level caps or constraints are not modeled
- **No relevance modeling**: Ad relevance or targeting quality is not modeled
- **No multi-feed simulation**: Only category feed is simulated (other feeds have different formation logic and are out of scope)

## Validation Approach

- Use yesterday's factual data as baseline
- Extract fixed supply of paid impressions per category and time bucket from factual data
- Simulate the same time period using auction-based allocation, redistributing the same total volume
- Ensure supply conservation: `paid_impressions_sim == paid_impressions_fact` per bucket
- Compare key metrics: impressions allocated, budget utilization, value distribution
- Generate per-user comparison tables for detailed analysis

## What This Simulation CAN Prove

- Whether budget-driven allocation improves budget utilization compared to current algorithm
- Whether auction-based redistribution of fixed impression supply changes advertiser value distribution
- Whether simplified budget pacing (`remaining_budget / remaining_time_pressure`) achieves better allocation than current method
- Whether user-level allocation (user_id) with PPV-equivalent Reach Profile treatment improves outcomes
- Relative performance differences between factual and simulated allocation at user level

## What This Simulation CANNOT Prove

- Whether auction-based allocation works in production (no real-time dynamics, no user behavior changes)
- Whether second-price auction would perform better (not simulated)
- Whether organic ranking or feed ranking changes would affect outcomes (not simulated)
- Whether seller caps or other constraints would impact results (not simulated)
- Whether ad-level allocation (ad_id) would perform differently (allocation is user-level only)
- Whether dynamic pricing would improve outcomes (uses fixed average price)
- Whether supply changes would affect results (supply is fixed from factual data)
- Long-term advertiser behavior changes or market dynamics

## Data Model Requirements

### Inputs Needed
1. **Factual paid impressions data**
   - Aggregated paid impressions per category per time bucket (yesterday's data)
   - Timestamp/time bucket identifiers
   
2. **User and ad data**
   - User IDs (user_id of ad placers)
   - Ad IDs (individual classified ads)
   - PPV flags (PPV + Reach Profile treated as PPV-equivalent)
   - Factual user-ad-category impressions (which user's ads got impressions in which categories)
   
3. **Ad placer budget data**
   - Ad placer IDs (user_id of advertisers)
   - Budget amounts per ad placer
   - Spend to date (for remaining budget calculation)
   
4. **Pricing data**
   - Factual spend per category
   - Factual paid impressions per category
   - Derived: average price per impression per category = `factual_spend / factual_paid_impressions`

5. **Time bucket configuration**
   - Time bucket duration (e.g., hourly, daily)
   - Total simulation period duration

### Outputs Needed
1. **Per-user comparison table**
   - User ID (user_id)
   - Category
   - Factual impressions
   - Simulated impressions
   - Delta (simulated - factual)
   - Factual spend
   - Simulated spend
   - Budget utilization (factual vs simulated)

2. **Aggregate metrics**
   - Total impressions (factual vs simulated) - should be equal
   - Total spend (factual vs simulated)
   - Overall budget utilization rate (factual vs simulated)
   - Advertiser-level metrics (impressions, spend, utilization)

3. **Supply conservation validation**
   - Per category per time bucket: `paid_impressions_sim == paid_impressions_fact`
   - Total volume check: `sum(paid_impressions_sim) == sum(paid_impressions_fact)`

## Acceptance Criteria

The simulation must satisfy the following technical acceptance criteria:

1. **Deterministic Results**
   - Running the simulation multiple times with the same input produces identical output
   - No randomness or non-deterministic behavior in allocation algorithm

2. **Supply Conservation**
   - For each category and time bucket: `paid_impressions_sim == paid_impressions_fact`
   - Total paid impressions simulated equals total paid impressions factual
   - No impressions are created or destroyed, only redistributed

3. **Budget Constraints**
   - No advertiser exceeds their allocated budget in simulation
   - Simulated spend per advertiser ≤ advertiser budget
   - Budget pacing respects `remaining_budget / remaining_time_pressure` logic

4. **Comparison Table per User**
   - Every user_id in factual data appears in comparison table
   - Fact vs sim columns populated for all users
   - Delta calculation: `delta = simulated - factual`

### Hypothesis Validation Criteria

The hypothesis is considered validated if the simulation demonstrates:

1. **Budget Utilization Improvement**: Simulated allocation achieves ≥5% improvement in overall budget utilization rate compared to factual allocation
2. **Value Distribution Improvement**: At least 60% of advertisers show improved or equal value delivery metrics (e.g., impressions per dollar spent) in simulated vs factual
3. **Statistical Significance**: Differences in key metrics (budget utilization, value distribution) are statistically significant (p < 0.05) across the simulation period
4. **No Degradation**: No more than 10% of advertisers experience >20% reduction in impressions allocated in simulated vs factual

If these criteria are met, the hypothesis is validated and further investigation (e.g., production pilot) may be warranted. If not met, the hypothesis is rejected and current allocation algorithm should be retained or alternative approaches explored.

## Risks & Assumptions

### Risks
- **Data Quality**: Historical data may be incomplete or inconsistent
- **Simulation Accuracy**: The simulation may not accurately model real-world auction dynamics or user behavior changes
- **Scope Creep**: Risk of expanding beyond category feed or paid impressions (organic, multi-feed, relevance)
- **Performance**: Large-scale historical data processing may require optimization
- **Interpretation**: Results may be ambiguous or require domain expertise to interpret correctly
- **Limited Scope**: Simulation excludes organic, feed ranking, and user behavior, which may affect production outcomes

### Assumptions
1. **Fixed price per impression**: Use average price per category derived from factual data
   - Formula: `price_per_impression_category = factual_spend_category / factual_paid_impressions_category`
   - Applied uniformly within each category
   - Does not vary by user, time, or advertiser

2. **Supply is fixed**: Paid impression supply per category per time bucket is taken from factual data and held constant
   - No supply-side dynamics modeled
   - User availability and engagement assumed constant

3. **User-level allocation**: Allocation at user_id level matches Reach Profile's PPV eligibility model
   - Reach Profile enables X ads per hour with PPV flag
   - Simulation treats this as user-level paid eligibility

4. **No organic interaction**: Organic impressions do not affect paid allocation
   - "Paid-first" model means paid and organic are separate
   - Simulation only redistributes paid impressions

5. **Simplified budget pacing**: `remaining_budget / remaining_time_pressure` is sufficient proxy for real-world pacing needs
   - No complex pacing strategies (dayparting, seasonal adjustments)
   - Linear time pressure assumption

6. **Historical behavior repeats**: Yesterday's data is representative of typical system behavior
   - No major events or anomalies in factual data
   - Patterns are stable enough for validation

## Non-Goals

- Production implementation of auction-based allocation
- Simulation of organic ranking algorithms
- Feed ranking simulation
- UI behavior simulation
- Real-time auction processing
- Multi-feed simulation (only category feed; other feeds have different formation logic)
- Complex pricing models (using fixed average price only)
- Second-price auction mechanisms
- Seller caps or other advertiser constraints
- Ad-level allocation (allocation is user-level only, not ad_id)
- Dynamic supply modeling (supply is fixed from factual data)
- Other feed types beyond category feed (each has its own logic)

