# Data Dictionary — Cleaned Processed Datasets (`data/processed/`)

All processed tables are written in both **Parquet** (preferred for Python/Pandas — preserves exact types and `Asia/Kolkata` timezone metadata) and **CSV** (ISO-8601 timestamps with explicit `+05:30` offset).

## 1. `orders_clean.{parquet,csv}`

Unique real non-refund orders (`DELIVERED` and `CANCELLED`). Excludes duplicates and QA test orders. Refund rows are stored separately in `order_refunds_clean` to prevent double-counting.

| Column | Type | Description |
|---|---|---|
| `order_id` | string (PK) | Unique order identifier (`O*`). |
| `customer_id` | string (FK) | References `customers_clean.customer_id`. |
| `store_id` | string (FK) | References `stores_clean.store_id`. |
| `rider_id` | string (FK) | References `riders_clean.rider_id`. |
| `city_clean` | string | Canonical city (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`). |
| `city_raw` | string | Original city string from the retained raw row (audit trail). |
| `created_at_ist` | timestamptz (`Asia/Kolkata`) | Canonical order placement timestamp in IST. |
| `order_date_ist` | string (`YYYY-MM-DD`) | Calendar date in IST. |
| `hour_ist` | int64 | Hour of day in IST (`0..23`). |
| `is_night` | bool | `True` for `00:00:00`–`03:59:59 IST` (`hour_ist < 4`). `04:00:00 IST` is `False`. |
| `since_launch` | bool | `True` for `created_at_ist >= 2026-09-28 00:00:00+05:30`. |
| `created_at_raw` | string | Original `created_at` string from retained row (audit trail). |
| `timestamp_source_tz` | string | `UTC` (from `legacy_pos`) or `IST` (from `app`) on retained row. |
| `source_system` | string | Retained row's source (`app` preferred deterministically over `legacy_pos`). |
| `status` | string | `DELIVERED` or `CANCELLED`. |
| `gmv` | float64 | Gross Merchandise Value in INR (positive). |
| `discount` | float64 | Promotional discount in INR (`0.0` to `75.0`, always `<= gmv`). |
| `delivery_fee` | float64 | Delivery fee charged in INR (`0.0`, `15.0`, or `25.0`). |
| `promo_code` | string (nullable) | `SAVE15`, `NIGHT15`, or null when no promo used. |
| `promised_minutes` | int64 | Delivery promise SLA (`10` or `15` minutes). |
| `delivered_minutes` | float64 (nullable) | Actual delivery time in minutes; null only on `CANCELLED` orders. |
| `is_test` | bool | Always `False` in `orders_clean`. |
| `was_duplicate_in_raw` | bool | `True` if this `order_id` appeared more than once in raw `orders.csv`. |
| `raw_row_count` | int64 | Number of raw rows observed for this `order_id` (1 or 2). |
| `had_utc_in_raw` | bool | `True` if *any* raw row for this `order_id` had a UTC `Z` timestamp. |
| `seen_source_systems` | string | Sorted pipe-delimited source systems seen in raw data (e.g., `app\|legacy_pos`). |
| `has_refund_record` | bool | `True` if a linked row exists in `order_refunds_clean`. |

## 2. `order_refunds_clean.{parquet,csv}`

Unique legitimate negative refund transactions (`-R` suffix).

| Column | Type | Description |
|---|---|---|
| `refund_order_id` | string (PK) | Original refund row identifier (`O*-R`). |
| `parent_order_id` | string (FK, unique) | Derived by stripping `-R`; links 1:1 to a `DELIVERED` row in `orders_clean`. |
| `customer_id`, `store_id`, `rider_id` | string (FK) | Verified identical to parent order. |
| `city_clean`, `city_raw` | string | Canonical and original city spelling. |
| `refunded_at_ist` | timestamptz (`Asia/Kolkata`) | Refund transaction timestamp in IST. |
| `refund_date_ist` | string | Refund calendar date in IST. |
| `refund_hour_ist` | int64 | Refund hour in IST (`0..23`). |
| `parent_created_at_ist` | timestamptz (`Asia/Kolkata`) | Parent order placement timestamp (for attribution without shifting refund time). |
| `parent_status` | string | Always `DELIVERED`. |
| `parent_is_night` | bool | Whether the *parent order* was placed during night hours (`00:00–03:59 IST`). |
| `parent_since_launch` | bool | Whether the *parent order* was placed on/after `2026-09-28 00:00 IST`. |
| `refund_lag_hours` | float64 | Hours between parent order and refund timestamp (`6.0` for all records). |
| `status` | string | Always `REFUNDED`. |
| `refund_gmv` | float64 | Negative INR refund amount (preserved as negative!). |
| `parent_gmv` | float64 | Parent order's positive GMV (reference for ratio/QA). |
| `discount`, `delivery_fee` | float64 | Always `0.0` on refund rows. |
| `created_at_raw`, `timestamp_source_tz`, `source_system`, lineage cols | mixed | Same audit/lineage columns as `orders_clean`. |

## 3. `excluded_test_orders.{parquet,csv}`

Unique QA/test orders excluded from `orders_clean` and preserved for auditability (`is_test == True`, `customer_id == C_TEST_QA`, `order_id == T*`, `gmv == 1.0`). Adds `is_test_excluded` (bool) and `test_exclusion_reason` (string).

## 4. Dimension & Cost Tables (`data/processed/`)

- `customers_clean`: `customer_id` (PK), `city`, `city_clean`, `signup_date` (`YYYY-MM-DD`).
- `stores_clean`: `store_id` (PK), `city`, `city_clean`, `night_enabled` (bool).
- `riders_clean`: `rider_id` (PK), `city`, `city_clean`.
- `experiment_assignment_clean`: `customer_id` (PK/FK), `experiment_group` (`free_delivery` | `control`), `assigned_at` (`2026-09-28`).
- `cost_rider_by_hour_clean`: `hour` (PK, `0..23` IST), `rider_cost_per_order` (float INR).
- `cost_sheet.json`: Exact copy of cost assumptions JSON (`gross_margin_on_goods`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr`).
