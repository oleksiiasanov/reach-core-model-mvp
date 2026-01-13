## ADDED Requirements

### Requirement: Historical Data Ingestion
The system SHALL ingest aggregated paid impressions data per category over time from historical sources.

#### Scenario: Successful data ingestion
- **WHEN** historical paid impressions data is provided
- **THEN** the system ingests and validates the data
- **AND** the system transforms the data into simulation input format
- **AND** the system reports any data quality issues

#### Scenario: Data validation failure
- **WHEN** historical data is missing required fields or has quality issues
- **THEN** the system reports validation errors
- **AND** the system does not proceed with simulation

### Requirement: Factual Baseline Processing
The system SHALL process historical factual allocation data to establish a baseline for comparison and extract fixed supply.

#### Scenario: Baseline calculation
- **WHEN** historical paid impressions data is processed
- **THEN** the system aggregates impressions at user level (user_id) per category and time bucket
- **AND** the system calculates baseline metrics (impressions, spend, budget utilization)
- **AND** the system treats PPV and Reach Profile as PPV-equivalent flag
- **AND** the system extracts fixed supply of paid impressions per category and time bucket

#### Scenario: User-level aggregation
- **WHEN** processing impressions for a user
- **THEN** the system groups all impressions by user_id (not ad_id) and category
- **AND** the system includes PPV flag status (PPV or Reach Profile treated as PPV-equivalent)

#### Scenario: Fixed supply extraction
- **WHEN** processing historical data
- **THEN** the system extracts total paid impressions per category and time bucket
- **AND** the system stores this supply as fixed for simulation
- **AND** the system ensures total volume remains unchanged during simulation

### Requirement: Auction-Based Allocation Simulation
The system SHALL simulate auction-based, budget-driven allocation of paid impressions for category feed using simplified budget pacing.

#### Scenario: Successful auction allocation
- **WHEN** simulating allocation for a time period
- **THEN** the system allocates impressions at user_id level (not ad_id) based on budget pacing: `remaining_budget / remaining_time_pressure`
- **AND** the system enforces budget constraints
- **AND** the system uses fixed price per impression (factual average)
- **AND** the system only simulates category feed impressions
- **AND** the system uses fixed supply per category and time bucket from factual data
- **AND** the system redistributes impressions only (total volume unchanged)
- **AND** the system does not use second-price auction mechanism

#### Scenario: Budget pacing calculation
- **WHEN** calculating allocation priority for an advertiser
- **THEN** the system uses formula: `remaining_budget / remaining_time_pressure`
- **AND** the system updates remaining_budget after each allocation
- **AND** the system updates remaining_time_pressure based on time bucket progression

#### Scenario: Budget constraint enforcement
- **WHEN** an advertiser's budget is exhausted
- **THEN** the system stops allocating impressions to that advertiser
- **AND** the system continues allocation for other advertisers with remaining budget

#### Scenario: User-level allocation
- **WHEN** allocating impressions in simulation
- **THEN** the system allocates at user_id level (not ad_id)
- **AND** the system treats PPV and Reach Profile as PPV-equivalent at user level
- **AND** the system respects category feed constraints only
- **AND** the system does not simulate organic ranking or feed ranking

#### Scenario: Volume preservation
- **WHEN** redistributing impressions in simulation
- **THEN** the total number of impressions allocated equals the factual total
- **AND** the system redistributes impressions across users/advertisers only
- **AND** the system does not change total supply per category and time bucket

### Requirement: Comparison Table Generation
The system SHALL generate comparison tables showing factual vs simulated allocation per user.

#### Scenario: Per-user comparison table
- **WHEN** both factual and simulated allocations are complete
- **THEN** the system generates a comparison table with columns:
  - User ID
  - Category
  - Factual impressions
  - Simulated impressions
  - Delta (simulated - factual)
  - Factual spend
  - Simulated spend
  - Budget utilization (factual vs simulated)

#### Scenario: Summary statistics
- **WHEN** comparison tables are generated
- **THEN** the system calculates summary statistics across all users
- **AND** the system includes aggregate metrics (total impressions, total spend, average utilization)

### Requirement: Fixed Pricing Model
The system SHALL use a fixed price per impression based on factual average from historical data.

#### Scenario: Price calculation
- **WHEN** calculating price per impression for simulation
- **THEN** the system uses the factual average price from historical data
- **AND** the system applies the same price to all simulated impressions

### Requirement: Category Feed Only Simulation
The system SHALL only simulate paid impressions for category feed, excluding other feed types, organic ranking, feed ranking, and seller caps.

#### Scenario: Category feed filtering
- **WHEN** processing impressions for simulation
- **THEN** the system only includes category feed impressions
- **AND** the system excludes other feed types
- **AND** the system does not simulate organic ranking
- **AND** the system does not simulate feed ranking
- **AND** the system does not apply seller caps or other advertiser constraints
- **AND** the system does not simulate UI behavior

