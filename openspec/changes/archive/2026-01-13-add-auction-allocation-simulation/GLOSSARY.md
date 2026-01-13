# Glossary: Auction-Based Allocation Simulation

This glossary defines key terms used in the auction-based allocation simulation proposal. These definitions are also maintained in `openspec/project.md` (platform-wide terms) and `design.md` (proposal-specific terms).

## Platform Terms

### Ad Placer / Seller
User who creates and publishes classified ads on the platform. May have multiple ads active simultaneously.

### Ad Viewer / Buyer
User who browses and views classified ads in feeds to discover listings.

### Category
Hierarchical tree structure used to classify and organize ads. Sellers publish ads at leaf nodes (lowest level) of the tree. Buyers select a category from the tree to view a category feed of relevant listings.

**Example tree structure**:
```
- Transport
  - Used Cars
    - BMW (leaf - ads published here)
    - AUDI (leaf - ads published here)
  - Motorcycles
    - Kawasaki (leaf - ads published here)
    - Harley Davidson (leaf - ads published here)
- Clothes
  - ...
- Job Search
  - ...
```

When a buyer selects "BMW" from the category dropdown, the system generates a category feed showing ads published in that leaf category.

### Category Feed (MVP Feed)
A feed displaying classified ads from a selected leaf category in the category tree. Generated when a buyer selects a specific leaf category (e.g., "BMW" under Transport → Used Cars) from the category dropdown. Uses "paid-first" delivery model where paid impressions are shown before organic impressions. Each feed type in the platform may have different formation logic; category feed is one specific feed type.

**Formation**: When buyer selects leaf category → system forms category feed from ads published in that leaf node.

### Feed
Stream of classified ads displayed to users. Different feed types may have different formation logic and ranking algorithms.

## Paid Delivery Terms

### PPV (Pay Per View)
Billing model where ad placers pay for each impression their ad receives. An ad with PPV flag enabled is eligible for paid delivery.

### PPV Flag
Boolean indicator determining whether an ad is eligible for paid delivery (impression billing). Controlled by Reach Profile feature.

### Reach Profile (as PPV-flag rotation)
Feature that enables X ads per hour per user (ad placer) to have the PPV flag. Acts as a rotation mechanism allowing multiple ads from the same user to be PPV-eligible over time, but limits how many can be paid-eligible simultaneously. Effectively makes paid eligibility user-level rather than ad-level.

### Paid Impressions Supply (Factual, Fixed per Time Bucket)
Total number of paid impressions delivered in a given time period, extracted from historical factual data. In simulations, this supply is fixed per category per time bucket to ensure fair comparison (same total volume, different distribution).

**Formula**: Extracted from factual data per `(category, time_bucket)`

### Organic Impression
Ad impression delivered without charge, typically after paid delivery obligations are fulfilled (in category feed's "paid-first" model).

## Allocation Terms

### Allocation Unit (User-Level)
The granularity at which impressions are allocated. In this platform, allocation is at `user_id` level (the ad placer), not individual `ad_id` level, matching how Reach Profile controls PPV eligibility.

### User ID (user_id)
Identifier of the ad placer (seller). Allocation unit for impression distribution.

### Ad ID (ad_id)
Identifier of individual classified listing. Multiple ads may belong to one user_id.

## Pricing Terms

### Price Per Impression (Simulation Derivation)
Cost charged to ad placer for one impression of their ad. In simulations, derived as average:

**Formula**: `price_per_impression_category = factual_spend_category / factual_paid_impressions_category`

Applied uniformly within each category throughout simulation. Does not vary by user, time, or individual ad.

### Fixed Price (Simulation)
Pricing approach where the same price per impression is used throughout simulation, calculated as category average from factual data. Does not vary by user, time, or individual ad.

## Time Terms

### Time Bucket
Discrete time period used for aggregating impressions and controlling supply (e.g., hourly, daily). Paid impressions supply is fixed per category per time bucket in simulations.

## Budget Terms

### Budget Planned
Total budget amount allocated by ad placer for paid impressions over a campaign period.

### Budget Spent
Actual amount spent on paid impressions to date.

### Remaining Budget
Budget still available for allocation:

**Formula**: `remaining_budget = budget_planned - budget_spent`

## Auction/Pacing Terms

### Pressure-Based Ranking
Allocation priority calculation based on budget pacing pressure.

**Formula**: `pressure = remaining_budget / remaining_time_pressure`

Higher pressure = higher priority for impression allocation.

### Remaining Time Pressure
Time-based component of pacing pressure calculation, representing urgency to spend remaining budget before campaign end. Increases as campaign end approaches or time remaining decreases.

### Pacing Tolerance
Acceptable variance in spend rate from ideal linear pacing. Defines how aggressively the system tries to maintain even spend distribution over time. Lower tolerance = more aggressive pacing corrections.

---

## Cross-References

- **Platform-wide definitions**: See `openspec/project.md` → Domain Context → Glossary
- **Proposal-specific context**: See `design.md` → Glossary
- **Term usage in proposal**: See `proposal.md` (28+ term references)
- **Term usage in specs**: See `specs/impression-allocation-simulation/spec.md`

## Consistency Check

✅ All terms defined consistently across:
- `openspec/project.md` (platform level)
- `openspec/changes/add-auction-allocation-simulation/design.md` (proposal level)
- `openspec/changes/add-auction-allocation-simulation/GLOSSARY.md` (reference document)

✅ Proposal uses these terms consistently throughout
✅ OpenSpec validation: PASSED

