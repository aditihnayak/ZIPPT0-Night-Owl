# PROJECT BRIEF — ZIPPT0: Night Owl Intelligence

*The city never sleeps. But does it pay?*

## 1. Business Problem

Zippto is a 10-minute grocery delivery app that launched **midnight-to-4 AM delivery** across 4 Indian cities (**Bengaluru**, **Mumbai**, **Gurugram**, **Hyderabad**) 8 weeks ago (Week 9: `28 September 2026`). At launch, eligible users were randomly split into:

- `free_delivery` (21,098 users)
- `control` (20,902 users)

Internal disagreement:
- **CFO view:** Late-night delivery is burning cash (higher rider payouts + fixed dark-store overnight operating cost).
- **Growth view:** Late-night delivery builds customer habits and drives long-term retention/value.

## 2. Project Objective

Build a transparent, reproducible, auditable analytics pipeline and decision package that answers the 12 mandatory business questions and objectively determines whether Zippto's midnight-to-4 AM service is commercially worthwhile.

## 3. Dataset Overview (`zippto_night_owl_v1.1.zip`)

- **Span:** 16 weeks (`3 August 2026` to `22 November 2026 IST`; 8 weeks pre-launch + 8 weeks post-launch).
- **Raw orders:** `340,249` rows in `orders.csv` (includes non-refund orders, `-R` refund rows, duplicate rows, and QA test orders).
- **Dimensions:** `42,000` customers, `28` stores (`16` night-enabled, `12` day-only), `240` riders, `42,000` experiment assignments.
- **Cost inputs:** `cost_sheet.json` (22% gross margin on `GMV - discount`, ₹7 packaging/order, ₹2,300 fixed cost per night-enabled store per night since launch) and `cost_rider_by_hour.csv` (₹58/order at 00:00–03:59 IST, ₹42 at 04:00–05:59 & 22:00–23:59, ₹34 at 06:00–21:59).

## 4. Core Business Definitions

- **Night:** `00:00:00` to `03:59:59 IST` (`hour_ist ∈ {0, 1, 2, 3}`). `04:00:00 IST` is **day**.
- **Day:** All other hours (`hour_ist ∈ {4..23}`).
- **Since launch:** `created_at_ist >= 2026-09-28 00:00:00+05:30`.
- **Delivered orders:** `status == "DELIVERED"` and `is_test == False`.
- **Refunds:** Separate negative `gmv` rows (`status == "REFUNDED"`, `order_id` formatted as `<parent_order_id>-R`).
- **Raw data rule:** Original files in `data/raw/` are immutable and verified by SHA-256 checksums.

## 5. Mandatory Deliverables (Full Project)

1. Reproducible, audited data-cleaning pipeline and validation tests *(Day 1–2 — Done)*.
2. Complete answer table for all 12 business questions with exact reproducible queries *(Day 3)*.
3. Contribution-margin model including store-nights with zero orders *(Day 3–4)*.
4. A/B experiment evaluation (free delivery vs control) with lift and statistical rigor *(Day 5)*.
5. Interactive dashboard and executive CFO recommendation memo *(Day 6–7)*.

## 6. Bonus / Extended Deliverables

- Forecast scenarios for night-order scaling / break-even analysis.
- Cohort & habit-formation deep dive.
- Natural-language "Ask the Data" query helper grounded strictly in cleaned tables.
