# Dataset Inventory — Zippto Night Owl (`v1.1`)

Source archive: `data/raw/zippto_night_owl_v1.1.zip` (9,098,609 bytes, SHA-256 recorded in `data/raw_checksums.sha256`).  
Raw files are extracted read-only into `data/raw/` and never modified.

## 1. Archive Contents

| Filename | Format | Rows | Columns | Size (bytes) | Exact Dup Rows | Primary Key Candidate |
|---|---|---:|---:|---:|---:|---|
| `orders.csv` | CSV | 340,249 | 15 | 36,922,116 | 1,133 | `order_id` *(after dedup; 336,547 unique)* |
| `customers.csv` | CSV | 42,000 | 3 | 1,172,579 | 0 | `customer_id` |
| `stores.csv` | CSV | 28 | 3 | 628 | 0 | `store_id` |
| `riders.csv` | CSV | 240 | 2 | 4,094 | 0 | `rider_id` |
| `experiment_assignment.csv` | CSV | 42,000 | 3 | 1,260,629 | 0 | `customer_id` |
| `cost_rider_by_hour.csv` | CSV | 24 | 2 | 208 | 0 | `hour` (0–23 IST) |
| `cost_sheet.json` | JSON | — | 4 keys | 324 | — | Key-value config |
| `questions.md` | Markdown | — | — | 1,811 | — | Matches `docs/zippto_12_questions.txt` |
| `README.md` | Markdown | — | — | 810 | — | Dataset release notes (`v1.1`) |

> **Note:** Initial expectations estimated ~300,000 orders. Actual `orders.csv` contains **340,249 raw rows** (325,642 unique real non-refund orders, 900 unique test orders, 10,005 unique refund rows, and 3,702 duplicate rows) spanning exactly **16 weeks** (3 August 2026 to 22 November 2026 IST; refund timestamps extend to 23 November 2026 05:03:47 IST because refunds occur 6 hours after parent orders).

## 2. Actual Schemas & Column Profiles

### `orders.csv` (340,249 rows × 15 cols)

| Column | Inferred Type | Nulls | Unique (non-null) | Type / Role | Key Observed Values / Range |
|---|---|---:|---:|---|---|
| `order_id` | string | 0 | 336,547 | PK candidate (after dedup) | `O*` (real), `T*` (test), `O*-R` (refunds) |
| `customer_id` | string | 0 | 40,403 | FK → `customers.customer_id` | `C000000`..`C041999`, plus `C_TEST_QA` (917 rows) |
| `store_id` | string | 0 | 28 | FK → `stores.store_id` | `SBEN00..06`, `SMUM00..06`, `SGUR00..06`, `SHYD00..06` |
| `rider_id` | string | 0 | 240 | FK → `riders.rider_id` | `RBEN000..059`, etc. |
| `city` | string | 0 | 13 | Categorical (messy) | 4 cities with 13 spelling/case/whitespace variants |
| `created_at` | string | 0 | 333,070 | Mixed timestamp (UTC `Z` & naive IST) | `2026-08-03` to `2026-11-23` |
| `source_system` | string | 0 | 2 | Categorical | `app` (238,025), `legacy_pos` (102,224) |
| `status` | string | 0 | 3 | Categorical | `DELIVERED` (321,328), `REFUNDED` (10,128), `CANCELLED` (8,793) |
| `gmv` | float | 0 | 105,242 | Numeric (INR) | Min `-3166.67` (refunds), median `501.25`, max `4088.40` |
| `discount` | float | 0 | 5,120 | Numeric (INR) | `0.0` to `75.0` (0 on 280,899 rows) |
| `delivery_fee` | float | 0 | 3 | Numeric (INR) | `0.0`, `15.0`, `25.0` |
| `promo_code` | string | 280,899 (82.56%) | 2 | Categorical (nullable) | `SAVE15` (53,726), `NIGHT15` (5,624) |
| `promised_minutes` | int | 0 | 2 | Numeric (mins) | `10`, `15` |
| `delivered_minutes` | float | 18,921 (5.56%) | 24 | Numeric (mins, nullable) | `4.0` to `27.0` (null only on `REFUNDED`/`CANCELLED`) |
| `is_test` | bool | 0 | 2 | Flag | `False` (339,332), `True` (917) |

### `customers.csv` (42,000 rows × 3 cols)

| Column | Type | Nulls | Unique | Notes |
|---|---|---:|---:|---|
| `customer_id` | string | 0 | 42,000 | Unique PK (`C000000`–`C041999`) |
| `city` | string | 0 | 4 | Clean: `Bengaluru` (14,374), `Mumbai` (12,641), `Gurugram` (7,527), `Hyderabad` (7,458) |
| `signup_date` | date string | 0 | 400 | `2025-06-30` to `2026-08-03` |

### `stores.csv` (28 rows × 3 cols)

| Column | Type | Nulls | Unique | Notes |
|---|---|---:|---:|---|
| `store_id` | string | 0 | 28 | Unique PK (7 stores per city) |
| `city` | string | 0 | 4 | Clean canonical names |
| `night_enabled` | bool | 0 | 2 | 4 `True` + 3 `False` per city (16 night-enabled stores total) |

### `riders.csv` (240 rows × 2 cols)

| Column | Type | Nulls | Unique | Notes |
|---|---|---:|---:|---|
| `rider_id` | string | 0 | 240 | Unique PK (60 riders per city) |
| `city` | string | 0 | 4 | Clean canonical names |

### `experiment_assignment.csv` (42,000 rows × 3 cols)

| Column | Type | Nulls | Unique | Notes |
|---|---|---:|---:|---|
| `customer_id` | string | 0 | 42,000 | Unique PK, exact 1:1 set match with `customers.csv` |
| `experiment_group` | string | 0 | 2 | `free_delivery` (21,098), `control` (20,902) |
| `assigned_at` | date string | 0 | 1 | Single value: `2026-09-28` |

### `cost_rider_by_hour.csv` (24 rows × 2 cols)

| Column | Type | Nulls | Unique | Notes |
|---|---|---:|---:|---|
| `hour` | int | 0 | 24 | Complete `0..23` IST |
| `rider_cost_per_order` | float | 0 | 3 | `58.0` (hours 0–3), `42.0` (hours 4–5, 22–23), `34.0` (hours 6–21) |

### `cost_sheet.json`

```json
{
  "gross_margin_on_goods": 0.22,
  "packaging_cost_per_order": 7.0,
  "night_store_cost_per_store_per_night_inr": 2300.0,
  "notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."
}
```

> **Note:** There are no separate `promotions.csv` or `refunds.csv` files; promotions (`promo_code`, `discount`) and refunds (`status == "REFUNDED"`, `order_id` ending in `-R`, negative `gmv`) are embedded inside `orders.csv`.
