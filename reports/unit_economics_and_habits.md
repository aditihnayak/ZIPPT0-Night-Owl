# Day 4 — Unit Economics, Store-Night Grid & Habit Analysis

Generated automatically by `.venv/bin/python -m src.analytics.unit_economics_and_habits`.

## 1. Store-Night Calendar Grid Summary (`16 night-enabled stores × 56 nights`)

- Total store-nights: **`896`** (empty 0-order nights: **`0`**)
- Total fixed overnight store cost: **`₹2,060,800.00`** (`₹2,300/store-night`)
- Orders per store-night: min **`10`**, median **`31.0`**, mean **`32.75`**, max **`66`**
- Profitable store-nights (`total_cm > 0`): **`141` / `896` (`15.74%`)**

## 2. Per-Order Contribution Margin Waterfall (Since Launch)

| segment | orders | gmv_per_order | discount_per_order | net_goods_margin_per_order | delivery_fee_per_order | net_revenue_per_order | rider_cost_per_order | packaging_cost_per_order | var_cm_per_order | fixed_cost_per_order | cm_per_order | refund_margin_adj_per_order | cm_ref_margin_adj_per_order | total_cm_inr | total_cm_ref_margin_adj_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night | 29,343 | 475.08 | 10.84 | 102.13 | 11.58 | 113.71 | 58.00 | 7.00 | 48.71 | 70.23 | -21.52 | -2.84 | -24.36 | -631,513.43 | -714,893.05 |
| day | 144,383 | 575.30 | 11.73 | 123.99 | 15.00 | 138.99 | 34.81 | 7.00 | 97.17 | 0.00 | 97.17 | -2.29 | 94.88 | 14,030,313.76 | 13,699,481.55 |

## 3. City × Segment Economics (Since Launch)

| segment | city | orders | aov_inr | var_cm_per_order | fixed_per_order | cm_per_order | cm_ref_margin_adj_per_order | total_cm_inr | on_time_pct | refund_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| night | Bengaluru | 10,070 | 477.32 | 49.39 | 51.16 | -1.77 | -4.69 | -17,815.72 | 80.26 | 2.78 |
| night | Gurugram | 5,239 | 471.39 | 47.68 | 98.34 | -50.65 | -53.49 | -265,379.95 | 79.92 | 2.73 |
| night | Hyderabad | 5,061 | 478.21 | 49.65 | 101.80 | -52.14 | -54.67 | -263,896.17 | 80.08 | 2.40 |
| night | Mumbai | 8,973 | 472.94 | 48.01 | 57.42 | -9.41 | -12.34 | -84,421.58 | 80.73 | 2.82 |
| day | Bengaluru | 48,679 | 574.42 | 96.98 | 0.00 | 96.98 | 94.67 | 4,721,095.36 | 66.46 | 1.83 |
| day | Gurugram | 25,770 | 577.50 | 97.63 | 0.00 | 97.63 | 95.35 | 2,515,802.12 | 66.20 | 1.79 |
| day | Hyderabad | 25,581 | 575.15 | 97.14 | 0.00 | 97.14 | 94.91 | 2,484,849.01 | 66.81 | 1.76 |
| day | Mumbai | 44,353 | 575.08 | 97.14 | 0.00 | 97.14 | 94.83 | 4,308,567.26 | 66.81 | 1.83 |

## 4. All 16 Night-Enabled Stores (Worst to Best CM/Order)

| store_id | city_clean | night_orders | orders_per_night | aov | var_cm_per_order | fixed_per_order | cm_per_order | total_cm | breakeven_orders_per_night | profitable_nights |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SHYD02 | Hyderabad | 1,240 | 22.14 | 479.11 | 49.82 | 103.87 | -54.05 | -67,020.58 | 46.16 | 1 |
| SHYD00 | Hyderabad | 1,260 | 22.50 | 469.46 | 48.40 | 102.22 | -53.82 | -67,813.49 | 47.52 | 0 |
| SGUR00 | Gurugram | 1,269 | 22.66 | 473.84 | 48.37 | 101.50 | -53.13 | -67,416.63 | 47.55 | 0 |
| SHYD01 | Hyderabad | 1,263 | 22.55 | 477.93 | 49.67 | 101.98 | -52.31 | -66,070.15 | 46.31 | 0 |
| SGUR01 | Gurugram | 1,340 | 23.93 | 464.15 | 45.79 | 96.12 | -50.33 | -67,436.82 | 50.23 | 0 |
| SGUR03 | Gurugram | 1,322 | 23.61 | 469.89 | 47.28 | 97.43 | -50.14 | -66,291.66 | 48.64 | 0 |
| SGUR02 | Gurugram | 1,308 | 23.36 | 477.96 | 49.36 | 98.47 | -49.11 | -64,234.84 | 46.59 | 0 |
| SHYD03 | Hyderabad | 1,298 | 23.18 | 486.12 | 50.70 | 99.23 | -48.53 | -62,991.95 | 45.37 | 0 |
| SMUM03 | Mumbai | 2,245 | 40.09 | 462.40 | 45.76 | 57.37 | -11.61 | -26,060.90 | 50.26 | 6 |
| SMUM00 | Mumbai | 2,169 | 38.73 | 479.48 | 49.32 | 59.38 | -10.07 | -21,832.70 | 46.64 | 9 |
| SMUM01 | Mumbai | 2,248 | 40.14 | 469.55 | 47.51 | 57.30 | -9.78 | -21,989.74 | 48.41 | 11 |
| SMUM02 | Mumbai | 2,311 | 41.27 | 480.34 | 49.44 | 55.73 | -6.29 | -14,538.25 | 46.52 | 16 |
| SBEN02 | Bengaluru | 2,494 | 44.54 | 475.77 | 48.90 | 51.64 | -2.75 | -6,855.60 | 47.04 | 21 |
| SBEN00 | Bengaluru | 2,517 | 44.95 | 472.90 | 48.81 | 51.17 | -2.36 | -5,952.62 | 47.12 | 23 |
| SBEN03 | Bengaluru | 2,471 | 44.12 | 478.32 | 49.84 | 52.12 | -2.28 | -5,644.12 | 46.15 | 25 |
| SBEN01 | Bengaluru | 2,588 | 46.21 | 482.17 | 50.01 | 49.77 | 0.25 | 636.62 | 45.99 | 29 |

## 5. Weekday vs Weekend (Night Delivered Orders)

| period | days | orders | orders_per_store_night | aov | cm_per_order | total_cm | on_time_pct | refund_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| weekday | 40 | 20,968 | 32.76 | 474.66 | -21.60 | -452,847.88 | 80.36 | 2.73 |
| weekend | 16 | 8,375 | 32.71 | 476.11 | -21.33 | -178,665.55 | 80.20 | 2.68 |

## 6. Night Promo Economics

| promo_label | orders | aov | avg_discount | avg_deliv_fee | var_cm_per_order | on_time_pct | order_share_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NIGHT15 | 5,317 | 472.33 | 59.82 | 11.66 | 37.41 | 80.72 | 18.12 |
| NONE | 24,026 | 475.68 | 0.00 | 11.56 | 51.21 | 80.22 | 81.88 |

## 7. Night Order Frequency & Repeat Behavior

| bucket_label | customers | pct_of_night_buyers | order_count_in_bucket | pct_of_night_orders |
| --- | --- | --- | --- | --- |
| 1 | 1,281 | 14.28 | 1,281 | 4.37 |
| 2 | 2,056 | 22.93 | 4,112 | 14.01 |
| 3 | 2,060 | 22.97 | 6,180 | 21.06 |
| 4 | 1,600 | 17.84 | 6,400 | 21.81 |
| 5+ | 1,971 | 21.98 | 11,370 | 38.75 |

- Repeat inter-order gap: median **`8.07` days**, mean **`11.21` days** (IQR `3.9–16.03` days across `20,375` gaps).

### Repeat Rate by City

| city_clean | night_buyers | repeat_buyers | repeat_rate_pct |
| --- | --- | --- | --- |
| Bengaluru | 3,089 | 2,655 | 85.95 |
| Gurugram | 1,583 | 1,359 | 85.85 |
| Hyderabad | 1,560 | 1,321 | 84.68 |
| Mumbai | 2,736 | 2,352 | 85.96 |

### Repeat Rate by Experiment Group

| experiment_group | night_buyers | repeat_buyers | avg_night_orders_per_buyer | repeat_rate_pct |
| --- | --- | --- | --- | --- |
| control | 4,426 | 3,685 | 3.07 | 83.26 |
| free_delivery | 4,542 | 4,002 | 3.47 | 88.11 |

## 8. Growth Thesis Check: Night Adopters vs Non-Adopters (Day Orders/User)

| segment | users | pre_day_per_user | post_day_per_user | day_change_abs | day_change_pct | post_night_per_user |
| --- | --- | --- | --- | --- | --- | --- |
| non_adopters | 33,032 | 3.40 | 3.44 | 0.04 | 1.12 | 0.00 |
| night_adopters | 8,968 | 3.45 | 3.44 | -0.01 | -0.43 | 3.27 |

> **Selection-bias caution:** Night adopters are self-selected power users — observe whether their pre-launch daytime order rate was *already* higher! The randomized experiment in Day 5 provides the **causal** spillover test.

## 9. Weekly Night Order & Economics Trend (W9–W16)

| week_num | week_start | day_orders | night_orders | night_share_pct | night_fixed_cost | night_total_cm | night_cm_per_order | on_time_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | 2026-09-28 | 18,008 | 3,946 | 17.97 | 257,600.00 | -74,807.40 | -18.96 | 69.06 |
| 10 | 2026-10-05 | 18,143 | 3,766 | 17.19 | 257,600.00 | -71,907.15 | -19.09 | 68.98 |
| 11 | 2026-10-12 | 18,177 | 3,791 | 17.26 | 257,600.00 | -73,619.05 | -19.42 | 68.85 |
| 12 | 2026-10-19 | 18,097 | 3,560 | 16.44 | 257,600.00 | -84,807.77 | -23.82 | 68.78 |
| 13 | 2026-10-26 | 17,884 | 3,538 | 16.52 | 257,600.00 | -83,929.26 | -23.72 | 69.04 |
| 14 | 2026-11-02 | 18,157 | 3,637 | 16.69 | 257,600.00 | -77,843.32 | -21.40 | 69.18 |
| 15 | 2026-11-09 | 17,981 | 3,567 | 16.55 | 257,600.00 | -84,179.62 | -23.60 | 68.82 |
| 16 | 2026-11-16 | 17,936 | 3,538 | 16.48 | 257,600.00 | -80,419.86 | -22.73 | 68.52 |

## 10. Pre- vs Post-Launch Totals

- Pre-launch 8 weeks delivered orders (day only): **`143,255`**
- Post-launch 8 weeks delivered orders: **`173,726`** (Day: `144,383`, `+0.79%` vs pre; Night: `29,343`; Total: `+21.27%`)
- Unique night buyers: **`8,968`** (**`21.35%`** of all 42,000 customers)

## 11. Cancellation Rates (Since Launch, Real Non-Refund Orders)

| segment | total_real_orders | delivered | cancelled | cancel_rate_pct |
| --- | --- | --- | --- | --- |
| day | 148,067 | 144,383 | 3,684 | 2.49 |
| night | 30,596 | 29,343 | 1,253 | 4.10 |
