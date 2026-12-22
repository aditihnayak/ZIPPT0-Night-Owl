# Requirements Checklist & The 12 Business Questions

Source: `docs/zippto_12_questions.txt` (identical to `data/raw/questions.md`).

## 1. Mandatory Business Definitions

- **Night order:** Placed between `00:00:00` and `03:59:59` **IST** (`hour_ist < 4`). `04:00:00 IST` and all other hours are **day**.
- **Since launch:** Placed on or after **`2026-09-28 00:00:00 IST`** (Week 9 launch).
- **Cleaned data basis:** Delivered orders only (where specified), duplicates removed, test orders excluded, city spellings standardized, timestamps in canonical IST, refunds preserved as separate negative rows linked to parent `order_id` (via stripping `-R`).
- **Cost sources:** `cost_sheet.json` (`22%` gross margin on `GMV - discount`, plus `delivery_fee`, `₹7` packaging/order, `₹2,300` per night-enabled store per night since launch including 0-order store-nights) and `cost_rider_by_hour.csv` (hourly rider cost per order in IST).

## 2. The 12 Business Questions (To Be Answered Starting Day 3+)

> **Status today (Day 1 + Day 2):** Catalogued only. **NOT computed yet** per project scope rules.

| # | Business Question | Key Tables / Fields Needed | Scope | Status |
|---:|---|---|---|---|
| 1 | How many **delivered orders** are there after cleaning (all 16 weeks)? | `orders_clean` (`status == DELIVERED`, `is_test == False`) | All 16 weeks | **Done** (`316,981`) |
| 2 | What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities. | `orders_clean`, `order_refunds_clean` | Since launch, delivered | **Done** (BLR > MUM > GUR > HYD) |
| 3 | What **share of orders** since launch are night orders (%)? | `orders_clean` (`is_night`, `since_launch`) | Since launch, delivered | **Done** (`16.89%`) |
| 4 | What is the **average order value** (GMV) of night orders and of day orders since launch? | `orders_clean` (`gmv`, `is_night`) | Since launch, delivered | **Done** (`₹475.08` vs `₹575.30`) |
| 5 | What is the **on-time %** (delivered within promised minutes) for night and for day orders since launch? | `orders_clean` (`delivered_minutes <= promised_minutes`) | Since launch, delivered | **Done** (`80.31%` vs `66.58%`*) |
| 6 | What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)? | `orders_clean`, `stores`, `cost_sheet.json`, `cost_rider_by_hour.csv` | Since launch, delivered | **Done** (`−₹21.52` vs `+₹97.17`) |
| 7 | Which **city** has the most negative contribution margin per night order? | Same as Q6, grouped by `city_clean` | Since launch, night, delivered | **Done** (`Hyderabad`, `−₹52.14`) |
| 8 | What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more? | `orders_clean` (`customer_id`, `is_night`) | Since launch, delivered | **Done** (`85.72%`) |
| 9 | What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch? | `orders_clean`, `order_refunds_clean` | Since launch, delivered | **Done** (`2.72%` vs `1.81%`) |
| 10 | How many **duplicate order rows** did you remove? | Cleaning audit (`reports/data_quality_audit.md`) | Raw → clean | **Done** (`3,702` total) |
| 11 | How many **raw rows** have timestamps stamped in UTC? | Raw profile (`source_system == 'legacy_pos'` / `Z` suffix) | Raw `orders.csv` | **Done** (`102,224`) |
| 12 | Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift? | `experiment_assignment`, `orders_clean` | Since launch, night, delivered | **Done** (`0.7467` vs `0.6501`, `+14.86%`) |

## 3. Project Milestone Checklist

### Day 1 — Project Foundation & Data Understanding
- [x] Download dataset archive and 12-question brief.
- [x] Extract raw files safely and record SHA-256 checksums.
- [x] Read all metadata files (`README.md`, `questions.md`, `cost_sheet.json`, `cost_rider_by_hour.csv`).
- [x] Profile every file, column, type, PK/FK, null, duplicate, city, timestamp, refund, and test order.
- [x] Document dataset inventory, actual schemas, ER diagram/relationships, and initial quality assessment.
- [x] Create folder structure, virtual environment, pinned `requirements.txt`, and local Git repo.
- [x] Create `README.md`, `PROJECT_BRIEF.md`, `DEVELOPMENT_PLAN.md`, `PROGRESS.md`, `DECISIONS.md`.

### Day 2 — Data Cleaning & Validation
- [x] Build reproducible Python cleaning pipeline (`src/data/clean_pipeline.py`).
- [x] Resolve exact and semantic duplicate `order_id`s without losing refunds.
- [x] Standardize all 13 city variants to 4 canonical names across tables.
- [x] Convert UTC (`Z`) timestamps to timezone-aware IST (`Asia/Kolkata`) while preserving raw values and audit flags.
- [x] Validate refund linkage (`-R` → parent `order_id`) and retain legitimate negative rows separately.
- [x] Flag and separate test orders (`is_test == True` / `C_TEST_QA` / `T*` / `gmv == 1.0`).
- [x] Audit missing values and numeric bounds with zero fabricated imputations.
- [x] Generate `reports/data_quality_audit.md` and `reports/data_quality_audit.json` with actual counts.
- [x] Save cleaned datasets in `data/processed/` (Parquet + CSV) and intermediate files in `data/interim/`, plus `docs/DATA_DICTIONARY.md`.
- [x] Write and run automated pytest validation suite (`tests/test_cleaning_pipeline.py`).

### Future Milestones (Day 3–Day 7 — Not Started)
- [ ] Day 3: Answer Q1–Q12 with reproducible SQL/Python queries and answer table.
- [ ] Day 4: Contribution margin deep dive (including 0-order store-nights), unit economics, and cohort/habit analysis.
- [ ] Day 5: Free-delivery experiment analysis (randomization check, lift, significance, guardrails) and forecast.
- [ ] Day 6: Interactive dashboard + optional Ask-the-Data assistant.
- [ ] Day 7: CFO decision memo, final QA, evaluation rehearsal, and repository publication (once brief unlocks).
