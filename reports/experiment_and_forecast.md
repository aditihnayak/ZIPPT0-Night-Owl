# Day 5 — Experiment Rigor, Causal Economics & Break-Even Forecast

Generated automatically by `.venv/bin/python -m src.analytics.experiment_and_forecast`.

## 1. Randomization & Sample Ratio Mismatch (SRM) Audit

- Assigned users: `free_delivery` = **`21,098`** (50.23%) vs `control` = **`20,902`**
- 50/50 Chi-square SRM test: `χ² = 0.9147`, **`p = 0.3389`** → **No SRM detected** (`alpha = 0.01`).
- Pre-launch balance (orders/user): Free `3.4076` vs Ctrl `3.4141` (`p = 0.8257`).
- Pre-launch balance (GMV/user): Free `₹1,961.78` vs Ctrl `₹1,972.91` (`p = 0.5337`).

### City-Level SRM

| city | n_free_delivery | n_control | share_free_delivery_pct | chi2_stat | p_value |
| --- | --- | --- | --- | --- | --- |
| Bengaluru | 7,255 | 7,119 | 50.47 | 1.29 | 0.2566 |
| Gurugram | 3,729 | 3,798 | 49.54 | 0.63 | 0.4264 |
| Hyderabad | 3,727 | 3,731 | 49.97 | 0.00 | 0.9631 |
| Mumbai | 6,387 | 6,254 | 50.53 | 1.40 | 0.2368 |

## 2. Primary & Secondary ITT Effects (`42,000` Assigned Users)

- **Primary KPI (Night delivered orders/user) bootstrap 95% CI on % lift** (`2000` resamples): **`+14.86%`** (95% CI: **`[10.10%, 19.93%]`**).

| metric | free_delivery | control | abs_diff | lift_pct | ci_95_lo | ci_95_hi | p_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| night_orders | 0.75 | 0.65 | 0.10 | 14.85 | 0.07 | 0.13 | 1.64e-10 |
| day_orders | 3.45 | 3.42 | 0.03 | 0.95 | -0.03 | 0.09 | 0.2752 |
| total_post_orders | 4.20 | 4.07 | 0.13 | 3.17 | 0.06 | 0.19 | 1.15e-04 |
| night_gmv | 355.09 | 308.51 | 46.57 | 15.10 | 32.03 | 61.11 | 3.44e-10 |
| day_gmv | 1,991.34 | 1,963.94 | 27.40 | 1.39 | -7.69 | 62.48 | 0.1259 |
| total_post_gmv | 2,346.43 | 2,272.46 | 73.97 | 3.25 | 35.99 | 111.95 | 1.35e-04 |
| night_var_cm | 27.82 | 40.30 | -12.48 | -30.96 | -14.16 | -10.80 | 4.11e-48 |
| night_var_cm_ref_adj | 25.71 | 38.44 | -12.73 | -33.13 | -14.35 | -11.12 | 5.05e-54 |
| day_var_cm | 336.55 | 331.54 | 5.01 | 1.51 | -1.07 | 11.09 | 0.1062 |
| total_post_var_cm | 364.37 | 371.84 | -7.47 | -2.01 | -13.77 | -1.16 | 0.0203 |
| total_post_var_cm_ref_adj | 354.37 | 362.12 | -7.75 | -2.14 | -13.93 | -1.57 | 0.0140 |

### Conversion & Repeat Proportions

| metric | free_delivery_pct | control_pct | diff_pp | rel_lift_pct | p_value |
| --- | --- | --- | --- | --- | --- |
| night_buyer_conversion | 21.53 | 21.18 | 0.35 | 1.67 | 0.3773 |
| unconditional_repeat_night_buyer | 18.97 | 17.63 | 1.34 | 7.59 | 3.89e-04 |
| conditional_repeat_rate_among_buyers | 88.11 | 83.26 | 4.85 | 5.83 | 5.15e-11 |

## 3. Causal Unit-Economics Verdict of Free Delivery

- Variable CM per night order (before fixed store cost): **`₹37.26`** (`free_delivery`, ₹0 fee) vs **`₹61.99`** (`control`, ₹25 fee).
- Estimated incremental night orders in `free_delivery` arm: **`+2,037.6`**
- Delivery fees waived on `free_delivery` night orders (vs ₹25): **`₹393,850.00`**
- **Incremental night variable CM (`free_delivery − control`, total arm):** **`₹-263,247.90`** (`₹-12.48`/user)
- **Incremental day variable CM (causal spillover test):** **`₹105,750.70`** (`p = 0.2752` on day orders/user)
- **Net incremental total variable CM (night + day):** **`₹-157,497.20`** (`₹-7.47`/user)

## 4. Guardrail Metrics (Night Delivered Orders)

- Night AOV: Free `₹475.54` vs Ctrl `₹474.54` (`p = 0.7072`)
- Night On-Time %: Free `80.36%` vs Ctrl `80.26%` (`p = 0.8225`)
- Night Refund Rate (GMV %): Free `2.70%` vs Ctrl `2.73%`
- Night Avg Discount/Order: Free `₹10.73` vs Ctrl `₹10.97`

## 5. Heterogeneous Treatment Effects

### By City

| city | free_night_orders_per_user | ctrl_night_orders_per_user | night_lift_pct | night_p_value | day_lift_pct | day_p_value | night_var_cm_diff_per_user |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 0.7359 | 0.6646 | 10.74 | 0.0057 | 3.02 | 0.0457 | -12.8500 |
| Gurugram | 0.7654 | 0.6280 | 21.88 | 1.45e-04 | 1.50 | 0.4637 | -10.4300 |
| Hyderabad | 0.7124 | 0.6449 | 10.47 | 0.0557 | -3.39 | 0.0941 | -14.2300 |
| Mumbai | 0.7681 | 0.6503 | 18.12 | 2.00e-05 | 0.93 | 0.5585 | -12.2600 |

### By Post-Launch Week (W9–W16)

| week_num | free_per_user | ctrl_per_user | lift_pct | p_value |
| --- | --- | --- | --- | --- |
| 9.00 | 0.1084 | 0.0794 | 36.57 | 0.0000 |
| 10.00 | 0.1003 | 0.0789 | 27.19 | 0.0000 |
| 11.00 | 0.0954 | 0.0851 | 12.05 | 0.0023 |
| 12.00 | 0.0904 | 0.0790 | 14.42 | 3.78e-04 |
| 13.00 | 0.0883 | 0.0801 | 10.19 | 0.0112 |
| 14.00 | 0.0917 | 0.0815 | 12.51 | 0.0017 |
| 15.00 | 0.0880 | 0.0819 | 7.47 | 0.0619 |
| 16.00 | 0.0842 | 0.0843 | -0.03 | 0.9940 |

## 6. Break-Even & Scenario Forecasting

| scenario | aov_inr | avg_discount_inr | delivery_fee_inr | rider_cost_inr | fixed_cost_sn_inr | var_cm_per_order_inr | breakeven_orders_per_store_night | volume_multiple_vs_current |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Current Blended (actual avg fee) | 475.08 | 10.84 | 11.58 | 58.00 | 2,300.00 | 48.71 | 47.22 | 1.44 |
| Current Free Delivery (₹0 fee) | 475.08 | 10.84 | 0.00 | 58.00 | 2,300.00 | 37.13 | 61.94 | 1.89 |
| Control Pricing (₹25 fee, 0 promo change) | 475.08 | 10.84 | 25.00 | 58.00 | 2,300.00 | 62.13 | 37.02 | 1.13 |
| ₹25 fee + pause NIGHT15 promo | 475.08 | 0.00 | 25.00 | 58.00 | 2,300.00 | 64.52 | 35.65 | 1.09 |
| ₹35 fee + pause NIGHT15 promo | 475.08 | 0.00 | 35.00 | 58.00 | 2,300.00 | 74.52 | 30.87 | 0.94 |
| ₹25 fee + ₹650 AOV (MOV nudge) + ₹0 promo | 650.00 | 0.00 | 25.00 | 58.00 | 2,300.00 | 103.00 | 22.33 | 0.68 |
| ₹35 fee + ₹700 AOV (MOV) + ₹0 promo | 700.00 | 0.00 | 35.00 | 58.00 | 2,300.00 | 124.00 | 18.55 | 0.57 |
| ₹35 fee + ₹700 AOV + ₹48 rider (batching) | 700.00 | 0.00 | 35.00 | 48.00 | 2,300.00 | 134.00 | 17.16 | 0.52 |
| ₹35 fee + ₹700 AOV + ₹48 rider + ₹1,800 fixed | 700.00 | 0.00 | 35.00 | 48.00 | 1,800.00 | 134.00 | 13.43 | 0.41 |
| ₹35 fee + ₹700 AOV + refund-margin-adj | 700.00 | 0.00 | 35.00 | 58.00 | 2,300.00 | 121.16 | 18.98 | 0.58 |

### City Break-Even Orders / Store-Night

| city | current_orders_per_sn | current_var_cm_per_order | current_be_orders_per_sn | fee25_be_orders_per_sn | fee35_nopromo_be_orders_per_sn | current_8wk_cm_inr |
| --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 44.96 | 49.39 | 46.60 | 36.70 | 30.70 | -17,815.72 |
| Gurugram | 23.39 | 47.68 | 48.20 | 37.50 | 31.20 | -265,379.95 |
| Hyderabad | 22.59 | 49.65 | 46.30 | 36.60 | 30.60 | -263,896.17 |
| Mumbai | 40.06 | 48.01 | 47.90 | 37.30 | 31.10 | -84,421.58 |

## 7. Annualized Strategic Policy Comparison (`8-wk × 6.5`)

| policy | 8wk_night_cm_inr | annualized_cm_inr |
| --- | --- | --- |
| Status Quo (50/50 free/₹25, 16 stores) | -631,513.43 | -4,104,837.29 |
| Roll Out Free Delivery to 100% (16 stores) | -892,315.77 | -5,800,052.48 |
| End Free Delivery (₹25 for 100%, 16 stores) | -368,265.53 | -2,393,725.92 |
| Shrink to BLR+MUM only (8 stores, ₹25 fee) | 69,350.33 | 450,777.13 |
| Pause Night Delivery Completely | 0.00 | 0.00 |
