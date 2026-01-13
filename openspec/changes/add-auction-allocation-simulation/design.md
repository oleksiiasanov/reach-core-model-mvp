# Design: Auction-Based Allocation Simulation

## Context

This design document describes the technical approach for building an offline simulation system that validates the hypothesis of switching from current paid impressions allocation to an auction-based, budget-driven model for a classifieds marketplace platform.

**Domain**: Classifieds marketplace where:
- One user places classified ads (seller/ad placer)
- Another user sees those ads in category feeds (buyer/viewer)
- Categories include: transport, clothes, job search, job proposals, transfers, services, etc.
- **Important**: Each feed has different formation logic; category feed uses "paid-first" model

The simulation will process historical data from the category feed specifically and compare factual allocation against simulated auction-based allocation.

**Stakeholders**: Product team, Data Science, Engineering
**Constraints**: Simulation-only, no production impact, must use real historical data

## Glossary (Proposal-Specific Terms)

For complete platform glossary, see `openspec/project.md`. Key terms for this proposal:

**Category Feed (MVP Feed)**
: Feed displaying classified ads from a selected leaf category in the hierarchical category tree. Generated when buyer selects a specific leaf category (e.g., "BMW" under Transport → Used Cars) from category dropdown. Uses "paid-first" delivery model (paid impressions before organic). This is the only feed type simulated in this MVP.

**Paid Impressions Supply (Factual, Fixed per Time Bucket)**
: Total number of paid impressions extracted from historical factual data for a given category and time bucket. In simulation, this supply is held constant to ensure fair comparison (same total volume, different distribution). Formula: extracted from factual data per `(category, time_bucket)`.

**PPV (Pay Per View)**
: Billing model where ad placers pay per impression. An ad with PPV flag is eligible for paid delivery.

**Reach Profile (as PPV-flag rotation)**
: Feature enabling X ads per hour per user to have PPV flag. Acts as rotation mechanism: multiple ads from same user can be PPV-eligible over time, but only X simultaneously per hour. Makes paid eligibility effectively user-level.

**PPV Flag**
: Boolean indicator of paid delivery eligibility. Controlled by Reach Profile. When true, ad is eligible for paid impressions (billed).

**Allocation Unit (User-Level)**
: Granularity for impression allocation. This simulation allocates at `user_id` level (ad placer), not `ad_id` level. Matches Reach Profile's user-level PPV control.

**Price Per Impression (Simulation Derivation)**
: Fixed price used in simulation, calculated as category average from factual data:
```
price_per_impression_category = factual_spend_category / factual_paid_impressions_category
```
Applied uniformly within each category throughout simulation. Does not vary by user, time, or ad.

**Time Bucket**
: Discrete time period for aggregating impressions (e.g., 1 hour, 1 day). Supply is fixed per `(category, time_bucket)` in simulation. Defines granularity for pacing calculations.

**Budget Planned**
: Total budget amount allocated by ad placer for paid impressions campaign.

**Budget Spent**
: Cumulative amount spent on paid impressions to current point in time. Updated after each allocation.

**Remaining Budget**
: Budget available for future allocation:
```
remaining_budget = budget_planned - budget_spent
```

**Pressure-Based Ranking**
: Allocation priority calculation for auction simulation. Formula:
```
pressure = remaining_budget / remaining_time_pressure
```
Higher pressure → higher allocation priority. Drives budget pacing behavior.

**Remaining Time Pressure**
: Time component in pacing pressure formula. Represents urgency to spend remaining budget. Increases as campaign end approaches or time remaining decreases.

**Pacing Tolerance**
: Acceptable variance from ideal linear spend pacing. Defines how strictly the system enforces even budget distribution over time. Lower tolerance → more aggressive pacing corrections.

## Goals / Non-Goals

### Goals
- Validate auction-based allocation hypothesis using real historical classifieds data
- Generate actionable comparison metrics (fact vs simulated)
- Process user-level allocation (ad placer user_id) for PPV impressions in category feed
- Use simple, interpretable auction model (budget-driven, fixed pricing)

### Non-Goals
- Production implementation
- Real-time processing
- Organic ranking simulation
- Feed ranking simulation
- UI behavior simulation
- Complex pricing models (dynamic pricing, bid shading, etc.)
- Multi-feed support (only category feed; other feeds have different formation logic)
- Second-price auction mechanisms
- Seller caps or advertiser constraints
- Ad-level allocation (user_id only, not ad_id)
- Dynamic supply modeling (supply fixed from factual data)
- Simulation of other feed types with different logic

## Decisions

### Decision: Offline Batch Simulation
**What**: Process historical data in batch mode, not real-time
**Why**: 
- No production risk
- Can process large historical datasets
- Allows for iterative refinement of simulation logic
- Easier to validate and debug

**Alternatives considered**:
- Real-time simulation: Too risky, requires production integration
- Streaming simulation: Unnecessary complexity for validation use case

### Decision: User-Level Allocation Unit (user_id of ad placer, not ad_id)
**What**: Allocate impressions at user level (user_id of the ad placer/seller), treating PPV and Reach Profile as PPV-equivalent flag
**Why**:
- Matches current allocation granularity in the classifieds marketplace
- Reach Profile enables X ads per hour per user to have PPV flag
- User-level (ad placer) is the natural unit for impression allocation
- Simplifies comparison with factual data
- Reach Profile is treated as PPV-equivalent at user level for allocation purposes

**Alternatives considered**:
- Ad-level (ad_id): Not aligned with current Reach Profile system, adds complexity
- Impression-level: Too granular, computationally expensive
- Campaign-level: Too coarse, loses important detail

### Decision: Fixed Price Per Impression
**What**: Use factual average price per impression for all simulated allocations
**Why**:
- Simplifies initial validation
- Removes pricing model complexity as a variable
- Focuses validation on allocation algorithm, not pricing

**Alternatives considered**:
- Dynamic pricing: Adds complexity, not needed for initial validation
- Bid-based pricing: Requires bid data which may not be available

### Decision: Simplified Budget Pacing Auction Model
**What**: Allocate impressions using simplified budget pacing: `remaining_budget / remaining_time_pressure`, without second-price auction
**Why**:
- Core hypothesis being validated
- Budget constraints are key business requirement
- Simplified model focuses on allocation efficiency, not auction mechanics
- Removes complexity of second-price auction for initial validation

**Alternatives considered**:
- Second-price auction: Adds complexity, not needed for initial validation
- First-come-first-served: Doesn't validate auction hypothesis
- Random allocation: Not useful for validation

### Decision: Fixed Supply from Factual Data
**What**: Paid impressions supply per category and time bucket is extracted from factual data and held fixed during simulation
**Why**:
- Ensures fair comparison (same supply, different allocation)
- Focuses validation on allocation algorithm, not supply dynamics
- Prevents supply-side effects from confounding results

**Alternatives considered**:
- Dynamic supply modeling: Adds complexity, not needed for allocation validation
- Estimated supply: Less accurate, harder to validate

### Decision: Volume Preservation
**What**: Simulation redistributes paid impressions only; total volume must remain unchanged from factual data
**Why**:
- Ensures fair comparison (same total impressions, different distribution)
- Validates allocation efficiency, not volume changes
- Prevents volume effects from confounding allocation results

**Alternatives considered**:
- Variable volume: Would confound allocation vs volume effects

### Decision: Category Feed Only
**What**: Simulate only category feed (e.g., transport, clothes, job search, job proposals, transfers, services), exclude other feed types
**Why**:
- Reduces scope and complexity
- Category feed uses "paid-first" delivery model which is suitable for auction simulation
- Each feed has different formation logic; starting with one feed simplifies validation
- Category feed is primary use case for classifieds browsing
- Can expand to other feeds later if validation is successful

**Alternatives considered**:
- All feeds: Too broad for initial validation; feeds have different logic
- Multiple feeds: Adds complexity without clear benefit; each feed needs separate analysis

## Architecture

### Data Flow
```
Historical Data (Aggregated Paid Impressions)
    ↓
Data Ingestion Pipeline
    ↓
Factual Baseline Processing
    ↓
Auction Simulation Engine
    ↓
Comparison Framework
    ↓
Output: Comparison Tables (per user)
```

### Components

1. **Data Ingestion Module**
   - Reads aggregated paid impressions per category over time
   - Validates data quality and completeness
   - Transforms to simulation input format

2. **Factual Baseline Processor**
   - Processes historical allocation data
   - Aggregates at user level
   - Calculates baseline metrics (impressions, spend, utilization)

3. **Auction Simulation Engine**
   - Implements simplified budget pacing: `remaining_budget / remaining_time_pressure`
   - Allocates impressions per user_id (not ad_id) based on:
     - Advertiser budgets
     - Budget pacing pressure (remaining_budget / remaining_time)
     - Category constraints
     - Fixed supply per category and time bucket (from factual data)
   - Redistributes impressions only (total volume unchanged)
   - Treats Reach Profile as PPV-equivalent at user level
   - Tracks simulated spend and utilization
   - No second-price auction mechanism

4. **Comparison Framework**
   - Generates side-by-side comparison tables
   - Calculates delta metrics (fact vs simulated)
   - Outputs per-user comparison data

### Data Model

**Input Data**:
- Aggregated paid impressions per category and time bucket (factual supply)
- User identifiers (user_id of ad placers/sellers)
- Ad identifiers (ad_id of classified listings)
- PPV flags (PPV + Reach Profile treated as PPV-equivalent)
- Historical pricing data (for average calculation)
- Ad placer budget information
- Time bucket definitions

**Output Data**:
- Per-user comparison table with columns:
  - User ID (ad placer/seller user_id)
  - Category (classifieds category: transport, clothes, job search, etc.)
  - Factual impressions
  - Simulated impressions
  - Delta (simulated - factual)
  - Factual spend
  - Simulated spend
  - Budget utilization (factual vs simulated)

## Risks / Trade-offs

### Risk: Simulation Accuracy
**Risk**: Simulation may not accurately model real auction dynamics
**Mitigation**: 
- Start with simple model, iterate based on results
- Validate against known scenarios
- Document assumptions clearly

### Risk: Data Quality Issues
**Risk**: Historical data may be incomplete or inconsistent
**Mitigation**:
- Implement data validation checks
- Handle missing data gracefully
- Document data quality issues in output

### Risk: Performance at Scale
**Risk**: Processing large historical datasets may be slow
**Mitigation**:
- Use efficient data structures
- Process in batches
- Consider sampling for initial validation

### Risk: Interpretation Complexity
**Risk**: Results may require domain expertise to interpret
**Mitigation**:
- Include clear documentation
- Generate summary statistics
- Provide visualization-ready output format

## Migration Plan

**N/A** - This is simulation-only, no production migration required.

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

## Acceptance Criteria for "Hypothesis Validated"

The hypothesis is considered validated if the simulation demonstrates:

1. **Budget Utilization Improvement**: Simulated allocation achieves ≥5% improvement in overall budget utilization rate compared to factual allocation
2. **Value Distribution Improvement**: At least 60% of advertisers show improved or equal value delivery metrics (e.g., impressions per dollar spent) in simulated vs factual
3. **Statistical Significance**: Differences in key metrics (budget utilization, value distribution) are statistically significant (p < 0.05) across the simulation period
4. **No Degradation**: No more than 10% of advertisers experience >20% reduction in impressions allocated in simulated vs factual

If these criteria are met, the hypothesis is validated and further investigation (e.g., production pilot) may be warranted. If not met, the hypothesis is rejected and current allocation algorithm should be retained or alternative approaches explored.

## Open Questions

1. What time granularity should we use for historical data (hourly, daily)?
2. How should we handle edge cases (e.g., overspending budgets, zero remaining time)?
3. What is the exact formula for `remaining_time_pressure` calculation?

