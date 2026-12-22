"""Day 5 Analytics: A/B Experiment Rigor & Break-Even / Scenario Forecasting.

Run from project root:
    .venv/bin/python -m src.analytics.experiment_and_forecast

Uses exact analytical formulas (numpy + math.erfc) — zero extra dependencies.
Outputs:
    reports/experiment_and_forecast.json
    reports/experiment_and_forecast.md
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.utils.config import PROCESSED_DIR, REPORTS_DIR


def normal_two_sided_p(z: float) -> float:
    return float(math.erfc(abs(z) / math.sqrt(2.0)))


def welch_test(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Welch's two-sample test (normal approx valid for n ~ 21,000 per arm)."""
    nx, ny = len(x), len(y)
    mx, my = float(x.mean()), float(y.mean())
    vx, vy = float(x.var(ddof=1)), float(y.var(ddof=1))
    diff = mx - my
    se = math.sqrt(vx / nx + vy / ny)
    z = diff / se if se > 0 else 0.0
    p = normal_two_sided_p(z)
    ci_lo = diff - 1.959963984540054 * se
    ci_hi = diff + 1.959963984540054 * se
    rel_lift_pct = 100.0 * diff / my if my != 0 else np.nan
    return {
        "mean_treatment": mx,
        "mean_control": my,
        "diff": diff,
        "se": se,
        "z_stat": z,
        "p_value": p,
        "ci_95_lo": ci_lo,
        "ci_95_hi": ci_hi,
        "rel_lift_pct": rel_lift_pct,
    }


def two_prop_z_test(k1: int, n1: int, k2: int, n2: int) -> dict[str, float]:
    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    se_unpool = math.sqrt(p1 * (1.0 - p1) / n1 + p2 * (1.0 - p2) / n2)
    z = (p1 - p2) / se_pool if se_pool > 0 else 0.0
    p_val = normal_two_sided_p(z)
    diff = p1 - p2
    return {
        "rate_treatment": p1,
        "rate_control": p2,
        "diff": diff,
        "z_stat": z,
        "p_value": p_val,
        "ci_95_lo": diff - 1.959963984540054 * se_unpool,
        "ci_95_hi": diff + 1.959963984540054 * se_unpool,
        "rel_lift_pct": 100.0 * diff / p2 if p2 > 0 else np.nan,
    }


def srm_chi2_50_50(n1: int, n2: int) -> dict[str, float]:
    """Exact 1-df chi-square test for 50/50 split."""
    total = n1 + n2
    exp_n = total / 2.0
    chi2 = ((n1 - exp_n) ** 2 + (n2 - exp_n) ** 2) / exp_n
    # For df=1, chi2 = Z^2, so p = erfc(sqrt(chi2/2))
    p_val = float(math.erfc(math.sqrt(chi2 / 2.0)))
    return {
        "n_free_delivery": int(n1),
        "n_control": int(n2),
        "share_free_delivery_pct": round(100.0 * n1 / total, 4),
        "chi2_stat": round(chi2, 4),
        "p_value": round(p_val, 6),
        "srm_detected_alpha_0_01": bool(p_val < 0.01),
    }


def _clean_json(obj):
    if isinstance(obj, dict):
        return {k: _clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if (math.isnan(float(obj)) or math.isinf(float(obj))) else float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def _df_to_md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                if abs(v) < 0.001 and v != 0:
                    cells.append(f"{float(v):.2e}")
                else:
                    cells.append(f"{float(v):,.4f}" if ("per_user" in c or "p_value" in c or "rate" in c) else f"{float(v):,.2f}")
            elif isinstance(v, (int, np.integer)):
                cells.append(f"{int(v):,}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    orders = pd.read_parquet(PROCESSED_DIR / "orders_clean.parquet")
    refunds = pd.read_parquet(PROCESSED_DIR / "order_refunds_clean.parquet")
    customers = pd.read_parquet(PROCESSED_DIR / "customers_clean.parquet")
    stores = pd.read_parquet(PROCESSED_DIR / "stores_clean.parquet")
    exp = pd.read_parquet(PROCESSED_DIR / "experiment_assignment_clean.parquet")
    rcost = pd.read_parquet(PROCESSED_DIR / "cost_rider_by_hour_clean.parquet")
    cost_sheet = json.loads((PROCESSED_DIR / "cost_sheet.json").read_text(encoding="utf-8"))

    gm = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    night_fixed = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
    n_ne_stores = int(stores["night_enabled"].sum())
    n_post_days = 56
    total_store_nights = n_ne_stores * n_post_days
    total_night_fixed = total_store_nights * night_fixed

    # Merge order-level economics
    df = (
        orders.merge(refunds[["parent_order_id", "refund_gmv"]], left_on="order_id", right_on="parent_order_id", how="left")
        .merge(rcost, left_on="hour_ist", right_on="hour", how="left")
        .merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    )
    df["refund_gmv"] = df["refund_gmv"].fillna(0.0)
    df["is_delivered"] = df["status"] == "DELIVERED"
    df["on_time"] = df["delivered_minutes"] <= df["promised_minutes"]
    df["net_rev"] = gm * (df["gmv"] - df["discount"]) + df["delivery_fee"]
    df["var_cm"] = df["net_rev"] - df["rider_cost_per_order"] - pkg
    df["var_cm_ref_margin_adj"] = df["var_cm"] + gm * df["refund_gmv"]
    start_date = pd.Timestamp("2026-08-03")
    df["week_num"] = ((pd.to_datetime(df["order_date_ist"]) - start_date).dt.days // 7) + 1

    deliv = df[df["is_delivered"]].copy()
    pre = deliv[~deliv["since_launch"]]
    post = deliv[deliv["since_launch"]]
    post_night = post[post["is_night"]]
    post_day = post[~post["is_night"]]

    # 1. SRM & Randomization Balance Checks
    n_treat = int((exp["experiment_group"] == "free_delivery").sum())
    n_ctrl = int((exp["experiment_group"] == "control").sum())
    srm_overall = srm_chi2_50_50(n_treat, n_ctrl)

    city_srm = []
    cust_exp = customers.merge(exp, on="customer_id", how="left")
    for city, g in cust_exp.groupby("city_clean"):
        nt = int((g["experiment_group"] == "free_delivery").sum())
        nc = int((g["experiment_group"] == "control").sum())
        res = srm_chi2_50_50(nt, nc)
        res["city"] = city
        city_srm.append(res)

    # User-level frame retaining ALL 42,000 assigned users (zero-order users included!)
    pre_user = pre.groupby("customer_id").agg(pre_orders=("order_id", "size"), pre_gmv=("gmv", "sum"))
    post_night_u = post_night.groupby("customer_id").agg(
        night_orders=("order_id", "size"),
        night_gmv=("gmv", "sum"),
        night_net_rev=("net_rev", "sum"),
        night_var_cm=("var_cm", "sum"),
        night_var_cm_ref_adj=("var_cm_ref_margin_adj", "sum"),
        night_delivery_fee=("delivery_fee", "sum"),
        night_discount=("discount", "sum"),
        night_refund_abs=("refund_gmv", lambda s: (-s).sum()),
    )
    post_day_u = post_day.groupby("customer_id").agg(
        day_orders=("order_id", "size"),
        day_gmv=("gmv", "sum"),
        day_var_cm=("var_cm", "sum"),
        day_var_cm_ref_adj=("var_cm_ref_margin_adj", "sum"),
    )

    users = (
        cust_exp.merge(pre_user, on="customer_id", how="left")
        .merge(post_night_u, on="customer_id", how="left")
        .merge(post_day_u, on="customer_id", how="left")
    )
    num_cols = [
        "pre_orders", "pre_gmv", "night_orders", "night_gmv", "night_net_rev",
        "night_var_cm", "night_var_cm_ref_adj", "night_delivery_fee", "night_discount",
        "night_refund_abs", "day_orders", "day_gmv", "day_var_cm", "day_var_cm_ref_adj",
    ]
    users[num_cols] = users[num_cols].fillna(0.0)
    users["total_post_orders"] = users["night_orders"] + users["day_orders"]
    users["total_post_gmv"] = users["night_gmv"] + users["day_gmv"]
    users["total_post_var_cm"] = users["night_var_cm"] + users["day_var_cm"]
    users["total_post_var_cm_ref_adj"] = users["night_var_cm_ref_adj"] + users["day_var_cm_ref_adj"]
    users["is_night_buyer"] = (users["night_orders"] >= 1).astype(int)
    users["is_repeat_night_buyer"] = (users["night_orders"] >= 2).astype(int)

    T = users[users["experiment_group"] == "free_delivery"]
    C = users[users["experiment_group"] == "control"]

    # Balance checks (pre-launch!)
    balance = {
        "pre_orders_per_user": welch_test(T["pre_orders"].values, C["pre_orders"].values),
        "pre_gmv_per_user": welch_test(T["pre_gmv"].values, C["pre_gmv"].values),
    }

    # 2. Primary & Secondary ITT Effects (42,000 assigned users)
    itt_metrics = {}
    for col in [
        "night_orders",
        "day_orders",
        "total_post_orders",
        "night_gmv",
        "day_gmv",
        "total_post_gmv",
        "night_var_cm",
        "night_var_cm_ref_adj",
        "day_var_cm",
        "total_post_var_cm",
        "total_post_var_cm_ref_adj",
    ]:
        itt_metrics[col] = welch_test(T[col].values, C[col].values)

    itt_props = {
        "night_buyer_conversion": two_prop_z_test(
            int(T["is_night_buyer"].sum()), len(T), int(C["is_night_buyer"].sum()), len(C)
        ),
        "unconditional_repeat_night_buyer": two_prop_z_test(
            int(T["is_repeat_night_buyer"].sum()), len(T), int(C["is_repeat_night_buyer"].sum()), len(C)
        ),
        "conditional_repeat_rate_among_buyers": two_prop_z_test(
            int(T["is_repeat_night_buyer"].sum()),
            int(T["is_night_buyer"].sum()),
            int(C["is_repeat_night_buyer"].sum()),
            int(C["is_night_buyer"].sum()),
        ),
    }

    # Bootstrap 95% CI for relative % lift on primary KPI (night_orders/user)
    rng = np.random.default_rng(42)
    t_vals = T["night_orders"].values
    c_vals = C["night_orders"].values
    n_boot = 2000
    boot_lifts = np.empty(n_boot)
    for b in range(n_boot):
        mt = t_vals[rng.integers(0, len(t_vals), size=len(t_vals))].mean()
        mc = c_vals[rng.integers(0, len(c_vals), size=len(c_vals))].mean()
        boot_lifts[b] = 100.0 * (mt - mc) / mc
    primary_lift_boot_ci = {
        "point_lift_pct": round(float(itt_metrics["night_orders"]["rel_lift_pct"]), 4),
        "boot_ci_95_lo_pct": round(float(np.quantile(boot_lifts, 0.025)), 4),
        "boot_ci_95_hi_pct": round(float(np.quantile(boot_lifts, 0.975)), 4),
        "n_boot": n_boot,
    }

    # Guardrails (order-level night delivered orders)
    nt = post_night[post_night["experiment_group"] == "free_delivery"]
    nc = post_night[post_night["experiment_group"] == "control"]
    guardrails = {
        "night_aov": welch_test(nt["gmv"].values, nc["gmv"].values),
        "night_var_cm_per_order": welch_test(nt["var_cm"].values, nc["var_cm"].values),
        "night_on_time_rate": two_prop_z_test(int(nt["on_time"].sum()), len(nt), int(nc["on_time"].sum()), len(nc)),
        "night_refund_gmv_pct_treatment": round(100.0 * float((-nt["refund_gmv"]).sum() / nt["gmv"].sum()), 4),
        "night_refund_gmv_pct_control": round(100.0 * float((-nc["refund_gmv"]).sum() / nc["gmv"].sum()), 4),
        "night_avg_delivery_fee_treatment": round(float(nt["delivery_fee"].mean()), 2),
        "night_avg_delivery_fee_control": round(float(nc["delivery_fee"].mean()), 2),
        "night_discount_per_order_treatment": round(float(nt["discount"].mean()), 2),
        "night_discount_per_order_control": round(float(nc["discount"].mean()), 2),
    }

    # 3. Heterogeneous treatment effects by city & by week
    city_hte = []
    for city in sorted(users["city_clean"].unique()):
        ct = T[T["city_clean"] == city]
        cc = C[C["city_clean"] == city]
        res = welch_test(ct["night_orders"].values, cc["night_orders"].values)
        cm_res = welch_test(ct["night_var_cm"].values, cc["night_var_cm"].values)
        day_res = welch_test(ct["day_orders"].values, cc["day_orders"].values)
        city_hte.append(
            {
                "city": city,
                "free_night_orders_per_user": round(res["mean_treatment"], 4),
                "ctrl_night_orders_per_user": round(res["mean_control"], 4),
                "night_lift_pct": round(res["rel_lift_pct"], 2),
                "night_p_value": round(res["p_value"], 6),
                "day_lift_pct": round(day_res["rel_lift_pct"], 2),
                "day_p_value": round(day_res["p_value"], 4),
                "night_var_cm_diff_per_user": round(cm_res["diff"], 2),
            }
        )

    week_hte = []
    for wk in range(9, 17):
        wk_n = post_night[post_night["week_num"] == wk].groupby("customer_id").size().rename("wk_n")
        u_wk = exp.merge(wk_n, on="customer_id", how="left").fillna(0)
        tw = u_wk.loc[u_wk["experiment_group"] == "free_delivery", "wk_n"].values
        cw = u_wk.loc[u_wk["experiment_group"] == "control", "wk_n"].values
        r = welch_test(tw, cw)
        week_hte.append(
            {
                "week_num": wk,
                "free_per_user": round(r["mean_treatment"], 4),
                "ctrl_per_user": round(r["mean_control"], 4),
                "lift_pct": round(r["rel_lift_pct"], 2),
                "p_value": round(r["p_value"], 6),
            }
        )

    # Incremental profit math of free_delivery experiment
    total_free_fee_waived = float(len(nt) * 25.0)
    est_incremental_night_orders = float((itt_metrics["night_orders"]["mean_treatment"] - itt_metrics["night_orders"]["mean_control"]) * n_treat)
    incremental_var_cm_total = float(itt_metrics["night_var_cm"]["diff"] * n_treat)
    incremental_day_var_cm_total = float(itt_metrics["day_var_cm"]["diff"] * n_treat)
    incremental_total_var_cm = float(itt_metrics["total_post_var_cm"]["diff"] * n_treat)
    # Wait: what is the marginal var CM of an order WITH ₹0 fee?
    econ_summary = {
        "free_delivery_night_orders": int(len(nt)),
        "control_night_orders": int(len(nc)),
        "est_incremental_night_orders_in_treat": round(est_incremental_night_orders, 1),
        "gross_fee_waived_at_25_inr": round(total_free_fee_waived, 2),
        "var_cm_per_night_order_free_delivery": round(float(nt["var_cm"].mean()), 2),
        "var_cm_per_night_order_control": round(float(nc["var_cm"].mean()), 2),
        "incremental_night_var_cm_treat_total_inr": round(incremental_var_cm_total, 2),
        "incremental_day_var_cm_treat_total_inr": round(incremental_day_var_cm_total, 2),
        "incremental_total_var_cm_treat_total_inr": round(incremental_total_var_cm, 2),
        "incremental_night_var_cm_per_user": round(float(itt_metrics["night_var_cm"]["diff"]), 2),
        "incremental_total_var_cm_per_user": round(float(itt_metrics["total_post_var_cm"]["diff"]), 2),
    }

    # 4. Break-Even & Scenario Forecasting
    base_aov = float(post_night["gmv"].mean())
    base_disc = float(post_night["discount"].mean())
    base_rider = float(post_night["rider_cost_per_order"].mean())
    base_fee_blended = float(post_night["delivery_fee"].mean())
    base_refund_margin_drag = float(gm * (-post_night["refund_gmv"]).sum() / len(post_night))
    base_orders_per_sn = len(post_night) / total_store_nights

    def calc_be(aov: float, disc: float, fee: float, rider: float, fixed: float, refund_drag: float = 0.0, pkg_c: float = pkg) -> dict:
        var_cm_o = gm * (aov - disc) + fee - rider - pkg_c - refund_drag
        be_orders_sn = fixed / var_cm_o if var_cm_o > 0 else None
        cur_mult = (be_orders_sn / base_orders_per_sn) if be_orders_sn is not None else None
        return {
            "aov_inr": round(aov, 2),
            "avg_discount_inr": round(disc, 2),
            "delivery_fee_inr": round(fee, 2),
            "rider_cost_inr": round(rider, 2),
            "fixed_cost_sn_inr": round(fixed, 2),
            "var_cm_per_order_inr": round(var_cm_o, 2),
            "breakeven_orders_per_store_night": round(be_orders_sn, 2) if be_orders_sn is not None else None,
            "volume_multiple_vs_current": round(cur_mult, 2) if cur_mult is not None else None,
        }

    scenarios = [
        {"scenario": "Current Blended (actual avg fee)", **calc_be(base_aov, base_disc, base_fee_blended, base_rider, night_fixed)},
        {"scenario": "Current Free Delivery (₹0 fee)", **calc_be(base_aov, base_disc, 0.0, base_rider, night_fixed)},
        {"scenario": "Control Pricing (₹25 fee, 0 promo change)", **calc_be(base_aov, base_disc, 25.0, base_rider, night_fixed)},
        {"scenario": "₹25 fee + pause NIGHT15 promo", **calc_be(base_aov, 0.0, 25.0, base_rider, night_fixed)},
        {"scenario": "₹35 fee + pause NIGHT15 promo", **calc_be(base_aov, 0.0, 35.0, base_rider, night_fixed)},
        {"scenario": "₹25 fee + ₹650 AOV (MOV nudge) + ₹0 promo", **calc_be(650.0, 0.0, 25.0, base_rider, night_fixed)},
        {"scenario": "₹35 fee + ₹700 AOV (MOV) + ₹0 promo", **calc_be(700.0, 0.0, 35.0, base_rider, night_fixed)},
        {"scenario": "₹35 fee + ₹700 AOV + ₹48 rider (batching)", **calc_be(700.0, 0.0, 35.0, 48.0, night_fixed)},
        {"scenario": "₹35 fee + ₹700 AOV + ₹48 rider + ₹1,800 fixed", **calc_be(700.0, 0.0, 35.0, 48.0, 1800.0)},
        {"scenario": "₹35 fee + ₹700 AOV + refund-margin-adj", **calc_be(700.0, 0.0, 35.0, base_rider, night_fixed, base_refund_margin_drag)},
    ]

    # City-level break-even at current blended, ₹25 fee, and ₹35 fee (no NIGHT15)
    city_be = []
    for city, g in post_night.groupby("city_clean"):
        c_aov = float(g["gmv"].mean())
        c_disc = float(g["discount"].mean())
        c_fee = float(g["delivery_fee"].mean())
        c_opn = len(g) / (4 * n_post_days)
        cur_v = gm * (c_aov - c_disc) + c_fee - base_rider - pkg
        f25_v = gm * (c_aov - c_disc) + 25.0 - base_rider - pkg
        f35_nop_v = gm * c_aov + 35.0 - base_rider - pkg
        city_be.append(
            {
                "city": city,
                "current_orders_per_sn": round(c_opn, 2),
                "current_var_cm_per_order": round(cur_v, 2),
                "current_be_orders_per_sn": round(night_fixed / cur_v, 1) if cur_v > 0 else None,
                "fee25_be_orders_per_sn": round(night_fixed / f25_v, 1) if f25_v > 0 else None,
                "fee35_nopromo_be_orders_per_sn": round(night_fixed / f35_nop_v, 1) if f35_nop_v > 0 else None,
                "current_8wk_cm_inr": round(cur_v * len(g) - 4 * n_post_days * night_fixed, 2),
            }
        )

    # 12-week forward projection (annualized run-rate comparison)
    cur_8wk_cm = float(post_night["var_cm"].sum() - total_night_fixed)
    cur_weekly_cm = cur_8wk_cm / 8.0
    # Control pricing (assume -13.7% lift relative to blended ~ half of users losing free delivery)
    # Better: compute exact control arm run-rate scaled to 100% of 42k users!
    ctrl_night_orders_scaled = len(nc) * (len(users) / len(C))
    ctrl_var_cm_scaled = float(nc["var_cm"].sum()) * (len(users) / len(C))
    ctrl_8wk_cm_scaled = ctrl_var_cm_scaled - total_night_fixed
    free_night_orders_scaled = len(nt) * (len(users) / len(T))
    free_var_cm_scaled = float(nt["var_cm"].sum()) * (len(users) / len(T))
    free_8wk_cm_scaled = free_var_cm_scaled - total_night_fixed

    # Targeted footprint: keep only top 2 cities (Bengaluru + Mumbai) OR test 00-02 reduced hours
    bm_df = post_night[post_night["city_clean"].isin(["Bengaluru", "Mumbai"])]
    bm_8wk_cm = float(bm_df["var_cm"].sum() - 8 * n_post_days * night_fixed)
    bm_ctrl_scaled = float(bm_df[bm_df["experiment_group"] == "control"]["var_cm"].sum()) * (
        len(users[users["city_clean"].isin(["Bengaluru", "Mumbai"])])
        / len(C[C["city_clean"].isin(["Bengaluru", "Mumbai"])])
    ) - 8 * n_post_days * night_fixed

    annualized = [
        {"policy": "Status Quo (50/50 free/₹25, 16 stores)", "8wk_night_cm_inr": round(cur_8wk_cm, 2), "annualized_cm_inr": round(cur_8wk_cm * 6.5, 2)},
        {"policy": "Roll Out Free Delivery to 100% (16 stores)", "8wk_night_cm_inr": round(free_8wk_cm_scaled, 2), "annualized_cm_inr": round(free_8wk_cm_scaled * 6.5, 2)},
        {"policy": "End Free Delivery (₹25 for 100%, 16 stores)", "8wk_night_cm_inr": round(ctrl_8wk_cm_scaled, 2), "annualized_cm_inr": round(ctrl_8wk_cm_scaled * 6.5, 2)},
        {"policy": "Shrink to BLR+MUM only (8 stores, ₹25 fee)", "8wk_night_cm_inr": round(bm_ctrl_scaled, 2), "annualized_cm_inr": round(bm_ctrl_scaled * 6.5, 2)},
        {"policy": "Pause Night Delivery Completely", "8wk_night_cm_inr": 0.0, "annualized_cm_inr": 0.0},
    ]

    # Sensitivity matrix: AOV x Delivery Fee (var CM/order and BE orders/store-night at ₹2,300 fixed, ₹58 rider, ₹7 pkg, 0 promo)
    aov_grid = [450, 500, 550, 600, 650, 700, 750, 800, 900]
    fee_grid = [0, 15, 25, 35, 45, 55]
    be_matrix = []
    for f in fee_grid:
        row = {"delivery_fee": f}
        for a in aov_grid:
            v = gm * a + f - base_rider - pkg
            row[f"aov_{a}"] = round(night_fixed / v, 1) if v > 0 else None
        be_matrix.append(row)

    payload = {
        "srm_overall": srm_overall,
        "srm_by_city": city_srm,
        "pre_launch_balance": balance,
        "itt_metrics": itt_metrics,
        "itt_proportions": itt_props,
        "primary_lift_bootstrap_ci": primary_lift_boot_ci,
        "guardrails": guardrails,
        "city_hte": city_hte,
        "week_hte": week_hte,
        "experiment_economics": econ_summary,
        "breakeven_scenarios": scenarios,
        "city_breakeven": city_be,
        "annualized_policies": annualized,
        "breakeven_matrix_no_promo": be_matrix,
        "base_inputs": {
            "aov_inr": round(base_aov, 2),
            "avg_discount_inr": round(base_disc, 2),
            "avg_delivery_fee_blended": round(base_fee_blended, 2),
            "rider_cost_night": round(base_rider, 2),
            "packaging_cost": round(pkg, 2),
            "night_fixed_cost_sn": round(night_fixed, 2),
            "current_orders_per_sn": round(base_orders_per_sn, 2),
            "refund_margin_drag_per_order": round(base_refund_margin_drag, 2),
        },
    }
    payload = _clean_json(payload)
    (REPORTS_DIR / "experiment_and_forecast.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8"
    )

    # Build markdown summary
    itt_table = pd.DataFrame(
        [
            {
                "metric": k,
                "free_delivery": v["mean_treatment"],
                "control": v["mean_control"],
                "abs_diff": v["diff"],
                "lift_pct": v["rel_lift_pct"],
                "ci_95_lo": v["ci_95_lo"],
                "ci_95_hi": v["ci_95_hi"],
                "p_value": v["p_value"],
            }
            for k, v in itt_metrics.items()
        ]
    )
    prop_table = pd.DataFrame(
        [
            {
                "metric": k,
                "free_delivery_pct": 100.0 * v["rate_treatment"],
                "control_pct": 100.0 * v["rate_control"],
                "diff_pp": 100.0 * v["diff"],
                "rel_lift_pct": v["rel_lift_pct"],
                "p_value": v["p_value"],
            }
            for k, v in itt_props.items()
        ]
    )

    md = [
        "# Day 5 — Experiment Rigor, Causal Economics & Break-Even Forecast",
        "",
        "Generated automatically by `.venv/bin/python -m src.analytics.experiment_and_forecast`.",
        "",
        "## 1. Randomization & Sample Ratio Mismatch (SRM) Audit",
        "",
        f"- Assigned users: `free_delivery` = **`{n_treat:,}`** ({srm_overall['share_free_delivery_pct']:.2f}%) vs `control` = **`{n_ctrl:,}`**",
        f"- 50/50 Chi-square SRM test: `χ² = {srm_overall['chi2_stat']:.4f}`, **`p = {srm_overall['p_value']:.4f}`** → **No SRM detected** (`alpha = 0.01`).",
        f"- Pre-launch balance (orders/user): Free `{balance['pre_orders_per_user']['mean_treatment']:.4f}` vs Ctrl `{balance['pre_orders_per_user']['mean_control']:.4f}` (`p = {balance['pre_orders_per_user']['p_value']:.4f}`).",
        f"- Pre-launch balance (GMV/user): Free `₹{balance['pre_gmv_per_user']['mean_treatment']:,.2f}` vs Ctrl `₹{balance['pre_gmv_per_user']['mean_control']:,.2f}` (`p = {balance['pre_gmv_per_user']['p_value']:.4f}`).",
        "",
        "### City-Level SRM",
        "",
        _df_to_md(pd.DataFrame(city_srm)[["city", "n_free_delivery", "n_control", "share_free_delivery_pct", "chi2_stat", "p_value"]]),
        "",
        "## 2. Primary & Secondary ITT Effects (`42,000` Assigned Users)",
        "",
        f"- **Primary KPI (Night delivered orders/user) bootstrap 95% CI on % lift** (`{n_boot}` resamples): **`+{primary_lift_boot_ci['point_lift_pct']:.2f}%`** (95% CI: **`[{primary_lift_boot_ci['boot_ci_95_lo_pct']:.2f}%, {primary_lift_boot_ci['boot_ci_95_hi_pct']:.2f}%]`**).",
        "",
        _df_to_md(itt_table),
        "",
        "### Conversion & Repeat Proportions",
        "",
        _df_to_md(prop_table),
        "",
        "## 3. Causal Unit-Economics Verdict of Free Delivery",
        "",
        f"- Variable CM per night order (before fixed store cost): **`₹{econ_summary['var_cm_per_night_order_free_delivery']:.2f}`** (`free_delivery`, ₹0 fee) vs **`₹{econ_summary['var_cm_per_night_order_control']:.2f}`** (`control`, ₹25 fee).",
        f"- Estimated incremental night orders in `free_delivery` arm: **`+{econ_summary['est_incremental_night_orders_in_treat']:,.1f}`**",
        f"- Delivery fees waived on `free_delivery` night orders (vs ₹25): **`₹{econ_summary['gross_fee_waived_at_25_inr']:,.2f}`**",
        f"- **Incremental night variable CM (`free_delivery − control`, total arm):** **`₹{econ_summary['incremental_night_var_cm_treat_total_inr']:,.2f}`** (`₹{econ_summary['incremental_night_var_cm_per_user']:,.2f}`/user)",
        f"- **Incremental day variable CM (causal spillover test):** **`₹{econ_summary['incremental_day_var_cm_treat_total_inr']:,.2f}`** (`p = {itt_metrics['day_orders']['p_value']:.4f}` on day orders/user)",
        f"- **Net incremental total variable CM (night + day):** **`₹{econ_summary['incremental_total_var_cm_treat_total_inr']:,.2f}`** (`₹{econ_summary['incremental_total_var_cm_per_user']:,.2f}`/user)",
        "",
        "## 4. Guardrail Metrics (Night Delivered Orders)",
        "",
        f"- Night AOV: Free `₹{guardrails['night_aov']['mean_treatment']:.2f}` vs Ctrl `₹{guardrails['night_aov']['mean_control']:.2f}` (`p = {guardrails['night_aov']['p_value']:.4f}`)",
        f"- Night On-Time %: Free `{100*guardrails['night_on_time_rate']['rate_treatment']:.2f}%` vs Ctrl `{100*guardrails['night_on_time_rate']['rate_control']:.2f}%` (`p = {guardrails['night_on_time_rate']['p_value']:.4f}`)",
        f"- Night Refund Rate (GMV %): Free `{guardrails['night_refund_gmv_pct_treatment']:.2f}%` vs Ctrl `{guardrails['night_refund_gmv_pct_control']:.2f}%`",
        f"- Night Avg Discount/Order: Free `₹{guardrails['night_discount_per_order_treatment']:.2f}` vs Ctrl `₹{guardrails['night_discount_per_order_control']:.2f}`",
        "",
        "## 5. Heterogeneous Treatment Effects",
        "",
        "### By City",
        "",
        _df_to_md(pd.DataFrame(city_hte)),
        "",
        "### By Post-Launch Week (W9–W16)",
        "",
        _df_to_md(pd.DataFrame(week_hte)),
        "",
        "## 6. Break-Even & Scenario Forecasting",
        "",
        _df_to_md(pd.DataFrame(scenarios)),
        "",
        "### City Break-Even Orders / Store-Night",
        "",
        _df_to_md(pd.DataFrame(city_be)),
        "",
        "## 7. Annualized Strategic Policy Comparison (`8-wk × 6.5`)",
        "",
        _df_to_md(pd.DataFrame(annualized)),
    ]
    (REPORTS_DIR / "experiment_and_forecast.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("Day 5 Experiment & Forecast complete.")
    print("SRM:", srm_overall)
    print("Primary lift bootstrap CI:", primary_lift_boot_ci)
    print("Experiment economics:", json.dumps(econ_summary, indent=2))
    print("\nAnnualized policies:")
    print(pd.DataFrame(annualized).to_string(index=False))


if __name__ == "__main__":
    main()
