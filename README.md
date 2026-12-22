# ZIPPT0 — Night Owl Intelligence

*The city never sleeps. But does it pay?*

Competitive data analytics case study evaluating Zippto's midnight-to-4 AM grocery delivery launch across **Bengaluru**, **Mumbai**, **Gurugram**, and **Hyderabad** (16 weeks of data: 3 Aug – 22 Nov 2026 IST; launch on 28 Sep 2026 IST).

## Current Status

- **Day 1 — Project Foundation & Data Understanding:** COMPLETE
- **Day 2 — Data Cleaning & Validation:** COMPLETE
- **Day 3 — Core SQL/Python Metrics (Q1–Q12):** COMPLETE (`SQLite == Pandas` reconciled)
- **Day 4 — Unit Economics & Habit Analysis:** COMPLETE
- **Day 5 — Experiment Analysis & Forecasting:** COMPLETE
- **Day 6 — Interactive Dashboard:** COMPLETE (`dashboard/index.html`, 100% offline self-contained)
- **Day 7 — CFO Memo & Final QA:** COMPLETE (`reports/CFO_MEMO.md`, `18/18` tests passing)

## Project Structure

```text
ZIPPT0/
├── data/
│   ├── raw/                        # Immutable raw archive & extracted source files (gitignored)
│   ├── interim/                    # Pre-deduplication standardized snapshot (gitignored)
│   ├── processed/                  # Cleaned Parquet + CSV outputs & cost_sheet.json (gitignored)
│   └── raw_checksums.sha256        # SHA-256 manifest protecting raw files
├── docs/
│   ├── zippto_12_questions.txt     # Official 12-question brief
│   ├── DATASET_INVENTORY.md        # File inventory & actual schemas
│   ├── DATA_RELATIONSHIPS.md       # ER diagram, cardinalities & join-risk analysis
│   ├── INITIAL_DATA_QUALITY_ASSESSMENT.md
│   ├── REQUIREMENTS_CHECKLIST.md
│   └── DATA_DICTIONARY.md          # Cleaned column dictionary
├── notebooks/                      # Reserved for Day 3+ exploration
├── src/
│   ├── data/
│   │   ├── profile_raw.py          # Read-only Day 1 profiling script
│   │   ├── ingest.py               # Checksum-verified raw loader
│   │   ├── clean_rules.py          # Explicit, deterministic cleaning functions
│   │   └── clean_pipeline.py       # Reproducible Day 2 pipeline CLI
│   ├── analytics/
│   │   ├── q1_q12.py               # Day 3: SQLite + Pandas reconciled Q1-Q12 answers
│   │   ├── unit_economics_and_habits.py  # Day 4: 896 store-night grid, waterfalls & cohorts
│   │   └── experiment_and_forecast.py    # Day 5: SRM, ITT, W9-W16 decay & break-even forecast
│   ├── dashboard/
│   │   └── build_dashboard.py      # Day 6: Generates offline dashboard/index.html
│   ├── validation/                 # Reserved for extended validation utilities
│   └── utils/
│       ├── config.py               # Paths & business-rule constants
│       └── checksums.py            # SHA-256 integrity helper
├── tests/
│   ├── test_cleaning_pipeline.py   # 13 cleaning validation checks
│   └── test_analytics.py           # 5 analytical reconciliation & integrity checks
├── reports/
│   ├── raw_profile.json            # Full Day 1 raw profile output
│   ├── data_quality_audit.{json,md}# Day 2 cleaning audit
│   ├── q1_q12_answers.{json,md}    # Day 3 official Q1-Q12 answer table & SQL
│   ├── unit_economics_and_habits.{json,md}  # Day 4 store-night & habit report
│   ├── experiment_and_forecast.{json,md}    # Day 5 experiment & forecast report
│   ├── CFO_MEMO.md                 # Day 7 executive decision memo
│   └── FINAL_ANALYTICAL_AUDIT.md   # Independent 10-check analytical audit
├── sql/
│   └── q01_to_q12.sql              # Standalone reproducible SQLite queries (Q1-Q12)
├── dashboard/
│   └── index.html                  # Self-contained offline 5-tab interactive dashboard
├── PROJECT_BRIEF.md
├── DEVELOPMENT_PLAN.md
├── PROGRESS.md
├── DECISIONS.md
├── FINAL_RELEASE_READINESS.md
├── requirements.txt
└── .gitignore
```

## Quick Start (Full End-to-End Reproduction)

```bash
# 1. Verify raw file integrity & profile raw data (read-only)
.venv/bin/python -m src.data.profile_raw

# 2. Run the full reproducible cleaning pipeline
.venv/bin/python -m src.data.clean_pipeline

# 3. Run Q1-Q12 SQL/Pandas reconciliation, unit economics, and experiment/forecast
.venv/bin/python -m src.analytics.q1_q12
.venv/bin/python -m src.analytics.unit_economics_and_habits
.venv/bin/python -m src.analytics.experiment_and_forecast

# 4. Rebuild the offline interactive dashboard (dashboard/index.html)
.venv/bin/python -m src.dashboard.build_dashboard

# 5. Run all automated validation tests
.venv/bin/pytest -v
```

## Key Outputs & Validation Summary

- Raw `orders.csv`: **340,249** rows
- Duplicate `order_id` rows removed: **3,702** (1,133 exact + 2,569 semantic-only)
- Cleaned real non-refund orders (`orders_clean`): **325,642** (`DELIVERED`: 316,981 · `CANCELLED`: 8,661)
- Preserved negative refund rows (`order_refunds_clean`): **10,005** (100% linked to delivered parents via `-R` stripping)
- Excluded QA test orders (`excluded_test_orders`): **900** (retained for auditability)
- Analytical reconciliation: **SQLite == Pandas: PASS** (all Q1–Q12)
- Validation suite: **18 passed, 0 failed**
