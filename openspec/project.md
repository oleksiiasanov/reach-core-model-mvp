# Project Context

## Purpose
[Describe your project's purpose and goals]

## Tech Stack
- [List your primary technologies]
- [e.g., TypeScript, React, Node.js]

## Project Conventions

### Code Style
[Describe your code style preferences, formatting rules, and naming conventions]

### Architecture Patterns
[Document your architectural decisions and patterns]

### Testing Strategy
[Explain your testing approach and requirements]

### Git Workflow
[Describe your branching strategy and commit conventions]

## Domain Context

### Platform Overview
This is a classifieds marketplace platform where users can place and view classified ads across various categories (transport, clothes, job search, job proposals, transfers, services, etc.).

### Glossary

#### Platform Terms

**Ad Placer / Seller**
: User who creates and publishes classified ads on the platform. May have multiple ads active simultaneously.

**Ad Viewer / Buyer**
: User who browses and views classified ads in feeds to discover listings.

**Category**
: Hierarchical tree structure used to classify and organize ads. Sellers publish ads at leaf nodes (lowest level) of the tree. Buyers select a category from the tree to view a category feed of relevant listings. Example tree: Transport → Used Cars → BMW (leaf node where ads are published).

**Category Feed (MVP Feed)**
: A feed displaying classified ads from a selected leaf category in the category tree. Generated when buyer selects a specific leaf category (e.g., "BMW" under Transport → Used Cars) from category dropdown. Uses "paid-first" delivery model where paid impressions are shown before organic impressions. Each feed type in the platform may have different formation logic; category feed is one specific feed type.

**Feed**
: Stream of classified ads displayed to users. Different feed types may have different formation logic and ranking algorithms.

#### Paid Delivery Terms

**PPV (Pay Per View)**
: Billing model where ad placers pay for each impression their ad receives. An ad with PPV flag enabled is eligible for paid delivery.

**PPV Flag**
: Boolean indicator determining whether an ad is eligible for paid delivery (impression billing). Controlled by Reach Profile feature.

**Reach Profile**
: Feature that enables X ads per hour per user (ad placer) to have the PPV flag. Acts as a rotation mechanism allowing multiple ads from the same user to be PPV-eligible over time, but limits how many can be paid-eligible simultaneously. Effectively makes paid eligibility user-level rather than ad-level.

**Paid Impressions Supply (Factual)**
: Total number of paid impressions delivered in a given time period, extracted from historical factual data. In simulations, this supply is fixed per category per time bucket to ensure fair comparison.

**Organic Impression**
: Ad impression delivered without charge, typically after paid delivery obligations are fulfilled (in category feed's "paid-first" model).

#### Allocation Terms

**Allocation Unit (User-Level)**
: The granularity at which impressions are allocated. In this platform, allocation is at user_id level (the ad placer), not individual ad_id level, matching how Reach Profile controls PPV eligibility.

**User ID (user_id)**
: Identifier of the ad placer (seller). Allocation unit for impression distribution.

**Ad ID (ad_id)**
: Identifier of individual classified listing. Multiple ads may belong to one user_id.

#### Pricing Terms

**Price Per Impression**
: Cost charged to ad placer for one impression of their ad. In simulations, derived as average: `price_per_impression_category = factual_spend_category / factual_paid_impressions_category`

**Fixed Price (Simulation)**
: Pricing approach where the same price per impression is used throughout simulation, calculated as category average from factual data. Does not vary by user, time, or individual ad.

#### Time Terms

**Time Bucket**
: Discrete time period used for aggregating impressions and controlling supply (e.g., hourly, daily). Paid impressions supply is fixed per category per time bucket in simulations.

#### Budget Terms

**Budget Planned**
: Total budget amount allocated by ad placer for paid impressions over a campaign period.

**Budget Spent**
: Actual amount spent on paid impressions to date.

**Remaining Budget**
: Budget still available for allocation: `remaining_budget = budget_planned - budget_spent`

#### Auction/Pacing Terms

**Pressure-Based Ranking**
: Allocation priority calculation based on budget pacing pressure. Formula: `pressure = remaining_budget / remaining_time_pressure`. Higher pressure = higher priority for impression allocation.

**Remaining Time Pressure**
: Time-based component of pacing pressure calculation, representing urgency to spend remaining budget before campaign end.

**Pacing Tolerance**
: Acceptable variance in spend rate from ideal linear pacing. Defines how aggressively the system tries to maintain even spend distribution over time.

## Important Constraints
[List any technical, business, or regulatory constraints]

## External Dependencies
[Document key external services, APIs, or systems]
