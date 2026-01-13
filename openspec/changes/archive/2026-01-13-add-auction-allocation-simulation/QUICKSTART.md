# Quick Start Guide: Auction-Based Allocation Simulator

**Change ID:** `add-auction-allocation-simulation`  
**Archived:** 2026-01-13  
**Status:** ✅ Ready for Production Validation

---

## 🚀 Run in 60 Seconds

```bash
# 1. Navigate to simulator
cd simulator

# 2. Run end-to-end demo (generates synthetic data + runs simulation + generates reports)
python3 demo_end_to_end.py

# 3. View outputs
cat data/outputs/comparison_per_user.csv | head
cat data/outputs/supply_conservation.csv | head
cat data/outputs/aggregate_metrics.csv
cat data/outputs/budget_validation.csv | head
```

**Expected result:** 4 CSV files in `data/outputs/` with fact vs simulated allocation data.

---

## 📊 What Works (Verified ✅)

| Feature | Status | Evidence |
|---------|--------|----------|
| Deterministic output | ✅ | All CSVs identical across runs with same seed |
| Supply conservation | ✅ | 48/48 buckets conserved (delta = 0) |
| Budget constraints | ✅ | 15/15 users compliant (0 violations) |
| Comparison table | ✅ | All users present with complete metrics |

---

## 🎯 How to Run with Production Data

```bash
cd simulator

# 1. Prepare input directory with your CSV files:
#    - factual_paid_impressions.csv (required)
#    - ad_placer_budgets.csv (required)
#    - category_metadata.csv (optional)
#    - time_bucket_config.json (optional)

# 2. Run simulation
python3 run_simulation.py \
  --input-dir data/inputs/prod \
  --output-dir data/outputs/prod_sim_001 \
  --verbose

# 3. Review outputs
ls -lh data/outputs/prod_sim_001/*.csv
```

---

## 📋 Known Limitations (By Design)

**Scope:**
- ✅ Category feed only (not other feed types)
- ✅ Paid impressions only (no organic simulation)
- ✅ Fixed pricing (factual average per category)
- ✅ Simplified pacing (`remaining_budget / remaining_time_pressure`)
- ✅ User-level allocation (user_id, not ad_id)
- ✅ No seller caps (only budget constraints)

**What it CANNOT prove:**
- ❌ User behavior changes
- ❌ Organic/paid interaction
- ❌ Cross-feed effects
- ❌ Dynamic pricing effects
- ❌ Production scalability
- ❌ Ad relevance/quality impact

---

## 📚 Documentation

**Must Read:**
- `ARCHIVE_SUMMARY.md` - Complete archive summary (what works, how to run, known limits)
- `RELEASE_CHECK.md` - Full release check results
- `../../simulator/README.md` - User documentation (550 lines)

**Deep Dive:**
- `proposal.md` - Original proposal with hypothesis and acceptance criteria
- `design.md` - Technical design decisions
- `specs/impression-allocation-simulation/spec.md` - Formal requirements (19 scenarios)
- `GLOSSARY.md` - Domain glossary (21 terms)
- `tasks/*.md` - 10 atomic implementation tasks

---

## 🆘 Troubleshooting

### "Missing required columns"
- Check CSV column names match exactly (case-sensitive)
- Use `paid_impressions` (not `impressions`)
- See `simulator/README.md` for full schemas

### "Supply not conserved"
- Budget too low; increase advertiser budgets
- See `budget_validation.csv` for users who ran out of budget

### "Python version error"
- Requires Python 3.12+
- Run: `python3 --version`

**Full troubleshooting guide:** `simulator/README.md` (section 9)

---

## ✅ Next Steps

1. **Run full test suite:**
   ```bash
   cd simulator
   pip install -r requirements.txt
   pytest tests/ -v
   ```

2. **Validate with real data:**
   - Export yesterday's paid impressions from production
   - Export advertiser budgets
   - Run simulation
   - Review comparison table with stakeholders

3. **Hypothesis validation:**
   - Check if ≥5% budget utilization improvement achieved
   - Check if ≥60% advertisers show improved value delivery
   - Perform statistical significance testing (p < 0.05)

---

**Archive Date:** 2026-01-13  
**Status:** ✅ Complete and Ready for Validation

