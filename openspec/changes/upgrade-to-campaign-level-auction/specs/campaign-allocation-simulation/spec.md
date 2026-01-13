## ADDED Requirements

### Requirement: Campaign-Level Allocation
The system SHALL allocate impressions at campaign level (campaign_id) rather than user level.

#### Scenario: Campaign identification
- **WHEN** processing allocations
- **THEN** system tracks each campaign independently by campaign_id
- **AND** multiple campaigns for same ad_id are handled separately

#### Scenario: Campaign time window
- **WHEN** campaign loaded from budgets data
- **THEN** system calculates start_time = end_day - 24 hours
- **AND** campaign is active only when start_time <= hour < end_time

### Requirement: Country Segmentation
The system SHALL run independent simulations per country_id.

#### Scenario: Country-based splitting
- **WHEN** input data loaded
- **THEN** system splits impressions and campaigns by country_id
- **AND** no cross-country allocation occurs

#### Scenario: Country-specific results
- **WHEN** simulation completes
- **THEN** system generates separate reports per country
- **AND** supply conservation validated per country

### Requirement: Multi-Variant Execution
The system SHALL execute two variants per country: default and cap-2.

#### Scenario: Variant 1 default
- **WHEN** running default variant
- **THEN** no user-level campaign caps enforced
- **AND** all campaigns compete freely

#### Scenario: Variant 2 cap-2
- **WHEN** running cap-2 variant  
- **THEN** maximum 2 active campaigns per user enforced
- **AND** excess campaigns skipped in allocation

### Requirement: Dynamic PPV Handling
The system SHALL treat default (free) campaigns as PPV with budget=$0.

#### Scenario: Free campaign allocation
- **WHEN** campaign has budget_planned = 0
- **THEN** pressure score = 0 (lowest priority)
- **AND** campaign competes for remaining supply after paid

#### Scenario: Supply includes all impressions
- **WHEN** extracting supply
- **THEN** system counts ALL impressions (ppv + default)
- **AND** paid campaigns get priority through pressure ranking

### Requirement: Dual Aggregation Reports
The system SHALL generate reports at both user and ad aggregation levels.

#### Scenario: User-level report
- **WHEN** generating comparison_per_user.csv
- **THEN** system aggregates all campaigns per user_id
- **AND** shows total impressions/spend per user

#### Scenario: Ad-level report
- **WHEN** generating comparison_per_ad.csv
- **THEN** system aggregates all campaigns per ad_id
- **AND** shows total impressions/spend per ad

### Requirement: Impression-Level Data Processing
The system SHALL process impression-level input data (each row = 1 impression).

#### Scenario: Load impression data
- **WHEN** loading factual_paid_impressions.csv
- **THEN** each row represents single impression
- **AND** system validates campaign_id, ppv_label present

## MODIFIED Requirements

### Requirement: Supply Conservation (from Lite MVP)
The system SHALL conserve total supply per (hour, category, country).

**Changed:** Added country dimension, supply includes all impressions

#### Scenario: Supply conservation validation
- **WHEN** simulation completes
- **THEN** simulated impressions = factual impressions per (hour, category, country)
- **AND** delta = 0 for all combinations

### Requirement: Budget Constraints (from Lite MVP)
The system SHALL enforce budget constraints per campaign.

**Changed:** Per campaign instead of per user

#### Scenario: Campaign budget limit
- **WHEN** allocating to campaign
- **THEN** total spend <= campaign.budget_planned
- **AND** no campaign exceeds its 24-hour budget
