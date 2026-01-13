# Швидкий Старт (Українською) 🇺🇦

## 🎉 Головна Новина: `spend` Тепер Опційний!

Симулятор **автоматично розрахує витрати** з твоїх бюджетів. Тобі потрібно підготувати лише:
1. Погодинну кількість показів
2. Бюджети користувачів
3. Чи досягли користувачі свого плану показів

---

## 📊 Які Файли Підготувати

### 1. `factual_paid_impressions.csv` - Історія Показів

**Мінімум (БЕЗ spend!):**
```csv
time_bucket,category_id,user_id,paid_impressions
2025-01-06T00:00:00Z,cat_transport,user_001,100
2025-01-06T00:00:00Z,cat_transport,user_002,80
2025-01-06T01:00:00Z,cat_transport,user_001,90
```

**SQL для експорту:**
```sql
SELECT 
    DATE_TRUNC('hour', timestamp) AS time_bucket,
    category_id,
    user_id,
    COUNT(*) AS paid_impressions
    -- spend більше не потрібен!
FROM impressions
WHERE date = '2025-01-06'
  AND feed_type = 'category'
  AND is_paid = true
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

---

### 2. `ad_placer_budgets.csv` - Бюджети

**Мінімум:**
```csv
user_id,budget_planned,plan_reached
user_001,500.00,true
user_002,300.00,false
user_003,800.00,true
```

**Колонки:**
- `user_id` - ID користувача (обов'язково)
- `budget_planned` - запланований бюджет на день (обов'язково)
- `plan_reached` - чи досягли плану показів (опційно, за замовчанням true)
  - `true` = витратили 100% бюджету (досягли плану)
  - `false` = витратили ~80% бюджету (не досягли плану)

**SQL для експорту:**
```sql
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

## 🔧 Як Працює Автоматичний Розрахунок

```python
# Для кожного користувача:
if plan_reached == true:
    витрати_за_день = budget_planned  # 100%
else:
    витрати_за_день = budget_planned * 0.8  # 80%

# Ціна за один показ:
ціна = витрати_за_день / загальна_кількість_показів

# Для кожної години:
spend = кількість_показів * ціна
```

**Приклад:**
- user_001: 190 показів за день, бюджет $500, plan_reached=true
  - витрати = $500 (100%)
  - ціна = $500 / 190 = $2.63 за показ
  - Година 1 (100 показів) → $263
  - Година 2 (90 показів) → $237

---

## 🚀 Як Запустити

```bash
# 1. Перейди в директорію симулятора
cd simulator

# 2. Скопіюй свої CSV файли
cp ~/exports/factual_paid_impressions.csv data/inputs/prod/
cp ~/exports/ad_placer_budgets.csv data/inputs/prod/

# 3. Запусти симуляцію
python3 run_simulation.py \
  --input-dir data/inputs/prod \
  --output-dir data/outputs/prod_sim_001 \
  --verbose

# 4. Переглянь результати
cat data/outputs/prod_sim_001/comparison_per_user.csv | head -20
cat data/outputs/prod_sim_001/aggregate_metrics.csv
```

---

## 📊 Що Отримаєш

4 CSV файли з результатами:

### 1. `comparison_per_user.csv` - Порівняння по користувачам
```csv
user_id,factual_impressions,simulated_impressions,delta_impressions,factual_spend,simulated_spend
user_001,190,250,+60,500.00,658.00
user_002,150,120,-30,240.00,190.00
```

### 2. `supply_conservation.csv` - Перевірка консервації
```csv
time_bucket,category_id,factual_supply,simulated_supply,delta
2025-01-06T00:00:00Z,cat_transport,1500,1500,0
```
→ Доказ що загальна кількість показів не змінилась ✅

### 3. `aggregate_metrics.csv` - Загальна статистика
```csv
metric,value
total_impressions_factual,14731
total_impressions_simulated,14731
pct_advertisers_improved,60.0
```

### 4. `budget_validation.csv` - Перевірка бюджетів
```csv
user_id,budget_planned,budget_spent,budget_violated
user_001,500.00,450.00,false
```
→ Доказ що ніхто не перевитратив ✅

---

## ✅ Переваги Нового Підходу

**Було (складно):**
```sql
-- Складний SQL з розрахунком spend
SELECT 
    time_bucket,
    category_id,
    user_id,
    COUNT(*) AS paid_impressions,
    -- Тут треба було рахувати spend вручну... 😰
    SUM(CASE WHEN ... THEN ... ELSE ... END) AS spend
FROM ...
```

**Стало (просто):**
```sql
-- Простий SQL тільки з підрахунком
SELECT 
    time_bucket,
    category_id,
    user_id,
    COUNT(*) AS paid_impressions  -- Все! 🎉
FROM ...
```

---

## 💡 Поради

**1. Перевір дані перед запуском:**
```bash
# Кількість рядків
wc -l factual_paid_impressions.csv
wc -l ad_placer_budgets.csv

# Перші рядки
head -5 factual_paid_impressions.csv
head -5 ad_placer_budgets.csv
```

**2. Подивися логи під час симуляції:**
```
🔄 Auto-calculating spend from budgets...
  Total daily spend: $12,355.93
  Total planned budget: $27,604.88
  Overall utilization: 44.8%
  Average price per impression: $0.84
✓ Auto-calculated spend for 244 rows
```

**3. Валідуй результати:**
```bash
# Перевір що supply консервований
cat data/outputs/prod_sim_001/supply_conservation.csv | \
  awk -F',' 'NR>1 && $5!=0 {print "❌ Дельта не 0:", $0}'

# Перевір що немає перевитрат
cat data/outputs/prod_sim_001/budget_validation.csv | \
  awk -F',' 'NR>1 && $5=="True" {print "❌ Перевитрата:", $0}'
```

---

## ❓ Часті Питання

**Q: Що якщо у мене є точні дані про spend?**  
A: Включи колонку `spend` в CSV - симулятор використає твої значення.

**Q: Що якщо я не знаю чи досягли плану?**  
A: Не вказуй `plan_reached` - за замовчанням буде `true` (100%).

**Q: Чому 80% для plan_reached=false?**  
A: Це середнє значення. Можна змінити в коді `src/data_loader.py`.

**Q: Скільки часу займає симуляція?**  
A: Для денних даних (~10К рядків) - близько 10-30 секунд.

---

## 📚 Додаткова Документація

- `README.md` - Повна англійська документація (550 рядків)
- `SIMPLIFIED_DATA_PREP.md` - Детальна інструкція з SQL запитами
- `openspec/changes/archive/.../GLOSSARY.md` - Глосарій термінів

---

**Оновлено:** 2026-01-13  
**Фіча:** Автоматичний розрахунок spend з бюджетів  
**Статус:** ✅ Готово до використання

