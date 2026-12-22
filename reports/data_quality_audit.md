# Data-Quality Audit Report (Day 2 — Actual Calculated Counts)

Generated automatically by `python -m src.data.clean_pipeline`. All numbers are computed directly from raw and processed data.

## 1. Master Issue Summary

| Issue | Before Cleaning | Fixed / Removed | Remaining | Treatment |
|---|---:|---:|---:|---|
| Exact duplicate rows (`orders.csv`) | 1,133 | 1,133 | 0 | Removed via `order_id` deduplication after city + IST standardization. |
| Semantic-only duplicate `order_id` rows | 2,569 | 2,569 | 0 | Same `order_id` differing only in city spelling and/or UTC vs IST timestamp format; 0 business-field conflicts post-standardization. |
| **Total duplicate `order_id` rows** | **3,702** | **3,702** | **0** | Breakdown: 3,562 real non-refund + 17 test + 123 refund rows. Deterministic tie-break prefers `app`. |
| Inconsistent city spellings (`orders.csv`) | 13 variants (102,359 rows) | 102,359 rows mapped | 0 non-canonical (4 cities) | Explicit `CITY_MAPPING` (`BLR`/`Bangalore`/`bengaluru ` → `Bengaluru`, `Bombay`/`mumbai` → `Mumbai`, `Gurgaon`/`gurugram` → `Gurugram`, `Hyd`/`hyderabad ` → `Hyderabad`). Raw `city_raw` preserved. |
| UTC (`Z`) stamped timestamps (`orders.csv`) | 102,224 raw rows | 102,224 converted to IST | 0 naive/UTC in canonical col | Verified `legacy_pos` = UTC, `app` = naive IST. Converted to tz-aware `Asia/Kolkata` (`created_at_ist`); raw values and `had_utc_in_raw` preserved. |
| Invalid / unparseable timestamps | 0 | 0 | 0 | Strict ISO-8601 / `%Y-%m-%d %H:%M:%S` parsing with hard failure on errors. |
| Test orders (`is_test == True` / `C_TEST_QA`) | 917 raw rows (900 unique) | 900 moved to exclusion table | 0 in `orders_clean` | Exact match between `is_test=True`, `customer_id=C_TEST_QA`, `order_id=T*`, and `gmv=1.0`. Retained in `data/processed/excluded_test_orders.*`. |
| Refund negative GMV rows (`-R` suffix) | 10,128 raw rows (10,005 unique) | 123 dups removed; 10,005 retained | 10,005 in `order_refunds_clean` | Legitimate negative refunds (20%–100% of parent GMV, +6h lag). Separated cleanly to prevent double-counting; linked via `parent_order_id`. |
| Missing `promo_code` (`orders_clean`) | 280,899 raw | 0 imputed | 267,070 | Legitimate null when no promo applied (`discount == 0`). Not filled. |
| Missing `delivered_minutes` (`orders_clean`) | 18,921 raw | 0 imputed | 8,661 (all `CANCELLED`) | Expected null for `CANCELLED` (and `REFUNDED`). **0 nulls** on `DELIVERED` orders. |
| Customer FK orphans (real orders) | 917 (100% test) | 917 excluded with test orders | 0 in `orders_clean` | Every real order maps to a valid `customers.customer_id`. |
| Store / Rider FK orphans | 0 | 0 | 0 | All dimension keys matched; 0 city mismatches across tables. |
| Invalid numeric values (real orders) | 0 | 0 | 0 | `gmv > 0`, `0 <= discount <= gmv`, `delivery_fee ∈ {0,15,25}`, `promised_minutes ∈ {10,15}`, `delivered_minutes > 0` for delivered. |

## 2. Row-Count Reconciliation (`orders.csv`)

| Stage / Output Table | Rows | Columns | Notes |
|---|---:|---:|---|
| Raw `orders.csv` | 340,249 | 15 | Untouched source file verified by SHA-256 |
| Interim `orders_standardized_pre_dedup` | 340,249 | 24 | City + IST standardized, pre-deduplication |
| After `order_id` deduplication | 336,547 | 26 | Removed 3,702 duplicate rows |
| → `data/processed/orders_clean` | 325,642 | 27 | `DELIVERED`: 316,981 · `CANCELLED`: 8,661 |
| → `data/processed/order_refunds_clean` | 10,005 | 27 | Unique `-R` refund rows (100% matched to delivered parent) |
| → `data/processed/excluded_test_orders` | 900 | 28 | Unique QA test orders (`is_test=True`) |
| **Reconciliation Check** | **340,249** | — | Equals raw `orders.csv` (PASS) |

## 3. Dimension Tables (Original vs Cleaned)

| Table | Raw Rows | Clean Rows | Columns (Raw → Clean) | Duplicate PKs | City Variants |
|---|---:|---:|---|---:|---|
| `customers` | 42,000 | 42,000 | 3 → 4 | 0 | 0 changed |
| `stores` | 28 | 28 | 3 → 4 | 0 | 0 changed |
| `riders` | 240 | 240 | 2 → 3 | 0 | 0 changed |
| `experiment_assignment` | 42,000 | 42,000 | 3 → 3 | 0 | N/A |
| `cost_rider_by_hour` | 24 | 24 | 2 → 2 | 0 | N/A |

## 4. Numeric & Logical Sanity Checks (`orders_clean`)

- `gmv` range: `[53.51, 4088.40]` (negative count: 0)
- `discount > gmv` violations: 0
- `delivered_minutes` null on `DELIVERED`: 0
- `delivered_minutes` non-null on `CANCELLED`: 0
- Night orders placed pre-launch (`< 2026-09-28 00:00 IST`): 0
- Orders placed in hour `04` IST (04:00–04:59 IST): 0
- Refund rows linked to valid parent (`parent_order_id`): 10,005 / 10,005
- Refund GMV ratio (`-refund_gmv / parent_gmv`): min `0.2000`, median `0.6000`, max `1.0000` (full: 66, partial: 9939)
- Refund lag hours: min `6.00`, max `6.00`

## 5. Raw File Integrity

- SHA-256 verification before pipeline execution: **PASS**
- No files in `data/raw/` were written to or modified.
