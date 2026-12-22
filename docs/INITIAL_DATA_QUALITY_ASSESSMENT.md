# Initial Data-Quality Assessment (Pre-Cleaning)

Generated from read-only inspection of `data/raw/` via `src/data/profile_raw.py` (`reports/raw_profile.json`). No raw files were modified.

## Summary of Findings

| Issue Category | Table | Actual Pre-Cleaning Count | Severity | Evidence / Details |
|---|---|---:|---|---|
| **Exact duplicate rows** | `orders.csv` | **1,133** | High | Full-row duplicates (`1,091` non-refund, `42` refund). |
| **Semantic duplicate `order_id`s** | `orders.csv` | **2,569** *(total `order_id` dups = **3,702**)* | Critical | Same `order_id` logged twice with different `city` spelling (`1,739` non-refund, `55` refund pairs) and/or different `source_system` + UTC vs IST `created_at` (`1,497` non-refund, `50` refund pairs). Zero conflicts remain on any business field after city + IST standardization. |
| **Inconsistent city names** | `orders.csv` | **13 raw values** (should be 4); **102,359 rows** non-canonical | High | Non-canonical variants: `Bombay` (15,687), `mumbai` (15,577), `bengaluru ` (11,624), `Bangalore` (11,578), `BLR` (11,501), `Gurgaon` (9,228), `gurugram` (9,088), `hyderabad ` (9,041), `Hyd` (9,035). Dimensions (`customers`, `stores`, `riders`) already use the 4 canonical names. |
| **Mixed UTC and IST timestamps** | `orders.csv` | **102,224 raw rows** stamped UTC (`Z`); **238,025** naive IST | Critical | `legacy_pos` (102,224 rows) uses ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`). `app` (238,025 rows) uses naive IST (`YYYY-MM-DD HH:MM:SS`). Confirmed by duplicate pairs (e.g., `O0000129`: `07:09:24` vs `01:39:24Z`, exact +05:30 offset) and matching hourly curves. |
| **Invalid / unparseable timestamps** | `orders.csv` | **0** | OK | 0 parse failures across all 340,249 rows. |
| **Test orders & customer FK orphans** | `orders.csv` | **917 raw rows** (**900 unique** `order_id`s, 17 dup rows) | High | Exact 1-to-1 match with `is_test == True`, `order_id` prefix `T`, `customer_id == "C_TEST_QA"`, and `gmv == 1.0`. Accounts for 100% of customer FK orphans (917/917). No other test-order signatures found in `is_test == False`. |
| **Negative GMV (refund rows)** | `orders.csv` | **10,128 raw rows** (**10,005 unique**) | Expected (Handle carefully) | 100% have `status == "REFUNDED"`, `order_id` suffix `-R`, negative `gmv` (`20%`–`100%` of parent order GMV; 66 full, 9,939 partial), `discount == 0`, `delivery_fee == 0`, `delivered_minutes == NaN`, `is_test == False`. Occur exactly +6.00 hours after parent `DELIVERED` order. Must NOT be deleted. |
| **Missing values: `promo_code`** | `orders.csv` | **280,899** (82.56%) | Expected | Blank/null whenever `discount == 0.0`. `NIGHT15` used only at night; `SAVE15` used only during day. |
| **Missing values: `delivered_minutes`** | `orders.csv` | **18,921** (5.56%) | Expected | Null only for `REFUNDED` (10,128) and `CANCELLED` (8,793) rows. **0 nulls** on `DELIVERED` orders. |
| **Invalid numeric values (real orders)** | `orders.csv` | **0** | OK | On real non-refund orders: `gmv` in `[53.51, 4088.40]`, `discount <= gmv` (0 violations), `delivery_fee` in `{0, 15, 25}`, `promised_minutes` in `{10, 15}`, `delivered_minutes` in `[4, 27]` for delivered. (Test orders intentionally have `gmv=1.0`, `discount` up to `75.0`.) |
| **Invalid delivery statuses** | `orders.csv` | **0** | OK | Only `DELIVERED`, `CANCELLED`, `REFUNDED`. |
| **Store / Rider FK orphans** | `orders.csv` | **0** | OK | All `store_id` and `rider_id` values exist in dimension tables. |
| **Duplicate dimension PKs** | `customers`, `stores`, `riders`, `experiment_assignment`, `cost_rider_by_hour` | **0** | OK | Every dimension table is clean and PK-unique. |
| **Unexpected experiment groups** | `experiment_assignment.csv` | **0** | OK | Only `free_delivery` (21,098) and `control` (20,902), all `assigned_at == 2026-09-28`. |
| **Invalid dates in dimensions** | `customers`, `experiment_assignment` | **0** | OK | `signup_date` in `2025-06-30` to `2026-08-03`; `assigned_at` = `2026-09-28`. |

## Key Conflict / Clarification Note

- `docs/zippto_12_questions.txt` says refunds are *"linked by `order_id`"*. In the actual data, refund rows carry a `-R` suffix (`O0306630-R` → `O0306630`). No ambiguity exists (10,005 / 10,005 match uniquely), and we document this explicitly in `DECISIONS.md`.
- Question 10 asks: *"How many duplicate order rows did you remove?"* Because `orders.csv` mixes non-refund order rows and refund rows, we document all granular counts (total `3,702` = `3,579` non-refund [`3,562` real + `17` test] + `123` refund; exact-row `1,133` + semantic-only `2,569`) so there is zero ambiguity during Day 3 analysis.
