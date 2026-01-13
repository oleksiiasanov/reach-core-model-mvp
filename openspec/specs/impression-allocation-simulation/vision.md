# Vision: Lite MVP Simulator - Auction-Based Paid Impressions Allocation

## Purpose

Validate whether replacing the current paid impressions allocation algorithm with an auction-based, budget-driven model improves value delivery for ad placers in our classifieds marketplace.

## The Problem

The current "paid-first" allocation in the category feed may not optimally distribute paid impressions based on ad placer budget pacing needs. We need evidence-based validation before considering any production changes.

## The Solution

Build an offline simulator that:
1. Takes historical paid impressions supply per category per time bucket (fixed)
2. Redistributes that same supply using auction-based allocation with budget pacing
3. Compares factual vs simulated allocation per user (ad placer)
4. Validates hypothesis: auction+pacing improves budget utilization and value delivery

## Scope (MVP)

**IN SCOPE:**
- Category feed only (leaf categories in the category tree)
- Paid impressions redistribution (supply conservation)
- User-level allocation (user_id of ad placer, matching Reach Profile behavior)
- Simplified budget pacing: `remaining_budget / remaining_time_pressure`
- Fixed price per impression (category average from factual data)
- Deterministic simulation (same inputs → same outputs)

**OUT OF SCOPE:**
- Production implementation
- Organic ranking simulation
- Feed ranking simulation
- User behavior changes
- Other feed types (only category feed)
- Second-price auction mechanisms
- Seller caps or constraints
- Ad-level allocation (ad_id)
- Dynamic pricing
- Relevance modeling

## Success Criteria

The simulator is successful if it:
1. **Produces deterministic results** (repeatable)
2. **Conserves supply** (`paid_impressions_sim == paid_impressions_fact` per bucket)
3. **Respects budget constraints** (no overspending)
4. **Generates comparison tables** (fact vs sim per user)

The hypothesis is validated if:
1. **Budget utilization improves** ≥5% overall
2. **Majority benefit**: ≥60% of ad placers show improved value delivery
3. **Statistical significance**: p < 0.05
4. **No major degradation**: <10% of ad placers lose >20% impressions

## Key Principles

1. **Simulation-only**: No production risk, offline validation
2. **Fair comparison**: Same supply, different allocation
3. **Simplicity**: Minimal complexity for initial validation
4. **Evidence-based**: Real historical data, measurable outcomes
5. **Transparency**: Clear inputs, outputs, and algorithm steps

## Stakeholders

- **Product Team**: Business validation of auction hypothesis
- **Data Science**: Analysis of results and statistical validation
- **Engineering**: Implementation and technical validation
- **Ad Placers (indirect)**: Potential beneficiaries of improved allocation

## Timeline Expectations

This is a Lite MVP simulator designed for rapid validation:
- **Implementation**: Minimal complexity, focused on core allocation logic
- **Validation**: Single day of historical data (yesterday)
- **Analysis**: Quick turnaround on hypothesis validation
- **Decision**: Go/no-go on further investigation or production pilot

## Next Steps After Validation

**If hypothesis validated:**
- Deeper analysis with longer historical periods
- Production pilot design
- A/B test planning

**If hypothesis rejected:**
- Analyze why auction+pacing didn't improve outcomes
- Explore alternative allocation approaches
- Maintain current allocation algorithm

