# DECISIONS — Data Engineering & Cleaning Log

Every non-obvious decision below records: **what the issue was → why it mattered → what we changed → why this approach → what could go wrong otherwise.**

## D-001: Mixed UTC and Naive IST Timestamps (`created_at`)

- **Issue:** `orders.csv` mixes two timestamp formats:
  - `legacy_pos` (102,224 raw rows): ISO-8601 UTC ending in `Z` (`2026-08-03T01:39:24Z`).
  - `app` (238,025 raw rows): naive strings (`2026-08-03 07:09:24`).
- **Evidence:** Direct duplicate order pairs (e.g., `O0000129`) show `app` is **exactly +05:30:00 ahead** of `legacy_pos`. Furthermore, after converting `legacy_pos` to IST, the hourly distributions of `legacy_pos` and `app` match identically (trough at 05:00 IST, peak at 19:00–20:00 IST, exact start `2026-08-03 06:00 IST`).
- **Decision:** Parse `Z` timestamps as UTC and convert to `Asia/Kolkata`; localize naive `app` timestamps directly to `Asia/Kolkata`. Hard-fail if any unexpected format or `source_system` mismatch appears. Preserve `created_at_raw`, `timestamp_source_tz`, and `had_utc_in_raw`.
- **Why it matters:** Without conversion, ~30% of orders sit in the wrong hour/date — corrupting night vs day share, post-launch cutoffs, and hourly rider cost joins (`₹58` vs `₹34`).

## D-002: Night-Order Boundary (`00:00–04:00 IST`)

- **Issue:** Avoid off-by-one classification at `04:00:00 IST`.
- **Decision:** `is_night = (hour_ist >= 0) & (hour_ist < 4)` (i.e., `00:00:00` through `03:59:59 IST`). `04:00:00 IST` is explicitly `DAY`.
- **Why it matters:** Matches the business brief strictly. Verified with unit tests on `23:59:59`, `00:00:00`, `03:59:59`, `04:00:00`, and `04:00:01`. In the actual data, non-refund orders have `0` rows in hour `04` (stores reopen at `06:00`).

## D-003: Exact + Semantic Duplicate Deduplication (`order_id`)

- **Issue:** Naive `df.drop_duplicates()` removes only **1,133** exact duplicate rows, missing **2,569** semantic duplicates where the same `order_id` was logged twice with different city spellings (`1,739` non-refund + `55` refund pairs) and/or different timestamp formats/source systems (`1,497` non-refund + `50` refund pairs).
- **Decision:** Standardize `city` and `created_at_ist` **first**, verify **0 business-field conflicts** across all 13 core columns within each `order_id`, then deduplicate on `order_id` with a deterministic tie-break preferring `app` over `legacy_pos`. Record `was_duplicate_in_raw`, `raw_row_count`, `had_utc_in_raw`, and `seen_source_systems`.
- **Why it matters:** Prevents double-counting **2,569** orders/refunds and inflating GMV, order counts, and repeat rates. Total removed = **3,702** (`3,562` real non-refund + `17` test + `123` refund).

## D-004: City Name Standardization

- **Issue:** `orders.csv` contains **13** unique raw city strings (**102,359** non-canonical rows), including abbreviations (`BLR`, `Hyd`), legacy names (`Bangalore`, `Bombay`, `Gurgaon`), lowercase, and trailing whitespace (`bengaluru `, `hyderabad `).
- **Decision:** Apply an explicit, fail-fast `CITY_MAPPING` (`strip().lower()` → 4 canonical names matching dimension tables: `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`). Unknown values raise `ValueError`. Preserve `city_raw`.
- **Why it matters:** Prevents city-level KPIs from splitting Bengaluru into 4 rows or Mumbai into 3 rows. Post-mapping check shows **0** city mismatches against `customers`, `stores`, and `riders`.

## D-005: Refund Rows (`-R` Suffix & Negative GMV)

- **Issue:** `questions.md` describes refunds as separate negative rows *"linked by `order_id`"*. In the actual CSV, refund rows have `order_id` ending in `-R` (e.g., `O0306630-R` → `O0306630`), negative `gmv` (`20%`–`100%` of parent GMV; 66 full, 9,939 partial), `discount = 0`, `delivery_fee = 0`, `delivered_minutes = NaN`, and occur exactly `+6.00` hours after the parent `DELIVERED` order.
- **Decision:** Keep all **10,005** unique negative refund rows untouched in value inside a dedicated table `order_refunds_clean`, deriving `parent_order_id` by stripping `-R`. Add `has_refund_record` on `orders_clean` (boolean only, no GMV adjustment baked in).
- **Why it matters:** Never deletes legitimate negative transactions, prevents `orders_clean` order counts from mixing orders and refund adjustments, eliminates naive exact-join misses, and prevents double-counting during Day 3 net GMV / margin calculations.

## D-006: Test Orders (`is_test == True`)

- **Issue:** **917** raw rows (**900** unique `order_id`s, **17** duplicate rows) are flagged `is_test == True`. Every single one also has `customer_id == "C_TEST_QA"`, `order_id` starting with `"T"`, and `gmv == 1.0`. These account for **100%** of customer FK orphans (917/917). Some also have `discount` up to `75.0` (`discount > gmv`).
- **Decision:** Do not silently drop them; move unique test orders to `data/processed/excluded_test_orders` with an explicit `test_exclusion_reason` column. Zero test orders exist in `orders_clean`.
- **Why it matters:** Prevents bogus `₹1` GMV orders and fake discounts from distorting AOV, order counts, and contribution margin, while remaining fully auditable.

## D-007: Missing Values (No Fabrication)

- **Issue:** `promo_code` is null on 82.56% of raw rows (`267,070` rows in `orders_clean`); `delivered_minutes` is null on `18,921` raw rows (`8,661` in `orders_clean`).
- **Decision:** Leave both as genuine nulls. `promo_code` is null precisely when `discount == 0`. `delivered_minutes` is null precisely on `CANCELLED` (and `REFUNDED`) rows — **0 nulls** on `DELIVERED` orders.
- **Why it matters:** Imputing `0` into `delivered_minutes` would falsely classify cancelled orders as instant deliveries.

## D-008: Storage Format & Minimal Dependencies

- **Decision:** Save processed datasets in both **Parquet** (preserves exact `Asia/Kolkata` timezone & nullable dtypes natively) and **CSV** (human-readable ISO-8601 with explicit `+05:30`). Installed only `pandas`, `pyarrow`, `pytest` (plus their transitive dependencies) — no dashboard or ML packages yet.
- **Note on Python version:** Local environment runs Python `3.14.6` with `pandas 3.1.2`, `pyarrow 27.0.0`, `pytest 9.2.0`.

## D-009: Unresolved Assumptions / Open Questions for Day 3

- None blocking Day 2. In Day 3, we will confirm whether Question 10 expects total removed duplicate rows (`3,702`) or real non-refund duplicates only (`3,562`) — we report the full breakdown explicitly.

## D-010: Pre-Day-3 Cleaning Integrity Review (Verified — No Pipeline Rewrite Required)

Before starting Day 3, all 5 integrity checks and the existing 13-test pytest suite (`13 passed in 2.46s`) were executed against the cleaned outputs without modifying `src/data/`:

1. **Deterministic duplicate resolution & `app` preference:**
   - Verified across all `3,702` duplicate `order_id` groups (`7,404` raw rows; max `raw_row_count = 2`): `1,845` are `app|app` (`892` differ in `city_raw`, `0` differ in `created_at_raw`), `1,547` are `app|legacy_pos` (`1,547/1,547` retained `app` with `had_utc_in_raw = True`), and `310` are `legacy_pos|legacy_pos`.
   - **0** duplicate groups have any conflict across all 13 business columns post-standardization.
   - **Lineage caveat:** Because `app` is preferred over `legacy_pos` on `1,547` mixed pairs, post-dedup `source_system == 'legacy_pos'` is `100,367` rather than raw UTC (`Z`) count **`102,224`**. Therefore, **Q11 must always count raw `orders.csv`**, not deduplicated rows.

2. **Interpretation of the exact `+6.00`-hour refund lag:**
   - Every single refund (`10,005 / 10,005`) occurs exactly `+21,600` seconds (`+6.00h`) after its parent order's `created_at_ist` (likely a synthetic/batch settlement lag in dataset generation).
   - **Critical attribution rule:** Using `refunded_at_ist` instead of `parent_created_at_ist` causes severe misclassification:
     - All `1,357 / 1,357` refunds for night orders (`00:00–03:59 IST`) land in `06:00–09:59 IST` (falsely looking like day!).
     - `2,946` refunds for evening day orders (`18:00–23:59 IST`) land in `00:00–03:59 IST` (falsely looking like night!).
     - `33` refunds for pre-launch orders (`2026-09-27 18:00–23:59 IST`) land on `2026-09-28` (falsely looking post-launch!).
     - `3,845` refunds cross midnight onto the next calendar date.
   - **Rule adopted for Day 3+:** All order-attributed refund metrics (Q2 net GMV, Q9 refund rate, refund-adjusted CM sensitivity) strictly attribute refunds to the parent order using `parent_created_at_ist`, `parent_is_night`, and `parent_since_launch` — never `refunded_at_ist`.

3. **Financial meaning & granularity of all cost fields:**
   - `gross_margin_on_goods = 0.22`: order-level rate applied to `(gmv - discount)`.
   - `delivery_fee`: order-level fee added to net revenue (`₹15` pre-launch/day for all users; post-launch night = `₹25` control, `₹0` `free_delivery`).
   - `packaging_cost_per_order = ₹7.0`: order-level variable cost.
   - `rider_cost_per_order`: order-level variable cost keyed by IST hour (`₹58` hrs `0–3`, `₹42` hrs `4–5` & `22–23`, `₹34` hrs `6–21`).
   - `night_store_cost_per_store_per_night_inr = ₹2,300.0`: fixed **store-night** cost for each of the `16` `night_enabled = True` stores across all `56` nights since launch (`2026-09-28` to `2026-11-22` IST inclusive = `896` store-nights = `₹2,060,800` total). Confirmed `0` night orders came from day-only stores and `0` store-nights had 0 delivered orders in this dataset; we still build the explicit `16 × 56` store-night grid so zero-order nights are always accounted for structurally.
   - **Decision for Q6/Q7 CM reporting:** Primary answer strictly implements `cost_sheet.json` (`Net revenue = 0.22 * (GMV - discount) + delivery_fee` minus rider, packaging, and night-store costs on delivered orders). We also report a **refund-adjusted CM sensitivity** alongside it (deducting `0.22 * |refund_gmv|` lost gross margin on refunded goods, and separately checking full cash-impact `1.00 * |refund_gmv|`) for complete CFO transparency.

4. **Join multiplication check:**
   - Starting from `orders_clean` (`325,642` rows), sequential `LEFT JOIN`s to `order_refunds_clean` (on `parent_order_id`), `stores_clean`, `customers_clean`, `riders_clean`, `cost_rider_by_hour_clean` (on `hour_ist`), and `experiment_assignment_clean` produce **`delta = 0`** at every step (`325,642` rows throughout).
   - `parent_order_id` is unique in `order_refunds_clean`; naive join on `order_id == refund_order_id` yields `0` matches.
   - Promotions (`promo_code`, `discount`) are inline on `orders_clean` (no separate promo table to fan out).

5. **Experiment assignment integrity:**
   - `experiment_assignment_clean` has `42,000` rows, `42,000` unique `customer_id`s, exact 1:1 set equality with `customers_clean`, `0` nulls, valid values only (`free_delivery`: `21,098`, `control`: `20,902`), all `assigned_at == 2026-09-28`.
   - Verified 100% treatment fidelity: post-launch night delivered orders show `delivery_fee = ₹0` on `15,754 / 15,754` `free_delivery` orders and `₹25` on `13,589 / 13,589` `control` orders (`₹15` for all day and pre-launch orders across both groups).

**Conclusion:** Cleaning pipeline is **verified clean — no rewrite needed.** Ready for Day 3+.
