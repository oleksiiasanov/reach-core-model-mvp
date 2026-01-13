# Glossary: Campaign-Level Auction Simulation

**Change ID:** `upgrade-to-campaign-level-auction`  
**Date:** 2026-01-13

---

## New Terms (This Proposal)

### Campaign
A single ad promotion run with dedicated budget over 24-hour window. Identified by unique `campaign_id`. Multiple campaigns can exist for same ad (restarts).

### Campaign ID (campaign_id)
Unique identifier for each campaign run. Different from `ad_id` as same ad can have multiple campaigns.

### Campaign Window
24-hour period from campaign start to predicted end. Calculated as: `start_time = end_day - 24 hours`.

### Country Segmentation
Splitting simulation by `country_id` for independent allocation. Each country has separate supply, campaigns, and results.

### Variant
Simulation configuration variant. Currently: "default" (no caps) and "cap-2" (max 2 campaigns per user).

### User Cap
Maximum number of active campaigns allowed per user simultaneously. Cap-2 variant limits to 2 campaigns.

### Dynamic PPV
PPV status that changes over time. Campaigns start as paid (`ppv_label='ppv'`), become free (`ppv_label='default'`) when budget exhausted.

### Default Campaign
Campaign with `budget_planned = $0`. Always free, treated as PPV with zero budget in auction (pressure=0).

### Impression-Level Data
Dataset where each row represents single impression (not aggregated). Required for campaign-level simulation.

### Supply (All Impressions)
Total impressions available per (hour, country, category). Includes BOTH ppv AND default impressions.

### Active Campaign
Campaign where `start_time <= current_hour < end_time`. Only active campaigns compete in auction for given hour.

### Pressure Score
Auction ranking metric: `pressure = remaining_budget / max(remaining_hours, 1.0)`. Higher = more urgent.

### Campaign Restart
Starting same ad campaign again (new campaign_id). Results in multiple campaigns for single ad_id.

### Dual Aggregation
Two aggregation levels for reports: user-level (`comparison_per_user.csv`) and ad-level (`comparison_per_ad.csv`).

---

## Updated Terms (From Lite MVP)

### Allocation Unit
**Was:** `user_id`  
**Now:** `campaign_id`

### Budget Tracking
**Was:** Per user per day  
**Now:** Per campaign per 24-hour window

### Time Bucket
**Was:** Fixed hourly (00:00, 01:00, ...)  
**Now:** Any hour, campaigns filtered by active window

### PPV Label
**Was:** Static flag  
**Now:** Dynamic per impression ('ppv' or 'default')

---

## Formulas

### Campaign Start Time
```
start_time = end_day - 24 hours
```

### Pressure Score
```
if budget_planned > 0:
    pressure = (budget_planned - spent_to_date) / max(remaining_hours, 1.0)
else:
    pressure = 0.0  # Default/free campaign
```

### Price Per Impression (Per Category)
```
price = SUM(campaign_spending) / COUNT(ppv_impressions)
```
Note: Only PPV impressions used (not default)

### Active Campaign Check
```
is_active = (start_time <= current_hour < end_time)
```

---

## Cross-References

- **Lite MVP Glossary:** `../add-auction-allocation-simulation/GLOSSARY.md`
- **Proposal:** `proposal.md`
- **Design:** `design.md`
