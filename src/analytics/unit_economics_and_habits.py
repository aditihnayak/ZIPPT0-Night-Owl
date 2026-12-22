"""Day 4 Analytics: Unit Economics, Store-Night Grid & Habit/Cohort Analysis.

Run from project root:
    .venv/bin/python -m src.analytics.unit_economics_and_habits

Outputs:
    reports/unit_economics_and_habits.json
    reports/unit_economics_and_habits.md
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
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append(f"{float(v):,.2f}")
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
    stores = pd.read_parquet(PROCESSED_DIR / "stores_clean.parquet")
    customers = pd.read_parquet(PROCESSED_DIR / "customers_clean.parquet")
    exp = pd.read_parquet(PROCESSED_DIR / "experiment_assignment_clean.parquet")
    rcost = pd.read_parquet(PROCESSED_DIR / "cost_rider_by_hour_clean.parquet")
    cost_sheet = json.loads((PROCESSED_DIR / "cost_sheet.json").read_text(encoding="utf-8"))

    gm = float(cost_sheet["gross_margin_on_goods"])
    pkg = float(cost_sheet["packaging_cost_per_order"])
    night_fixed_rate = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    # Join all real orders with parent-attributed refunds, rider cost, store, exp
    df = (
        orders.merge(
            refunds[["parent_order_id", "refund_gmv"]],
            left_on="order_id",
            right_on="parent_order_id",
            how="left",
        )
        .merge(rcost, left_on="hour_ist", right_on="hour", how="left")
        .merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
        .merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
    )
    assert len(df) == len(orders), "Join multiplication detected!"

    df["refund_gmv"] = df["refund_gmv"].fillna(0.0)
    df["is_refunded"] = df["has_refund_record"]
    df["is_delivered"] = df["status"] == "DELIVERED"
    df["on_time"] = np.where(df["is_delivered"], df["delivered_minutes"] <= df["promised_minutes"], np.nan)
    df["net_goods_margin"] = gm * (df["gmv"] - df["discount"])
    df["net_revenue"] = df["net_goods_margin"] + df["delivery_fee"]
    df["var_cm"] = df["net_revenue"] - df["rider_cost_per_order"] - pkg
    df["var_cm_ref_margin_adj"] = df["var_cm"] + gm * df["refund_gmv"]
    df["var_cm_ref_cash_adj"] = df["var_cm"] + df["refund_gmv"]

    # Week index (Week 1 = 2026-08-03 .. Week 16 = 2026-11-16..22)
    start_date = pd.Timestamp("2026-08-03")
    order_dt = pd.to_datetime(df["order_date_ist"])
    df["week_num"] = ((order_dt - start_date).dt.days // 7) + 1
    df["week_start"] = (start_date + pd.to_timedelta((df["week_num"] - 1) * 7, unit="D")).dt.strftime("%Y-%m-%d")
    df["dow"] = order_dt.dt.day_name()
    df["is_weekend"] = order_dt.dt.dayofweek >= 5

    deliv = df[df["is_delivered"]].copy()
    deliv_post = deliv[deliv["since_launch"]].copy()
    night_post = deliv_post[deliv_post["is_night"]].copy()
    day_post = deliv_post[~deliv_post["is_night"]].copy()

    # 1. Explicit 16 x 56 = 896 store-night grid
    ne_stores = stores[stores["night_enabled"]][["store_id", "city_clean"]].copy()
    post_dates = pd.date_range("2026-09-28", "2026-11-22", freq="D").strftime("%Y-%m-%d").tolist()
    grid = ne_stores.assign(_k=1).merge(pd.DataFrame({"order_date_ist": post_dates, "_k": 1}), on="_k").drop(columns="_k")
    grid["fixed_cost_inr"] = night_fixed_rate

    sn_agg = (
        night_post.groupby(["store_id", "order_date_ist"])
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            var_cm=("var_cm", "sum"),
            refund_gmv=("refund_gmv", "sum"),
        )
        .reset_index()
    )
    store_nights = grid.merge(sn_agg, on=["store_id", "order_date_ist"], how="left")
    for c in ["orders", "gmv", "discount", "delivery_fee", "net_revenue", "rider_cost", "var_cm", "refund_gmv"]:
        store_nights[c] = store_nights[c].fillna(0.0)
    store_nights["packaging_cost"] = store_nights["orders"] * pkg
    store_nights["total_cm"] = store_nights["var_cm"] - store_nights["fixed_cost_inr"]
    store_nights["cm_per_order"] = np.where(
        store_nights["orders"] > 0, store_nights["total_cm"] / store_nights["orders"], np.nan
    )
    store_nights["fixed_per_order"] = np.where(
        store_nights["orders"] > 0, store_nights["fixed_cost_inr"] / store_nights["orders"], np.nan
    )
    store_nights["is_profitable_night"] = store_nights["total_cm"] > 0

    sn_summary = {
        "total_store_nights": int(len(store_nights)),
        "zero_delivered_order_nights": int((store_nights["orders"] == 0).sum()),
        "total_fixed_cost_inr": float(store_nights["fixed_cost_inr"].sum()),
        "orders_per_store_night_min": int(store_nights["orders"].min()),
        "orders_per_store_night_p25": float(store_nights["orders"].quantile(0.25)),
        "orders_per_store_night_median": float(store_nights["orders"].median()),
        "orders_per_store_night_p75": float(store_nights["orders"].quantile(0.75)),
        "orders_per_store_night_max": int(store_nights["orders"].max()),
        "orders_per_store_night_mean": float(store_nights["orders"].mean()),
        "profitable_store_nights": int(store_nights["is_profitable_night"].sum()),
        "profitable_store_nights_pct": round(100.0 * float(store_nights["is_profitable_night"].mean()), 2),
    }

    # 2. Store-level night profitability (all 16 night-enabled stores)
    store_perf = (
        store_nights.groupby(["store_id", "city_clean"])
        .agg(
            store_nights=("order_date_ist", "size"),
            night_orders=("orders", "sum"),
            orders_per_night=("orders", "mean"),
            gmv=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            fixed_cost=("fixed_cost_inr", "sum"),
            var_cm=("var_cm", "sum"),
            total_cm=("total_cm", "sum"),
            refund_gmv=("refund_gmv", "sum"),
            profitable_nights=("is_profitable_night", "sum"),
        )
        .reset_index()
    )
    store_perf["aov"] = store_perf["gmv"] / store_perf["night_orders"]
    store_perf["var_cm_per_order"] = store_perf["var_cm"] / store_perf["night_orders"]
    store_perf["fixed_per_order"] = store_perf["fixed_cost"] / store_perf["night_orders"]
    store_perf["cm_per_order"] = store_perf["total_cm"] / store_perf["night_orders"]
    store_perf["cm_ref_margin_adj_per_order"] = (
        store_perf["total_cm"] + gm * store_perf["refund_gmv"]
    ) / store_perf["night_orders"]
    store_perf["breakeven_orders_per_night"] = np.where(
        store_perf["var_cm_per_order"] > 0,
        night_fixed_rate / store_perf["var_cm_per_order"],
        np.nan,
    )
    store_perf = store_perf.sort_values("cm_per_order", ascending=True).reset_index(drop=True)

    # 3. City waterfall (Night & Day post-launch)
    city_rows = []
    for seg_label, seg_df, is_n in [("night", night_post, True), ("day", day_post, False)]:
        for city, g in seg_df.groupby("city_clean"):
            n = len(g)
            fixed = float(store_nights.loc[store_nights["city_clean"] == city, "fixed_cost_inr"].sum()) if is_n else 0.0
            net_goods = float(g["net_goods_margin"].sum())
            deliv_fee = float(g["delivery_fee"].sum())
            net_rev = float(g["net_revenue"].sum())
            rider = float(g["rider_cost_per_order"].sum())
            pack = float(pkg * n)
            var_cm = float(g["var_cm"].sum())
            tot_cm = var_cm - fixed
            ref_abs = float((-g["refund_gmv"]).sum())
            city_rows.append(
                {
                    "segment": seg_label,
                    "city": city,
                    "orders": int(n),
                    "gmv_inr": round(float(g["gmv"].sum()), 2),
                    "aov_inr": round(float(g["gmv"].mean()), 2),
                    "discount_inr": round(float(g["discount"].sum()), 2),
                    "net_goods_margin_inr": round(net_goods, 2),
                    "delivery_fee_inr": round(deliv_fee, 2),
                    "net_revenue_inr": round(net_rev, 2),
                    "rider_cost_inr": round(rider, 2),
                    "packaging_cost_inr": round(pack, 2),
                    "fixed_night_cost_inr": round(fixed, 2),
                    "var_cm_inr": round(var_cm, 2),
                    "var_cm_per_order": round(var_cm / n, 2),
                    "fixed_per_order": round(fixed / n, 2),
                    "total_cm_inr": round(tot_cm, 2),
                    "cm_per_order": round(tot_cm / n, 2),
                    "refund_rate_pct": round(100.0 * ref_abs / float(g["gmv"].sum()), 2),
                    "on_time_pct": round(100.0 * float(g["on_time"].mean()), 2),
                    "cm_ref_margin_adj_per_order": round((tot_cm - gm * ref_abs) / n, 2),
                    "cm_ref_cash_adj_per_order": round((tot_cm - ref_abs) / n, 2),
                }
            )
    city_waterfall = pd.DataFrame(city_rows)

    # Overall waterfall summary (Night vs Day post-launch)
    overall_wf = []
    for seg_label, seg_df, is_n in [("night", night_post, True), ("day", day_post, False)]:
        n = len(seg_df)
        fixed = float(store_nights["fixed_cost_inr"].sum()) if is_n else 0.0
        var_cm = float(seg_df["var_cm"].sum())
        tot_cm = var_cm - fixed
        ref_abs = float((-seg_df["refund_gmv"]).sum())
        overall_wf.append(
            {
                "segment": seg_label,
                "orders": int(n),
                "gmv_per_order": round(float(seg_df["gmv"].mean()), 2),
                "discount_per_order": round(float(seg_df["discount"].mean()), 2),
                "net_goods_margin_per_order": round(float(seg_df["net_goods_margin"].mean()), 2),
                "delivery_fee_per_order": round(float(seg_df["delivery_fee"].mean()), 2),
                "net_revenue_per_order": round(float(seg_df["net_revenue"].mean()), 2),
                "rider_cost_per_order": round(float(seg_df["rider_cost_per_order"].mean()), 2),
                "packaging_cost_per_order": round(pkg, 2),
                "var_cm_per_order": round(var_cm / n, 2),
                "fixed_cost_per_order": round(fixed / n, 2),
                "cm_per_order": round(tot_cm / n, 2),
                "refund_margin_adj_per_order": round(-(gm * ref_abs) / n, 2),
                "cm_ref_margin_adj_per_order": round((tot_cm - gm * ref_abs) / n, 2),
                "total_cm_inr": round(tot_cm, 2),
                "total_cm_ref_margin_adj_inr": round(tot_cm - gm * ref_abs, 2),
            }
        )
    overall_wf_df = pd.DataFrame(overall_wf)

    # 4. Hourly profile (post-launch delivered, hours 0..23)
    hourly = (
        deliv_post.groupby("hour_ist")
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            aov=("gmv", "mean"),
            delivery_fee_avg=("delivery_fee", "mean"),
            net_revenue=("net_revenue", "sum"),
            rider_cost_avg=("rider_cost_per_order", "mean"),
            var_cm=("var_cm", "sum"),
            on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
            refund_gmv=("refund_gmv", lambda s: (-s).sum()),
        )
        .reset_index()
    )
    hourly["var_cm_per_order"] = hourly["var_cm"] / hourly["orders"]
    hourly["refund_rate_pct"] = 100.0 * hourly["refund_gmv"] / hourly["gmv"]
    hourly["is_night"] = hourly["hour_ist"] < 4
    # Allocate night fixed cost evenly across 4 night hours for directional view
    hourly_fixed_share = night_fixed_rate * len(store_nights) / 4.0
    hourly["est_fixed_alloc"] = np.where(hourly["is_night"], hourly_fixed_share, 0.0)
    hourly["est_total_cm"] = hourly["var_cm"] - hourly["est_fixed_alloc"]
    hourly["est_cm_per_order"] = hourly["est_total_cm"] / hourly["orders"]

    # 5. Weekly trend (Weeks 1-16, delivered orders)
    weekly = (
        deliv.groupby(["week_num", "week_start"])
        .agg(
            total_orders=("order_id", "size"),
            night_orders=("is_night", "sum"),
            day_orders=("is_night", lambda s: (~s).sum()),
            total_gmv=("gmv", "sum"),
            night_gmv=("gmv", lambda s: s[deliv.loc[s.index, "is_night"]].sum()),
            day_gmv=("gmv", lambda s: s[~deliv.loc[s.index, "is_night"]].sum()),
            night_var_cm=("var_cm", lambda s: s[deliv.loc[s.index, "is_night"]].sum()),
            day_var_cm=("var_cm", lambda s: s[~deliv.loc[s.index, "is_night"]].sum()),
            on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
        )
        .reset_index()
    )
    weekly["since_launch"] = weekly["week_num"] >= 9
    weekly["night_share_pct"] = np.where(
        weekly["total_orders"] > 0, 100.0 * weekly["night_orders"] / weekly["total_orders"], 0.0
    )
    weekly["night_fixed_cost"] = np.where(weekly["since_launch"], len(ne_stores) * 7 * night_fixed_rate, 0.0)
    weekly["night_total_cm"] = np.where(
        weekly["since_launch"], weekly["night_var_cm"] - weekly["night_fixed_cost"], 0.0
    )
    weekly["night_cm_per_order"] = np.where(
        weekly["night_orders"] > 0, weekly["night_total_cm"] / weekly["night_orders"], np.nan
    )
    weekly["day_cm_per_order"] = weekly["day_var_cm"] / weekly["day_orders"]

    # 6. Cancellation rate (all real orders, post-launch)
    post_all = df[df["since_launch"]]
    cancel_summary = (
        post_all.groupby("is_night")
        .agg(
            total_real_orders=("order_id", "size"),
            delivered=("is_delivered", "sum"),
            cancelled=("is_delivered", lambda s: (~s).sum()),
        )
        .reset_index()
    )
    cancel_summary["segment"] = np.where(cancel_summary["is_night"], "night", "day")
    cancel_summary["cancel_rate_pct"] = 100.0 * cancel_summary["cancelled"] / cancel_summary["total_real_orders"]

    # 7. Weekday vs Weekend night performance
    dow_night = (
        night_post.groupby("is_weekend")
        .agg(
            orders=("order_id", "size"),
            aov=("gmv", "mean"),
            var_cm=("var_cm", "sum"),
            on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
            refund_gmv=("refund_gmv", lambda s: (-s).sum()),
            gmv=("gmv", "sum"),
        )
        .reset_index()
    )
    n_weekend_days = int(pd.to_datetime(post_dates).dayofweek.isin([5, 6]).sum())
    n_weekday_days = len(post_dates) - n_weekend_days
    dow_night["days"] = np.where(dow_night["is_weekend"], n_weekend_days, n_weekday_days)
    dow_night["orders_per_store_night"] = dow_night["orders"] / (dow_night["days"] * len(ne_stores))
    dow_night["fixed_cost"] = dow_night["days"] * len(ne_stores) * night_fixed_rate
    dow_night["total_cm"] = dow_night["var_cm"] - dow_night["fixed_cost"]
    dow_night["cm_per_order"] = dow_night["total_cm"] / dow_night["orders"]
    dow_night["refund_rate_pct"] = 100.0 * dow_night["refund_gmv"] / dow_night["gmv"]
    dow_night["period"] = np.where(dow_night["is_weekend"], "weekend", "weekday")

    # 8. Promo economics (night post-launch)
    promo_night = (
        night_post.assign(promo_label=night_post["promo_code"].fillna("NONE"))
        .groupby("promo_label")
        .agg(
            orders=("order_id", "size"),
            aov=("gmv", "mean"),
            avg_discount=("discount", "mean"),
            avg_deliv_fee=("delivery_fee", "mean"),
            var_cm_per_order=("var_cm", "mean"),
            on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
        )
        .reset_index()
    )
    promo_night["order_share_pct"] = 100.0 * promo_night["orders"] / len(night_post)

    # 9. Habit formation & cohort analysis
    cust_night_counts = night_post.groupby("customer_id").size()
    freq_dist = (
        cust_night_counts.clip(upper=5)
        .value_counts()
        .sort_index()
        .rename_axis("night_orders_bucket")
        .reset_index(name="customers")
    )
    freq_dist["bucket_label"] = freq_dist["night_orders_bucket"].apply(lambda x: "5+" if x == 5 else str(int(x)))
    freq_dist["pct_of_night_buyers"] = 100.0 * freq_dist["customers"] / len(cust_night_counts)
    freq_dist["order_count_in_bucket"] = [
        int(cust_night_counts[cust_night_counts == i].sum()) if i < 5 else int(cust_night_counts[cust_night_counts >= 5].sum())
        for i in freq_dist["night_orders_bucket"]
    ]
    freq_dist["pct_of_night_orders"] = 100.0 * freq_dist["order_count_in_bucket"] / len(night_post)

    # Weekly night cohort retention (first night order week -> active in week+k)
    first_night_wk = night_post.groupby("customer_id")["week_num"].min().rename("cohort_week")
    night_wk_pairs = night_post[["customer_id", "week_num"]].drop_duplicates().merge(first_night_wk, on="customer_id")
    night_wk_pairs["wk_offset"] = night_wk_pairs["week_num"] - night_wk_pairs["cohort_week"]
    cohort_sizes = first_night_wk.value_counts().sort_index()
    cohort_mat = (
        night_wk_pairs.groupby(["cohort_week", "wk_offset"])["customer_id"]
        .nunique()
        .unstack(fill_value=0)
    )
    cohort_pct = cohort_mat.div(cohort_sizes, axis=0) * 100.0
    cohort_records = []
    for cw in sorted(cohort_pct.index):
        rec = {"cohort_week": int(cw), "cohort_size": int(cohort_sizes.loc[cw])}
        for k in range(0, 8):
            if cw + k <= 16 and k in cohort_pct.columns:
                rec[f"w{k}"] = round(float(cohort_pct.loc[cw, k]), 1)
            else:
                rec[f"w{k}"] = None
        cohort_records.append(rec)

    # Inter-order gap for repeat night customers
    np_sorted = night_post.sort_values(["customer_id", "created_at_ist"])
    gaps = np_sorted.groupby("customer_id")["created_at_ist"].diff().dt.total_seconds().dropna() / 86400.0
    gap_summary = {
        "repeat_intervals": int(len(gaps)),
        "median_days": round(float(gaps.median()), 2),
        "mean_days": round(float(gaps.mean()), 2),
        "p25_days": round(float(gaps.quantile(0.25)), 2),
        "p75_days": round(float(gaps.quantile(0.75)), 2),
    }

    # Growth thesis test: Compare pre- vs post-launch DAY orders per user for night adopters vs non-adopters
    night_adopters = set(cust_night_counts.index)
    pre_day = deliv[(~deliv["since_launch"]) & (~deliv["is_night"])].groupby("customer_id").size().rename("pre_day_orders")
    post_day = day_post.groupby("customer_id").size().rename("post_day_orders")
    cust_habit = (
        customers[["customer_id", "city_clean"]]
        .merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
        .merge(pre_day, on="customer_id", how="left")
        .merge(post_day, on="customer_id", how="left")
        .merge(cust_night_counts.rename("post_night_orders"), on="customer_id", how="left")
    )
    cust_habit[["pre_day_orders", "post_day_orders", "post_night_orders"]] = cust_habit[
        ["pre_day_orders", "post_day_orders", "post_night_orders"]
    ].fillna(0)
    cust_habit["is_night_adopter"] = cust_habit["customer_id"].isin(night_adopters)
    adopter_comp = (
        cust_habit.groupby("is_night_adopter")
        .agg(
            users=("customer_id", "size"),
            pre_day_per_user=("pre_day_orders", "mean"),
            post_day_per_user=("post_day_orders", "mean"),
            post_night_per_user=("post_night_orders", "mean"),
        )
        .reset_index()
    )
    adopter_comp["day_change_abs"] = adopter_comp["post_day_per_user"] - adopter_comp["pre_day_per_user"]
    adopter_comp["day_change_pct"] = 100.0 * adopter_comp["day_change_abs"] / adopter_comp["pre_day_per_user"]
    adopter_comp["segment"] = np.where(adopter_comp["is_night_adopter"], "night_adopters", "non_adopters")

    # Also night orders share of city-level night-enabled customer base
    city_repeat = (
        night_post.groupby(["city_clean", "customer_id"])
        .size()
        .reset_index(name="n")
        .groupby("city_clean")
        .agg(night_buyers=("customer_id", "size"), repeat_buyers=("n", lambda s: int((s >= 2).sum())))
        .reset_index()
    )
    city_repeat["repeat_rate_pct"] = 100.0 * city_repeat["repeat_buyers"] / city_repeat["night_buyers"]

    # Also night customer value segmentation (experiment arm breakdown of habit)
    repeat_by_exp = (
        night_post.groupby(["experiment_group", "customer_id"])
        .size()
        .reset_index(name="n")
        .groupby("experiment_group")
        .agg(
            night_buyers=("customer_id", "size"),
            repeat_buyers=("n", lambda s: int((s >= 2).sum())),
            avg_night_orders_per_buyer=("n", "mean"),
        )
        .reset_index()
    )
    repeat_by_exp["repeat_rate_pct"] = 100.0 * repeat_by_exp["repeat_buyers"] / repeat_by_exp["night_buyers"]

    # Pre- vs post-launch overall daily order rate (check total business impact)
    pre_deliv = deliv[~deliv["since_launch"]]
    total_pre_post = {
        "pre_weeks": 8,
        "post_weeks": 8,
        "pre_delivered_orders": int(len(pre_deliv)),
        "post_delivered_orders": int(len(deliv_post)),
        "post_day_delivered_orders": int(len(day_post)),
        "post_night_delivered_orders": int(len(night_post)),
        "day_orders_wow_change_pct": round(100.0 * (len(day_post) - len(pre_deliv)) / len(pre_deliv), 2),
        "total_orders_change_pct": round(100.0 * (len(deliv_post) - len(pre_deliv)) / len(pre_deliv), 2),
        "unique_night_buyers": int(len(night_adopters)),
        "night_penetration_pct_of_all_customers": round(100.0 * len(night_adopters) / len(customers), 2),
    }

    payload = {
        "store_night_summary": sn_summary,
        "overall_waterfall": overall_wf,
        "city_waterfall": city_rows,
        "store_performance": store_perf.round(2).to_dict(orient="records"),
        "hourly_profile": hourly.round(2).to_dict(orient="records"),
        "weekly_trends": weekly.round(2).to_dict(orient="records"),
        "cancellation_summary": cancel_summary.round(2).to_dict(orient="records"),
        "weekday_vs_weekend_night": dow_night.round(2).to_dict(orient="records"),
        "promo_night": promo_night.round(2).to_dict(orient="records"),
        "night_frequency_dist": freq_dist.round(2).to_dict(orient="records"),
        "cohort_retention_pct": cohort_records,
        "inter_order_gap_days": gap_summary,
        "adopter_vs_non_adopter_day_orders": adopter_comp.round(4).to_dict(orient="records"),
        "city_repeat_rate": city_repeat.round(2).to_dict(orient="records"),
        "repeat_by_experiment_group": repeat_by_exp.round(4).to_dict(orient="records"),
        "pre_vs_post_totals": total_pre_post,
    }
    payload = _clean_json(payload)
    (REPORTS_DIR / "unit_economics_and_habits.json").write_text(
        json.dumps(payload, indent=2, allow_nan=False), encoding="utf-8"
    )

    # Save concise markdown report
    md = [
        "# Day 4 — Unit Economics, Store-Night Grid & Habit Analysis",
        "",
        "Generated automatically by `.venv/bin/python -m src.analytics.unit_economics_and_habits`.",
        "",
        "## 1. Store-Night Calendar Grid Summary (`16 night-enabled stores × 56 nights`)",
        "",
        f"- Total store-nights: **`{sn_summary['total_store_nights']}`** (empty 0-order nights: **`{sn_summary['zero_delivered_order_nights']}`**)",
        f"- Total fixed overnight store cost: **`₹{sn_summary['total_fixed_cost_inr']:,.2f}`** (`₹2,300/store-night`)",
        f"- Orders per store-night: min **`{sn_summary['orders_per_store_night_min']}`**, median **`{sn_summary['orders_per_store_night_median']:.1f}`**, mean **`{sn_summary['orders_per_store_night_mean']:.2f}`**, max **`{sn_summary['orders_per_store_night_max']}`**",
        f"- Profitable store-nights (`total_cm > 0`): **`{sn_summary['profitable_store_nights']}` / `{sn_summary['total_store_nights']}` (`{sn_summary['profitable_store_nights_pct']:.2f}%`)**",
        "",
        "## 2. Per-Order Contribution Margin Waterfall (Since Launch)",
        "",
        _df_to_md(overall_wf_df),
        "",
        "## 3. City × Segment Economics (Since Launch)",
        "",
        _df_to_md(
            city_waterfall[
                [
                    "segment", "city", "orders", "aov_inr", "var_cm_per_order",
                    "fixed_per_order", "cm_per_order", "cm_ref_margin_adj_per_order",
                    "total_cm_inr", "on_time_pct", "refund_rate_pct",
                ]
            ]
        ),
        "",
        "## 4. All 16 Night-Enabled Stores (Worst to Best CM/Order)",
        "",
        _df_to_md(
            store_perf[
                [
                    "store_id", "city_clean", "night_orders", "orders_per_night",
                    "aov", "var_cm_per_order", "fixed_per_order", "cm_per_order",
                    "total_cm", "breakeven_orders_per_night", "profitable_nights",
                ]
            ].round(2)
        ),
        "",
        "## 5. Weekday vs Weekend (Night Delivered Orders)",
        "",
        _df_to_md(
            dow_night[
                ["period", "days", "orders", "orders_per_store_night", "aov", "cm_per_order", "total_cm", "on_time_pct", "refund_rate_pct"]
            ].round(2)
        ),
        "",
        "## 6. Night Promo Economics",
        "",
        _df_to_md(promo_night.round(2)),
        "",
        "## 7. Night Order Frequency & Repeat Behavior",
        "",
        _df_to_md(freq_dist[["bucket_label", "customers", "pct_of_night_buyers", "order_count_in_bucket", "pct_of_night_orders"]].round(2)),
        "",
        f"- Repeat inter-order gap: median **`{gap_summary['median_days']}` days**, mean **`{gap_summary['mean_days']}` days** (IQR `{gap_summary['p25_days']}–{gap_summary['p75_days']}` days across `{gap_summary['repeat_intervals']:,}` gaps).",
        "",
        "### Repeat Rate by City",
        "",
        _df_to_md(city_repeat.round(2)),
        "",
        "### Repeat Rate by Experiment Group",
        "",
        _df_to_md(repeat_by_exp.round(3)),
        "",
        "## 8. Growth Thesis Check: Night Adopters vs Non-Adopters (Day Orders/User)",
        "",
        _df_to_md(adopter_comp[["segment", "users", "pre_day_per_user", "post_day_per_user", "day_change_abs", "day_change_pct", "post_night_per_user"]].round(4)),
        "",
        "> **Selection-bias caution:** Night adopters are self-selected power users — observe whether their pre-launch daytime order rate was *already* higher! The randomized experiment in Day 5 provides the **causal** spillover test.",
        "",
        "## 9. Weekly Night Order & Economics Trend (W9–W16)",
        "",
        _df_to_md(
            weekly[weekly["since_launch"]][
                ["week_num", "week_start", "day_orders", "night_orders", "night_share_pct", "night_fixed_cost", "night_total_cm", "night_cm_per_order", "on_time_pct"]
            ].round(2)
        ),
        "",
        "## 10. Pre- vs Post-Launch Totals",
        "",
        f"- Pre-launch 8 weeks delivered orders (day only): **`{total_pre_post['pre_delivered_orders']:,}`**",
        f"- Post-launch 8 weeks delivered orders: **`{total_pre_post['post_delivered_orders']:,}`** (Day: `{total_pre_post['post_day_delivered_orders']:,}`, `{total_pre_post['day_orders_wow_change_pct']:+.2f}%` vs pre; Night: `{total_pre_post['post_night_delivered_orders']:,}`; Total: `{total_pre_post['total_orders_change_pct']:+.2f}%`)",
        f"- Unique night buyers: **`{total_pre_post['unique_night_buyers']:,}`** (**`{total_pre_post['night_penetration_pct_of_all_customers']:.2f}%`** of all 42,000 customers)",
        "",
        "## 11. Cancellation Rates (Since Launch, Real Non-Refund Orders)",
        "",
        _df_to_md(cancel_summary[["segment", "total_real_orders", "delivered", "cancelled", "cancel_rate_pct"]].round(2)),
    ]
    (REPORTS_DIR / "unit_economics_and_habits.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("Day 4 Unit Economics & Habit Analysis complete.")
    print(json.dumps(sn_summary, indent=2))
    print("\nOverall Waterfall:")
    print(overall_wf_df.to_string(index=False))
    print("\nAdopter vs Non-Adopter:")
    print(adopter_comp[["segment", "users", "pre_day_per_user", "post_day_per_user", "day_change_pct", "post_night_per_user"]].to_string(index=False))


if __name__ == "__main__":
    main()
