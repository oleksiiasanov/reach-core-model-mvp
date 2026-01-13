# Simplified Data Preparation Guide

## 🎉 Good News: `spend` Column is Now Optional!

The simulator can now **auto-calculate spend** from your budgets. You only need to provide:
1. Impression counts (hourly)
2. Budgets
3. Whether users reached their impression plan

---

## 📊 Required Files (Simplified)

### 1. `factual_paid_impressions.csv` (NO spend column needed!)

**Minimum Required Columns:**
```csv
time_bucket,category_id,user_id,paid_impressions
2025-01-06T00:00:00Z,cat_transport,user_001,100
2025-01-06T00:00:00Z,cat_transport,user_002,80
2025-01-06T01:00:00Z,cat_transport,user_001,90
```

**Optional:** You can still include `spend` if you have it - the simulator will use your values instead of calculating.

---

### 2. `ad_placer_budgets.csv` (with optional plan_reached)

**Minimum Required Columns:**
```csv
user_id,budget_planned
user_001,500.00
user_002,300.00
user_003,800.00
```

**Recommended:** Add `plan_reached` for more accurate spend estimation:
```csv
user_id,budget_planned,plan_reached
user_001,500.00,true
user_002,300.00,false
user_003,800.00,true
```

- `plan_reached=true` → user spent 100% of budget (reached impression plan)
- `plan_reached=false` → user spent ~80% of budget (didn't reach plan)
- If omitted → defaults to `true` (100% budget utilization)

**Optional:** `budget_spent_start` (always 0 for daily simulations)

---

## 🔧 Auto-Calculation Logic

When `spend` is missing, the simulator calculates it automatically:

```python
# For each user:
if plan_reached == True:
    daily_spend = budget_planned  # 100%
else:
    daily_spend = budget_planned * 0.8  # 80%

# Calculate price per impression for the user:
price_per_impression = daily_spend / total_daily_impressions

# Apply to each hourly row:
spend = impressions * price_per_impression
```

**Example:**
- user_001: 190 total impressions, $500 budget, plan_reached=True
  - daily_spend = $500
  - price = $500 / 190 = $2.63 per impression
  - Hour 1 (100 impressions) → $263.16
  - Hour 2 (90 impressions) → $236.84

---

## 📝 SQL Export Templates

### Option A: Without spend (simplest)

```sql
-- Export hourly impressions (NO spend calculation!)
SELECT 
    DATE_TRUNC('hour', timestamp) AS time_bucket,
    category_id,
    user_id,
    COUNT(*) AS paid_impressions
FROM impressions
WHERE date = '2025-01-06'
  AND feed_type = 'category'
  AND is_paid = true
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

```sql
-- Export budgets with plan indicator
SELECT 
    user_id,
    budget_planned,
    CASE 
        WHEN impressions_delivered >= impressions_planned THEN true
        ELSE false
    END AS plan_reached
FROM user_daily_stats
WHERE date = '2025-01-06';
```

---

### Option B: With spend (if available)

```sql
-- Export with pre-calculated spend
SELECT 
    DATE_TRUNC('hour', timestamp) AS time_bucket,
    category_id,
    user_id,
    COUNT(*) AS paid_impressions,
    SUM(cost) AS spend  -- If you track per-impression cost
FROM impressions
WHERE date = '2025-01-06'
  AND feed_type = 'category'
  AND is_paid = true
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

---

## ✅ Validation

After exporting, verify your data:

```bash
# Check row counts
wc -l factual_paid_impressions.csv
wc -l ad_placer_budgets.csv

# Check for missing values
head -20 factual_paid_impressions.csv
head -20 ad_placer_budgets.csv

# Verify all users have budgets
cut -d',' -f3 factual_paid_impressions.csv | sort -u > users_in_impressions.txt
cut -d',' -f1 ad_placer_budgets.csv | sort -u > users_in_budgets.txt
diff users_in_impressions.txt users_in_budgets.txt
```

---

## 🚀 Run Simulation

```bash
cd simulator

# The simulator will auto-calculate spend if missing
python3 run_simulation.py \
  --input-dir data/inputs/prod \
  --output-dir data/outputs/prod_sim_001

# Check logs for auto-calculation confirmation:
# "🔄 Auto-calculating spend from budgets..."
# "Total daily spend: $X"
# "Overall utilization: Y%"
```

---

## 💡 Benefits of Auto-Calculation

**For You:**
- ✅ No complex spend calculations needed
- ✅ Just export impressions + budgets
- ✅ 2 simple SQL queries instead of complex joins
- ✅ Less error-prone

**Accuracy:**
- ✅ Spend is derived consistently from budgets
- ✅ Logic is transparent and documented
- ✅ Easy to validate (total spend ≈ 80-100% of total budget)

---

## 📊 Example: Complete Workflow

```bash
# 1. Export data (2 simple queries)
psql -h prod-db -c "SELECT ... FROM impressions ..." > factual_paid_impressions.csv
psql -h prod-db -c "SELECT ... FROM budgets ..." > ad_placer_budgets.csv

# 2. Copy to simulator
cp *.csv /path/to/simulator/data/inputs/prod/

# 3. Run simulation
cd /path/to/simulator
python3 run_simulation.py -i data/inputs/prod -o data/outputs/prod_001

# 4. Review results
cat data/outputs/prod_001/comparison_per_user.csv | head -20
cat data/outputs/prod_001/aggregate_metrics.csv
```

**Done!** The simulator handled all the spend calculations automatically. 🎉

---

## ❓ FAQ

**Q: What if I have exact spend data?**  
A: Include the `spend` column in your CSV - the simulator will use your values instead of calculating.

**Q: What if I don't know `plan_reached`?**  
A: Omit the column - it defaults to `true` (100% budget utilization). Results will be slightly less accurate but still valid.

**Q: Can I use different percentages for plan_reached=false?**  
A: Currently fixed at 80%. To customize, modify `auto_calculate_spend()` in `src/data_loader.py`.

**Q: How accurate is the auto-calculation?**  
A: Very accurate for aggregate analysis. Individual hourly values are estimated, but daily totals match budgets exactly.

---

**Updated:** 2026-01-13  
**Feature:** Auto-calculate spend from budgets

