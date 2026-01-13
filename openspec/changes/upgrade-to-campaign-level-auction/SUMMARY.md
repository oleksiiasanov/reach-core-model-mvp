# OpenSpec Change Proposal Summary: Campaign-Level Auction

**Change ID:** `upgrade-to-campaign-level-auction`  
**Date Created:** 2026-01-13  
**Status:** ✅ Draft Complete - Ready for Review  
**Type:** Major Enhancement (v2.0 of simulator)

---

## 🎯 What Was Created

### Core Documentation (4 files)

1. **proposal.md** (502 lines)
   - Problem statement with 5 key issues
   - Hypothesis for campaign-level validation
   - Complete scope definition
   - Data model with CSV schemas
   - Algorithm changes
   - 8 critical acceptance criteria
   - Success metrics

2. **design.md** (594 lines)
   - System architecture & data flow
   - 4 new core components (CampaignTracker, CountrySplitter, VariantExecutor, CapEnforcer)
   - Detailed implementation logic
   - Performance optimizations
   - Testing strategy
   - Migration path

3. **GLOSSARY.md** (97 lines)
   - 15 new terms defined
   - 4 updated terms from Lite MVP
   - Key formulas with examples
   - Cross-references

4. **specs/campaign-allocation-simulation/spec.md** (85 lines)
   - 6 ADDED requirements
   - 2 MODIFIED requirements
   - 14 scenarios total
   - Formal OpenSpec format

### Implementation Plan

5. **tasks.md** (186 lines)
   - 15 atomic implementation tasks
   - 6 phases (Data Model → Testing)
   - Dependency graph
   - 16-22 day estimate
   - Success criteria

---

## 📊 Key Changes Summary

### From Lite MVP → Campaign-Level v2

| Aspect | Lite MVP | Campaign-Level v2 |
|--------|----------|-------------------|
| **Allocation Unit** | `user_id` | `campaign_id` |
| **Data Granularity** | Aggregated | Impression-level |
| **Time Windows** | Fixed (00:00) | Arbitrary start times |
| **Countries** | Combined | Separate (12, 13) |
| **Variants** | 1 (default) | 2 per country (default, cap-2) |
| **PPV Handling** | Static flag | Dynamic (ppv→default) |
| **Supply** | PPV only | ALL (ppv + default) |
| **Reports** | 4 files | 20 files |
| **Aggregation** | User-level only | Dual (user + ad) |

---

## 🏗️ Technical Architecture

### New Components

1. **CampaignTracker** - Manages campaign lifecycle & time windows
2. **CountrySplitter** - Segments data by country_id
3. **VariantExecutor** - Runs multiple simulation variants
4. **CapEnforcer** - Enforces user-level campaign caps

### Data Flow

```
CSV Input (impression-level)
  ↓
[Country Splitter] → {12: data, 13: data}
  ↓
For Each Country:
  ↓
  [Variant Executor]
    ├─ Default (no caps)
    └─ Cap-2 (max 2 per user)
        ↓
  [Auction Engine] (pressure-based)
    ↓
  [Dual Aggregation] (user + ad)
    ↓
Output: 5 CSV files × 2 variants × 2 countries = 20 files
```

---

## 📝 Input Data Changes

### New CSV Format: factual_paid_impressions.csv

**Was (Lite MVP):**
```csv
time_bucket,category_id,user_id,paid_impressions,spend
2025-01-06T10:00:00Z,1572,14757958,100,50.00
```

**Now (Campaign-Level):**
```csv
campaign_id,ad_id,user_id,category_id,country_id,feed_id,hour,ppv_label
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
camp_001,77438482,14757958,1572,12,6500,2026-01-12 22:00:00,ppv
```

**Key:** Each row = 1 impression (not aggregated!)

### New CSV: campaign_budgets.csv

```csv
campaign_id,ad_id,user_id,operationdate,end_day,price_per_day,spending
camp_001,77438482,14757958,2026-01-12,2026-01-12 16:02:53,1500.0,1500.0
```

**Key:** Budget per campaign (not per user), with exact time windows

---

## 📈 Output Structure

### 20 CSV Files (4 combinations × 5 files)

```
outputs/
├── country_12_default/
│   ├── comparison_per_user.csv
│   ├── comparison_per_ad.csv      ← NEW!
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

---

## 🎯 Success Criteria

### Hypothesis Validation

**Primary:** ≥5% improvement in 3+ of these metrics:
1. Budget utilization
2. Impressions per dollar
3. % campaigns reaching >80% utilization
4. Gini coefficient (fairness)

**Per-Country:** Both countries show positive results

**Variant Impact:** Cap-2 shows <10% degradation vs default

### Technical Success

- ✅ 20 CSVs generated
- ✅ 100% supply conservation (delta=0)
- ✅ 0 budget violations
- ✅ <10 min execution for 1-day data
- ✅ Deterministic results

---

## 📋 Implementation Plan

### Phase Breakdown

| Phase | Tasks | Days | Key Deliverables |
|-------|-------|------|------------------|
| 1. Data Model | 3 | 3-4 | Schemas, CampaignTracker, ImpressionLoader |
| 2. Infrastructure | 3 | 3-4 | CountrySplitter, VariantExecutor, CapEnforcer |
| 3. Core Algorithm | 3 | 4-5 | Updated State, Ranking, Allocation |
| 4. Reporting | 2 | 2-3 | Dual aggregation, 20 CSVs |
| 5. Orchestration | 2 | 2-3 | Main loop, CLI |
| 6. Testing & Docs | 2 | 2-3 | E2E tests, docs |
| **Total** | **15** | **16-22** | **Full campaign-level simulator** |

### Critical Path
```
Schemas → CampaignTracker → SimState → Ranking → Allocation → Orchestrator → Testing
```

---

## ⚠️ Risks & Mitigation

1. **Data Volume (10-100x larger)**
   - Mitigation: Chunked loading, efficient dtypes, vectorized operations

2. **Complexity (4 simulation runs)**
   - Mitigation: Modular design, potential parallel execution

3. **User Caps May Degrade Efficiency**
   - Mitigation: Comparative analysis in reports

---

## 🚀 Next Steps

### Immediate (This Week)

1. **Review Proposal** - Team review of all documentation
2. **Approve/Reject** - Decision on proceeding
3. **Prioritize Tasks** - Sequence implementation

### If Approved

1. **Phase 1** - Start with data model updates (3-4 days)
2. **Incremental Testing** - Validate each phase
3. **1-Day Data Test** - Full simulation validation
4. **Scale Testing** - 7-day, 30-day periods

---

## 📚 Files Created

```
openspec/changes/upgrade-to-campaign-level-auction/
├── proposal.md                    (502 lines)
├── design.md                      (594 lines)
├── GLOSSARY.md                    (97 lines)
├── tasks.md                       (186 lines)
├── SUMMARY.md                     (this file)
└── specs/
    └── campaign-allocation-simulation/
        └── spec.md                (85 lines)
```

**Total:** 1,464+ lines of documentation

---

## 🎓 Key Learnings from Lite MVP

**What Worked:**
- ✅ Pressure-based ranking
- ✅ Supply conservation validation
- ✅ Deterministic execution
- ✅ CSV-based I/O

**What We're Improving:**
- 🔄 User→Campaign allocation unit
- 🔄 Aggregated→Impression-level data
- 🔄 Single→Multi-country segmentation
- 🔄 Static→Dynamic PPV handling
- 🔄 Single→Multi-variant testing

---

## ✅ Status: Ready for Review

All documentation complete and ready for stakeholder review.

**Reviewers should focus on:**
1. Problem statement accuracy
2. Hypothesis validity
3. Scope appropriateness
4. Implementation feasibility
5. Success criteria clarity

---

**Created:** 2026-01-13  
**By:** AI Agent (OpenSpec workflow)  
**Status:** Draft Complete ✅
