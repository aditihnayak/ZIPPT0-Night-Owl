# DEVELOPMENT PLAN — 7-Day Roadmap

| Day | Milestone | Status | Key Outputs | Depends On |
|---|---|---|---|---|
| **Day 1** | Project Foundation & Data Understanding | **COMPLETE** | Folder structure, venv, raw checksums, schema inventory, ER diagram, initial QA report, 12-question checklist, core docs | Raw dataset download |
| **Day 2** | Data Cleaning & Validation | **COMPLETE** | Modular cleaning pipeline (`src/data/clean_pipeline.py`), cleaned Parquet/CSV outputs, data dictionary, data-quality audit, pytest suite | Day 1 schema & QA findings |
| **Day 3** | Core SQL/Python Metrics (Q1–Q12) | **COMPLETE** | `sql/q01_to_q12.sql`, `src/analytics/q1_q12.py`, `reports/q1_q12_answers.{json,md}` (SQLite == Pandas verified) | Day 2 cleaned datasets |
| **Day 4** | Unit Economics & Habit Analysis | **COMPLETE** | `src/analytics/unit_economics_and_habits.py`, explicit `16×56=896` store-night grid, city/store/hourly CM, cohort retention, `reports/unit_economics_and_habits.{json,md}` | Day 3 metrics |
| **Day 5** | Experiment Analysis & Forecasting | **COMPLETE** | `src/analytics/experiment_and_forecast.py`, SRM check, ITT lift + bootstrap CIs, W9–W16 novelty decay discovery, break-even/policy scenarios, `reports/experiment_and_forecast.{json,md}` | Day 3–4 outputs |
| **Day 6** | Dashboard & Interactive Exploration | **COMPLETE** | `src/dashboard/build_dashboard.py` → self-contained offline `dashboard/index.html` (5 tabs, Break-Even Simulator, Ask-the-Data helper) | Day 3–5 outputs |
| **Day 7** | Executive Memo, Final QA & Release | **COMPLETE** | `reports/CFO_MEMO.md`, `reports/FINAL_ANALYTICAL_AUDIT.md`, `tests/test_analytics.py`, `18 passed`, initial push `3c3931a` to `aditihnayak/ZIPPT0-Night-Owl` | All prior days |
| **Release QA** | Final Browser QA & Release Readiness | **CONDITIONALLY READY** | `FINAL_RELEASE_READINESS.md`, `chart-policies` SVG fix, `README.md` sync, local QA commit (unpushed pending approval). Live Chrome pass blocked by missing `DevToolsActivePort`. | Day 7 |

## Scope Status

Days 1 through 7 and repository audit are **complete** (`origin/main` at `3c3931a`; local QA fixes committed separately and **not pushed**). No files in `data/raw/` were modified (SHA-256 verified), and `WALKTHROUGH_NOTES.md` remains excluded via `.gitignore`.
