# DEVELOPMENT PLAN — 7-Day Roadmap

| Day | Milestone | Status | Key Outputs | Depends On |
|---|---|---|---|---|
| **Day 1** | Project Foundation & Data Understanding | **COMPLETE** | Folder structure, venv, raw checksums, schema inventory, ER diagram, initial QA report, 12-question checklist, core docs | Raw dataset download |
| **Day 2** | Data Cleaning & Validation | **COMPLETE** | Modular cleaning pipeline (`src/data/clean_pipeline.py`), cleaned Parquet/CSV outputs, data dictionary, data-quality audit, pytest suite | Day 1 schema & QA findings |
| **Day 3** | Core SQL/Python Metrics (Q1–Q12) | **COMPLETE** | `sql/q01_to_q12.sql`, `src/analytics/q1_q12.py`, `reports/q1_q12_answers.{json,md}` (SQLite == Pandas verified) | Day 2 cleaned datasets |
| **Day 4** | Unit Economics & Habit Analysis | **COMPLETE** | `src/analytics/unit_economics_and_habits.py`, explicit `16×56=896` store-night grid, city/store/hourly CM, cohort retention, `reports/unit_economics_and_habits.{json,md}` | Day 3 metrics |
| **Day 5** | Experiment Analysis & Forecasting | **COMPLETE** | `src/analytics/experiment_and_forecast.py`, SRM check, ITT lift + bootstrap CIs, W9–W16 novelty decay discovery, break-even/policy scenarios, `reports/experiment_and_forecast.{json,md}` | Day 3–4 outputs |
| **Day 6** | Dashboard & Interactive Exploration | **COMPLETE** | `src/dashboard/build_dashboard.py` → self-contained offline `dashboard/index.html` (5 tabs, Break-Even Simulator, Ask-the-Data helper) | Day 3–5 outputs |
| **Day 7** | Executive Memo, Final QA & Release | **COMPLETE (local)** | `reports/CFO_MEMO.md`, `tests/test_analytics.py`, full QA verification (`18 passed`). *(Public Git repo push deferred until explicitly requested.)* | All prior days |

## Scope Status

Days 1 through 7 are all **complete locally**. No files in `data/raw/` were modified (SHA-256 verified), and no external repo was pushed.
