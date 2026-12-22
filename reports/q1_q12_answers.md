# Zippto Night Owl — Official Answer Table (Q1–Q12)

Generated automatically by `.venv/bin/python -m src.analytics.q1_q12` from `data/processed/*.parquet` + `sql/q01_to_q12.sql`. Every SQL result was independently recomputed in Pandas and reconciled to full precision (**SQL == Pandas: PASS**).

## 1. Executive Answer Summary Table

| # | Question | Official Answer | Key Nuance / Basis |
|---:|---|---|---|
| **1** | Delivered orders after cleaning (all 16 weeks) | **`316,981`** | `status = 'DELIVERED'`, `is_test = 0`, deduped, refunds separate |
| **2** | Net GMV (GMV − refunds) by city since launch, ranked | #1 Bengaluru: ₹32,123,771.74 · #2 Mumbai: ₹29,164,027.49 · #3 Gurugram: ₹17,017,372.66 · #4 Hyderabad: ₹16,815,852.52 | Delivered orders placed `>= 2026-09-28 00:00 IST`; refunds attributed to parent order |
| **3** | Share of orders since launch that are night orders (%) | **`16.89%`** (`29,343` / `173,726`) | Night = `00:00–03:59:59 IST` (`hour_ist < 4`); `04:00` is day |
| **4** | Average order value (GMV): night vs day since launch | **Night: `₹475.08`** · **Day: `₹575.30`** | Gross GMV per delivered order |
| **5** | On-time % (`delivered_minutes <= promised_minutes`) since launch | **Night: `80.31%`** · **Day: `66.58%`** | `0` nulls on delivered orders |
| **6** | Contribution margin / order: night vs day since launch | **Night: `₹-21.52`** · **Day: `₹97.17`** | Strict `cost_sheet.json` incl. `896` store-nights (`₹2,060,800`). Refund-margin-adj: Night `₹-24.36`, Day `₹94.88` |
| **7** | City with most negative CM per night order | **`Hyderabad`** (**`₹-52.14`/order**) | Ranked across all 4 cities incl. `224` store-nights/city (`₹515,200`/city) |
| **8** | Night repeat rate (customers with ≥ 2 night orders / ≥ 1) | **`85.72%`** (`7,687` / `8,968`) | Delivered night orders since launch |
| **9** | Refund rate (refunded GMV / gross GMV): night vs day | **Night: `2.72%`** · **Day: `1.81%`** | Attributed to parent order (`parent_is_night`, `parent_since_launch`); exact +6h lag avoided |
| **10** | Duplicate order rows removed | **`3,702`** total | `1,133` exact + `2,569` semantic-only (`3,562` real non-refund + `17` test + `123` refund) |
| **11** | Raw rows with timestamps stamped in UTC | **`102,224`** | Raw `orders.csv` `Z` timestamps (`100%` `legacy_pos`), vs `238,025` naive IST (`app`) |
| **12** | Experiment: night orders/user (`free_delivery` vs `control`, % lift) | **Free: `0.7467`** · **Ctrl: `0.6501`** · **Lift: `+14.86%`** | ITT over all `42,000` assigned users (`21,098` free vs `20,902` control) |

## 2. Detailed Multi-Row Results

### Q2 — Net GMV by City (Since Launch, Ranked)

| rank | city | delivered_orders | gross_gmv_inr | refunds_inr | net_gmv_inr |
| --- | --- | --- | --- | --- | --- |
| 1 | Bengaluru | 58749 | 32,768,928.70 | -645,156.96 | 32,123,771.74 |
| 2 | Mumbai | 53326 | 29,750,190.00 | -586,162.51 | 29,164,027.49 |
| 3 | Gurugram | 31009 | 17,351,666.92 | -334,294.26 | 17,017,372.66 |
| 4 | Hyderabad | 30642 | 17,133,019.82 | -317,167.30 | 16,815,852.52 |

### Q6 — Contribution Margin Waterfall (Since Launch)

| segment | delivered_orders | net_revenue_inr | rider_cost_inr | packaging_cost_inr | store_nights_charged | night_store_cost_inr | total_cm_inr | cm_per_order_inr | cm_per_order_refund_margin_adj_inr | cm_per_order_full_refund_cash_adj_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29343 | 3,336,581.57 | 1,701,894.00 | 205,401.00 | 896 | 2,060,800.00 | -631,513.43 | -21.52 | -24.36 | -34.44 |
| day | 144383 | 20,067,264.76 | 5,026,270.00 | 1,010,681.00 | 0 | 0.00 | 14,030,313.76 | 97.17 | 94.88 | 86.76 |

### Q7 — Night Contribution Margin by City (Since Launch)

| city | night_orders | store_nights | net_revenue_inr | rider_cost_inr | packaging_cost_inr | night_store_cost_inr | total_night_cm_inr | cm_per_night_order_inr | cm_per_night_order_refund_margin_adj_inr | cm_per_night_order_full_refund_cash_adj_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hyderabad | 5061 | 224 | 580,268.83 | 293,538.00 | 35,427.00 | 515,200.00 | -263,896.17 | -52.14 | -54.67 | -63.64 |
| Gurugram | 5239 | 224 | 590,355.05 | 303,862.00 | 36,673.00 | 515,200.00 | -265,379.95 | -50.65 | -53.49 | -63.53 |
| Mumbai | 8973 | 224 | 1,014,023.42 | 520,434.00 | 62,811.00 | 515,200.00 | -84,421.58 | -9.41 | -12.34 | -22.73 |
| Bengaluru | 10070 | 224 | 1,151,934.28 | 584,060.00 | 70,490.00 | 515,200.00 | -17,815.72 | -1.77 | -4.69 | -15.06 |

### Q9 — Refund Rate (Night vs Day, Since Launch)

| segment | delivered_orders | refunded_orders | refunded_order_pct | gross_gmv_inr | refunded_gmv_inr | refund_rate_gmv_pct |
| --- | --- | --- | --- | --- | --- | --- |
| night | 29343 | 1357 | 4.6246 | 13,940,154.26 | 378,998.28 | 2.7188 |
| day | 144383 | 4320 | 2.9920 | 83,063,651.18 | 1,503,782.75 | 1.8104 |

### Q12 — Experiment Summary (ITT, All Assigned Users)

| experiment_group | assigned_users | total_night_orders | night_buyers | night_orders_per_user | lift_vs_control_pct |
| --- | --- | --- | --- | --- | --- |
| free_delivery | 21098 | 15754 | 4542 | 0.7467 | 14.86 |
| control | 20902 | 13589 | 4426 | 0.6501 | 0.0000 |

## 3. Reproducible SQL Queries (`sql/q01_to_q12.sql`)

### Q01

```sql
-- [Q01] Delivered orders after cleaning (all 16 weeks)
SELECT
    COUNT(*) AS delivered_orders_all_16_weeks
FROM orders_clean
WHERE status = 'DELIVERED'
  AND is_test = 0;
```

### Q02

```sql
-- [Q02] Net GMV (GMV minus refunds) by city since launch, ranked descending
WITH delivered_post AS (
    SELECT
        o.order_id,
        o.city_clean,
        o.gmv,
        COALESCE(r.refund_gmv, 0.0) AS refund_gmv
    FROM orders_clean o
    LEFT JOIN order_refunds_clean r
        ON o.order_id = r.parent_order_id
    WHERE o.status = 'DELIVERED'
      AND o.is_test = 0
      AND o.since_launch = 1
),
city_agg AS (
    SELECT
        city_clean AS city,
        COUNT(*) AS delivered_orders,
        ROUND(SUM(gmv), 2) AS gross_gmv_inr,
        ROUND(SUM(refund_gmv), 2) AS refunds_inr,
        ROUND(SUM(gmv) + SUM(refund_gmv), 2) AS net_gmv_inr
    FROM delivered_post
    GROUP BY city_clean
)
SELECT
    RANK() OVER (ORDER BY net_gmv_inr DESC) AS rank,
    city,
    delivered_orders,
    gross_gmv_inr,
    refunds_inr,
    net_gmv_inr
FROM city_agg
ORDER BY rank;
```

### Q03

```sql
-- [Q03] Share of delivered orders since launch that are night orders (%)
SELECT
    COUNT(*) AS total_delivered_since_launch,
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_delivered_orders,
    SUM(CASE WHEN is_night = 0 THEN 1 ELSE 0 END) AS day_delivered_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM orders_clean
WHERE status = 'DELIVERED'
  AND is_test = 0
  AND since_launch = 1;
```

### Q04

```sql
-- [Q04] Average order value (GMV) of night vs day delivered orders since launch
SELECT
    CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS segment,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr
FROM orders_clean
WHERE status = 'DELIVERED'
  AND is_test = 0
  AND since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;
```

### Q05

```sql
-- [Q05] On-time % (delivered_minutes <= promised_minutes) for night vs day since launch
SELECT
    CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS segment,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*), 4) AS on_time_pct,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_min
FROM orders_clean
WHERE status = 'DELIVERED'
  AND is_test = 0
  AND since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;
```

### Q06

```sql
-- [Q06] Contribution margin per delivered order: night vs day since launch
-- Includes explicit store-night calendar grid (16 night-enabled stores x 56 nights = 896 store-nights)
-- Primary CM follows cost_sheet.json: Net rev = 0.22 * (GMV - discount) + delivery_fee
--   minus rider_cost_per_order, packaging_cost_per_order (₹7), and night store cost (₹2,300/store-night).
-- Also reports refund-adjusted CM sensitivities (0.22 * |refund| lost margin, and 1.00 * |refund| cash impact).
WITH params AS (
    SELECT
        gross_margin_on_goods,
        packaging_cost_per_order,
        night_store_cost_per_store_per_night_inr
    FROM cost_sheet_params
),
post_dates(order_date_ist) AS (
    SELECT '2026-09-28'
    UNION ALL
    SELECT DATE(order_date_ist, '+1 day')
    FROM post_dates
    WHERE order_date_ist < '2026-11-22'
),
store_night_grid AS (
    SELECT
        s.store_id,
        s.city_clean,
        d.order_date_ist,
        p.night_store_cost_per_store_per_night_inr AS fixed_cost_inr
    FROM stores_clean s
    CROSS JOIN post_dates d
    CROSS JOIN params p
    WHERE s.night_enabled = 1
),
order_econ AS (
    SELECT
        o.order_id,
        o.store_id,
        o.order_date_ist,
        o.is_night,
        o.gmv,
        o.discount,
        o.delivery_fee,
        p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue_inr,
        c.rider_cost_per_order AS rider_cost_inr,
        p.packaging_cost_per_order AS packaging_cost_inr,
        COALESCE(r.refund_gmv, 0.0) AS refund_gmv_inr,
        p.gross_margin_on_goods * COALESCE(r.refund_gmv, 0.0) AS refund_margin_adj_inr
    FROM orders_clean o
    CROSS JOIN params p
    INNER JOIN cost_rider_by_hour_clean c
        ON o.hour_ist = c.hour
    LEFT JOIN order_refunds_clean r
        ON o.order_id = r.parent_order_id
    WHERE o.status = 'DELIVERED'
      AND o.is_test = 0
      AND o.since_launch = 1
),
segment_totals AS (
    SELECT
        is_night,
        COUNT(*) AS delivered_orders,
        SUM(net_revenue_inr) AS net_revenue_inr,
        SUM(rider_cost_inr) AS rider_cost_inr,
        SUM(packaging_cost_inr) AS packaging_cost_inr,
        SUM(refund_gmv_inr) AS refund_gmv_inr,
        SUM(refund_margin_adj_inr) AS refund_margin_adj_inr
    FROM order_econ
    GROUP BY is_night
),
fixed_night_cost AS (
    SELECT
        COUNT(*) AS store_nights,
        SUM(fixed_cost_inr) AS total_night_store_cost_inr
    FROM store_night_grid
)
SELECT
    CASE WHEN s.is_night = 1 THEN 'night' ELSE 'day' END AS segment,
    s.delivered_orders,
    ROUND(s.net_revenue_inr, 2) AS net_revenue_inr,
    ROUND(s.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(s.packaging_cost_inr, 2) AS packaging_cost_inr,
    CASE WHEN s.is_night = 1 THEN f.store_nights ELSE 0 END AS store_nights_charged,
    ROUND(CASE WHEN s.is_night = 1 THEN f.total_night_store_cost_inr ELSE 0.0 END, 2) AS night_store_cost_inr,
    ROUND(
        s.net_revenue_inr - s.rider_cost_inr - s.packaging_cost_inr
        - CASE WHEN s.is_night = 1 THEN f.total_night_store_cost_inr ELSE 0.0 END,
        2
    ) AS total_cm_inr,
    ROUND(
        (s.net_revenue_inr - s.rider_cost_inr - s.packaging_cost_inr
         - CASE WHEN s.is_night = 1 THEN f.total_night_store_cost_inr ELSE 0.0 END)
        / s.delivered_orders,
        2
    ) AS cm_per_order_inr,
    ROUND(
        (s.net_revenue_inr + s.refund_margin_adj_inr - s.rider_cost_inr - s.packaging_cost_inr
         - CASE WHEN s.is_night = 1 THEN f.total_night_store_cost_inr ELSE 0.0 END)
        / s.delivered_orders,
        2
    ) AS cm_per_order_refund_margin_adj_inr,
    ROUND(
        (s.net_revenue_inr + s.refund_gmv_inr - s.rider_cost_inr - s.packaging_cost_inr
         - CASE WHEN s.is_night = 1 THEN f.total_night_store_cost_inr ELSE 0.0 END)
        / s.delivered_orders,
        2
    ) AS cm_per_order_full_refund_cash_adj_inr
FROM segment_totals s
CROSS JOIN fixed_night_cost f
ORDER BY s.is_night DESC;
```

### Q07

```sql
-- [Q07] Contribution margin per night order by city since launch (most negative first)
WITH params AS (
    SELECT
        gross_margin_on_goods,
        packaging_cost_per_order,
        night_store_cost_per_store_per_night_inr
    FROM cost_sheet_params
),
post_dates(order_date_ist) AS (
    SELECT '2026-09-28'
    UNION ALL
    SELECT DATE(order_date_ist, '+1 day')
    FROM post_dates
    WHERE order_date_ist < '2026-11-22'
),
city_fixed AS (
    SELECT
        s.city_clean,
        COUNT(*) AS store_nights,
        SUM(p.night_store_cost_per_store_per_night_inr) AS night_store_cost_inr
    FROM stores_clean s
    CROSS JOIN post_dates d
    CROSS JOIN params p
    WHERE s.night_enabled = 1
    GROUP BY s.city_clean
),
city_orders AS (
    SELECT
        o.city_clean,
        COUNT(*) AS night_orders,
        SUM(p.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue_inr,
        SUM(c.rider_cost_per_order) AS rider_cost_inr,
        SUM(p.packaging_cost_per_order) AS packaging_cost_inr,
        SUM(COALESCE(r.refund_gmv, 0.0)) AS refund_gmv_inr,
        SUM(p.gross_margin_on_goods * COALESCE(r.refund_gmv, 0.0)) AS refund_margin_adj_inr
    FROM orders_clean o
    CROSS JOIN params p
    INNER JOIN cost_rider_by_hour_clean c
        ON o.hour_ist = c.hour
    LEFT JOIN order_refunds_clean r
        ON o.order_id = r.parent_order_id
    WHERE o.status = 'DELIVERED'
      AND o.is_test = 0
      AND o.since_launch = 1
      AND o.is_night = 1
    GROUP BY o.city_clean
)
SELECT
    o.city_clean AS city,
    o.night_orders,
    f.store_nights,
    ROUND(o.net_revenue_inr, 2) AS net_revenue_inr,
    ROUND(o.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(o.packaging_cost_inr, 2) AS packaging_cost_inr,
    ROUND(f.night_store_cost_inr, 2) AS night_store_cost_inr,
    ROUND(o.net_revenue_inr - o.rider_cost_inr - o.packaging_cost_inr - f.night_store_cost_inr, 2) AS total_night_cm_inr,
    ROUND((o.net_revenue_inr - o.rider_cost_inr - o.packaging_cost_inr - f.night_store_cost_inr) / o.night_orders, 2) AS cm_per_night_order_inr,
    ROUND((o.net_revenue_inr + o.refund_margin_adj_inr - o.rider_cost_inr - o.packaging_cost_inr - f.night_store_cost_inr) / o.night_orders, 2) AS cm_per_night_order_refund_margin_adj_inr,
    ROUND((o.net_revenue_inr + o.refund_gmv_inr - o.rider_cost_inr - o.packaging_cost_inr - f.night_store_cost_inr) / o.night_orders, 2) AS cm_per_night_order_full_refund_cash_adj_inr
FROM city_orders o
INNER JOIN city_fixed f
    ON o.city_clean = f.city_clean
ORDER BY cm_per_night_order_inr ASC;
```

### Q08

```sql
-- [Q08] Night repeat rate: % of customers with >= 1 night delivered order since launch who placed >= 2
WITH customer_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders_clean
    WHERE status = 'DELIVERED'
      AND is_test = 0
      AND since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct
FROM customer_night;
```

### Q09

```sql
-- [Q09] Refund rate (refunded GMV as % of gross GMV) for night vs day since launch
-- Attributed strictly by parent order's is_night and since_launch flags.
WITH delivered_with_refunds AS (
    SELECT
        o.order_id,
        o.is_night,
        o.gmv,
        COALESCE(-r.refund_gmv, 0.0) AS refunded_gmv_abs,
        CASE WHEN r.refund_order_id IS NOT NULL THEN 1 ELSE 0 END AS is_refunded
    FROM orders_clean o
    LEFT JOIN order_refunds_clean r
        ON o.order_id = r.parent_order_id
    WHERE o.status = 'DELIVERED'
      AND o.is_test = 0
      AND o.since_launch = 1
)
SELECT
    CASE WHEN is_night = 1 THEN 'night' ELSE 'day' END AS segment,
    COUNT(*) AS delivered_orders,
    SUM(is_refunded) AS refunded_orders,
    ROUND(100.0 * SUM(is_refunded) / COUNT(*), 4) AS refunded_order_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv_inr,
    ROUND(SUM(refunded_gmv_abs), 2) AS refunded_gmv_inr,
    ROUND(100.0 * SUM(refunded_gmv_abs) / SUM(gmv), 4) AS refund_rate_gmv_pct
FROM delivered_with_refunds
GROUP BY is_night
ORDER BY is_night DESC;
```

### Q10

```sql
-- [Q10] Duplicate order rows removed (full transparent breakdown from cleaning audit)
SELECT
    total_duplicate_rows_removed,
    exact_duplicate_rows_raw,
    semantic_only_duplicate_rows,
    real_non_refund_duplicates_removed,
    test_duplicates_removed,
    refund_duplicates_removed
FROM raw_audit_summary;
```

### Q11

```sql
-- [Q11] Raw rows in orders.csv with timestamps stamped in UTC ('Z' suffix)
SELECT
    raw_utc_z_rows,
    raw_explicit_offset_rows,
    raw_naive_ist_rows,
    raw_total_rows
FROM raw_audit_summary;
```

### Q12

```sql
-- [Q12] Experiment: night delivered orders per assigned user (ITT) and % lift
WITH night_orders_by_user AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders_clean
    WHERE status = 'DELIVERED'
      AND is_test = 0
      AND since_launch = 1
      AND is_night = 1
    GROUP BY customer_id
),
user_night AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(n.night_orders, 0) AS night_orders
    FROM experiment_assignment_clean e
    LEFT JOIN night_orders_by_user n
        ON e.customer_id = n.customer_id
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        SUM(CASE WHEN night_orders >= 1 THEN 1 ELSE 0 END) AS night_buyers,
        1.0 * SUM(night_orders) / COUNT(*) AS night_orders_per_user
    FROM user_night
    GROUP BY experiment_group
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    g.night_buyers,
    ROUND(g.night_orders_per_user, 6) AS night_orders_per_user,
    ROUND(
        100.0 * (g.night_orders_per_user - c.night_orders_per_user) / c.night_orders_per_user,
        4
    ) AS lift_vs_control_pct
FROM group_stats g
CROSS JOIN (SELECT night_orders_per_user FROM group_stats WHERE experiment_group = 'control') c
ORDER BY g.experiment_group DESC;
```
