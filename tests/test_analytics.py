"""Automated validation tests for Day 3-5 analytical outputs.

Verifies:
1. SQL == Pandas reconciliation for all Q1-Q12 metrics
2. Explicit 16 x 56 = 896 store-night grid completeness (fixed cost = ₹2,060,800)
3. Refund attribution uses parent order timestamp (no +6h lag leakage)
4. Experiment SRM check, ITT denominator integrity (42,000 assigned users)
5. Dashboard data integrity and zero NaN/Infinity values in JSON reports
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def _assert_no_nan_inf(obj, path="root") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_nan_inf(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_no_nan_inf(v, f"{path}[{i}]")
    elif isinstance(obj, float):
        assert math.isfinite(obj), f"Non-finite float at {path}: {obj}"


def test_q1_q12_reconciled() -> None:
    p = REPORTS_DIR / "q1_q12_answers.json"
    assert p.exists(), "Run `python -m src.analytics.q1_q12` first"
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data["reconciliation_sql_vs_pandas"] == "PASS"
    assert set(data["results"].keys()) == {f"Q{i:02d}" for i in range(1, 13)}
    _assert_no_nan_inf(data)


def test_store_night_grid_and_fixed_cost() -> None:
    p = REPORTS_DIR / "unit_economics_and_habits.json"
    if not p.exists():
        pytest.skip("Day 4 report not generated yet")
    data = json.loads(p.read_text(encoding="utf-8"))
    sn = data["store_night_summary"]
    assert sn["total_store_nights"] == 16 * 56
    assert abs(sn["total_fixed_cost_inr"] - (16 * 56 * 2300.0)) < 1e-6
    _assert_no_nan_inf(data)


def test_refund_lag_attribution_in_q9() -> None:
    refunds = pd.read_parquet(PROCESSED_DIR / "order_refunds_clean.parquet")
    # Every refund lag must be exactly +6.00 hours
    assert (refunds["refund_lag_hours"] == 6.0).all()
    # Parent-attributed night refunds must all have refund_hour in {6,7,8,9} IST
    night_refs = refunds[refunds["parent_is_night"]]
    assert set(night_refs["refund_hour_ist"].unique()).issubset({6, 7, 8, 9})
    # Ensure Q9 JSON agrees with parent-attributed post-launch counts
    data = json.loads((REPORTS_DIR / "q1_q12_answers.json").read_text(encoding="utf-8"))
    q9 = {r["segment"]: r for r in data["results"]["Q09"]}
    post_night_ref_n = int((refunds["parent_since_launch"] & refunds["parent_is_night"]).sum())
    assert int(q9["night"]["refunded_orders"]) == post_night_ref_n


def test_experiment_itt_uses_all_42000_users() -> None:
    data = json.loads((REPORTS_DIR / "q1_q12_answers.json").read_text(encoding="utf-8"))
    q12 = {r["experiment_group"]: r for r in data["results"]["Q12"]}
    assert int(q12["free_delivery"]["assigned_users"]) + int(q12["control"]["assigned_users"]) == 42000
    assert int(q12["free_delivery"]["assigned_users"]) == 21098
    assert int(q12["control"]["assigned_users"]) == 20902


def test_day5_report_valid() -> None:
    p = REPORTS_DIR / "experiment_and_forecast.json"
    if not p.exists():
        pytest.skip("Day 5 report not generated yet")
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data["srm_overall"]["n_free_delivery"] + data["srm_overall"]["n_control"] == 42000
    _assert_no_nan_inf(data)
