"""Read-only profiling script for Day 1 raw dataset inspection.

Never modifies any file inside data/raw/.
Generates reports/raw_profile.json with exact counts and diagnostics.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.utils.config import RAW_DIR, REPORTS_DIR


def profile_dataframe(name: str, df: pd.DataFrame) -> dict:
    cols = []
    for col in df.columns:
        s = df[col]
        null_count = int(s.isna().sum())
        empty_str_count = 0
        if pd.api.types.is_string_dtype(s) or s.dtype == object:
            empty_str_count = int((s.dropna().astype(str).str.strip() == "").sum())
        sample_vals = [str(v) for v in s.dropna().unique()[:5]]
        col_info = {
            "name": col,
            "dtype": str(s.dtype),
            "null_count": null_count,
            "null_pct": round(100.0 * null_count / max(len(df), 1), 4),
            "empty_string_count": empty_str_count,
            "nunique_non_null": int(s.nunique(dropna=True)),
            "sample_values": sample_vals,
        }
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            non_null = s.dropna()
            if len(non_null) > 0:
                col_info.update(
                    {
                        "min": float(non_null.min()),
                        "p25": float(non_null.quantile(0.25)),
                        "median": float(non_null.median()),
                        "p75": float(non_null.quantile(0.75)),
                        "max": float(non_null.max()),
                        "negative_count": int((non_null < 0).sum()),
                        "zero_count": int((non_null == 0).sum()),
                    }
                )
        cols.append(col_info)

    return {
        "file": name,
        "rows": int(len(df)),
        "columns_count": int(len(df.columns)),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "columns": cols,
    }


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    orders = pd.read_csv(RAW_DIR / "orders.csv", keep_default_na=True, dtype_backend="numpy_nullable")
    # Also read raw strings for created_at to preserve exact formatting
    orders_raw_str = pd.read_csv(
        RAW_DIR / "orders.csv",
        usecols=["order_id", "created_at", "source_system", "city", "status", "is_test", "promo_code"],
        dtype=str,
        keep_default_na=False,
    )
    customers = pd.read_csv(RAW_DIR / "customers.csv", dtype_backend="numpy_nullable")
    stores = pd.read_csv(RAW_DIR / "stores.csv", dtype_backend="numpy_nullable")
    riders = pd.read_csv(RAW_DIR / "riders.csv", dtype_backend="numpy_nullable")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype_backend="numpy_nullable")
    rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv", dtype_backend="numpy_nullable")
    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    inventory = [
        profile_dataframe("orders.csv", orders),
        profile_dataframe("customers.csv", customers),
        profile_dataframe("stores.csv", stores),
        profile_dataframe("riders.csv", riders),
        profile_dataframe("experiment_assignment.csv", exp),
        profile_dataframe("cost_rider_by_hour.csv", rider_cost),
    ]

    # Deep checks on orders
    dup_order_id_all = orders[orders.duplicated(subset=["order_id"], keep=False)].sort_values("order_id")
    dup_status_breakdown = (
        dup_order_id_all.groupby("order_id")["status"]
        .apply(lambda s: "|".join(sorted(s.astype(str).tolist())))
        .value_counts()
        .to_dict()
    )

    # Exact duplicate rows vs duplicate (order_id, status)
    exact_dup_orders = int(orders.duplicated().sum())
    non_refund_orders = orders[orders["status"] != "REFUNDED"]
    dup_non_refund_ids = int(non_refund_orders.duplicated(subset=["order_id"]).sum())
    exact_dup_non_refund = int(non_refund_orders.duplicated().sum())
    refund_rows = orders[orders["status"] == "REFUNDED"]
    dup_refund_ids = int(refund_rows.duplicated(subset=["order_id"]).sum())
    exact_dup_refunds = int(refund_rows.duplicated().sum())

    # Check if duplicate non-refund order_ids have conflicting values
    non_refund_dups_df = non_refund_orders[non_refund_orders.duplicated(subset=["order_id"], keep=False)]
    conflicting_non_refund_ids = 0
    if len(non_refund_dups_df) > 0:
        nunique_per_id = non_refund_dups_df.groupby("order_id").nunique(dropna=False)
        conflicting_non_refund_ids = int((nunique_per_id.drop(columns=[], errors="ignore").max(axis=1) > 1).sum())

    # Timestamps & source_system inspection
    created_raw = orders_raw_str["created_at"]
    has_z = created_raw.str.endswith("Z")
    has_t = created_raw.str.contains("T", regex=False)
    has_offset = created_raw.str.contains(r"[+-]\d{2}:\d{2}$", regex=True)
    ts_pattern_by_source = (
        pd.DataFrame(
            {
                "source_system": orders_raw_str["source_system"],
                "has_Z": has_z,
                "has_T": has_t,
                "has_offset": has_offset,
            }
        )
        .value_counts()
        .reset_index(name="count")
        .to_dict(orient="records")
    )

    # Test parsing timestamps
    parsed_utc_z = pd.to_datetime(created_raw[has_z], utc=True, errors="coerce")
    parsed_naive = pd.to_datetime(created_raw[~has_z & ~has_offset], errors="coerce")
    invalid_z = int(parsed_utc_z.isna().sum())
    invalid_naive = int(parsed_naive.isna().sum())

    # Check hour distributions to confirm timezone of naive vs Z timestamps!
    z_utc_hours = parsed_utc_z.dt.hour.value_counts().sort_index().to_dict()
    z_ist_hours = parsed_utc_z.dt.tz_convert("Asia/Kolkata").dt.hour.value_counts().sort_index().to_dict()
    naive_hours = parsed_naive.dt.hour.value_counts().sort_index().to_dict()

    # Check launch date boundary in naive vs Z (converted to IST)
    z_ist = parsed_utc_z.dt.tz_convert("Asia/Kolkata")
    z_min_ist = str(z_ist.min())
    z_max_ist = str(z_ist.max())
    naive_min = str(parsed_naive.min())
    naive_max = str(parsed_naive.max())

    # Compare city distributions across tables
    city_counts = {
        "orders_raw": orders_raw_str["city"].value_counts(dropna=False).to_dict(),
        "customers": customers["city"].value_counts(dropna=False).to_dict(),
        "stores": stores["city"].value_counts(dropna=False).to_dict(),
        "riders": riders["city"].value_counts(dropna=False).to_dict(),
    }

    # Check city mismatches between order (stripped+title) and customer/store/rider
    orders_city_norm = orders["city"].astype(str).str.strip().str.title()
    city_map_preview = {
        "Blr": "Bengaluru",
        "Banglore": "Bengaluru",
        "Bangalore": "Bengaluru",
        "Bengaluru": "Bengaluru",
        "Gurgaon": "Gurugram",
        "Gurugram": "Gurugram",
        "Hyd": "Hyderabad",
        "Hyderabad": "Hyderabad",
        "Bom": "Mumbai",
        "Bombay": "Mumbai",
        "Mumbai": "Mumbai",
    }
    orders_city_mapped = orders_city_norm.map(lambda c: city_map_preview.get(c, c))

    # Foreign key checks
    fk_checks = {
        "orders_customer_orphans": int((~orders["customer_id"].isin(customers["customer_id"])).sum()),
        "orders_store_orphans": int((~orders["store_id"].isin(stores["store_id"])).sum()),
        "orders_rider_orphans": int((~orders["rider_id"].isin(riders["rider_id"])).sum()),
        "orders_rider_nulls": int(orders["rider_id"].isna().sum()),
        "exp_customer_orphans": int((~exp["customer_id"].isin(customers["customer_id"])).sum()),
        "customers_without_exp": int((~customers["customer_id"].isin(exp["customer_id"])).sum()),
    }

    # Dimension PK checks
    pk_checks = {
        "customers_dup_id": int(customers.duplicated(subset=["customer_id"]).sum()),
        "stores_dup_id": int(stores.duplicated(subset=["store_id"]).sum()),
        "riders_dup_id": int(riders.duplicated(subset=["rider_id"]).sum()),
        "exp_dup_customer_id": int(exp.duplicated(subset=["customer_id"]).sum()),
        "rider_cost_dup_hour": int(rider_cost.duplicated(subset=["hour"]).sum()),
        "rider_cost_hours_complete_0_23": sorted(rider_cost["hour"].tolist()) == list(range(24)),
    }

    # Status, is_test, promo_code, experiment_group
    status_counts = orders["status"].value_counts(dropna=False).to_dict()
    is_test_counts = orders["is_test"].value_counts(dropna=False).to_dict()
    is_test_by_status = (
        orders.groupby(["is_test", "status"], dropna=False).size().reset_index(name="count").to_dict(orient="records")
    )
    promo_counts = orders_raw_str["promo_code"].value_counts(dropna=False).to_dict()
    exp_group_counts = exp["experiment_group"].value_counts(dropna=False).to_dict()
    exp_assigned_at_counts = exp["assigned_at"].value_counts(dropna=False).to_dict()

    # Negative value checks by status
    neg_by_status = {}
    for num_col in ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]:
        s = orders[num_col]
        neg_df = orders[s < 0]["status"].value_counts(dropna=False).to_dict()
        zero_df = orders[s == 0]["status"].value_counts(dropna=False).to_dict()
        null_df = orders[s.isna()]["status"].value_counts(dropna=False).to_dict()
        neg_by_status[num_col] = {
            "negative_by_status": {str(k): int(v) for k, v in neg_df.items()},
            "zero_by_status": {str(k): int(v) for k, v in zero_df.items()},
            "null_by_status": {str(k): int(v) for k, v in null_df.items()},
        }

    # Refund deep dive
    refund_parent_orders = orders[orders["order_id"].isin(refund_rows["order_id"]) & (orders["status"] != "REFUNDED")]
    refund_without_parent = int((~refund_rows["order_id"].isin(non_refund_orders["order_id"])).sum())
    refund_parent_status = refund_parent_orders["status"].value_counts(dropna=False).to_dict()
    refund_is_test = refund_rows["is_test"].value_counts(dropna=False).to_dict()
    refund_source_system = refund_rows["source_system"].value_counts(dropna=False).to_dict()

    # Compare refund gmv to parent gmv (exact full vs partial refunds)
    def safe_float(val):
        return None if pd.isna(val) else float(val)

    parent_gmv = (
        non_refund_orders.drop_duplicates(subset=["order_id"])[["order_id", "gmv", "discount", "delivery_fee"]]
        .rename(columns={"gmv": "parent_gmv", "discount": "parent_discount", "delivery_fee": "parent_delivery_fee"})
    )
    refund_vs_parent = refund_rows.merge(parent_gmv, on="order_id", how="left")
    refund_vs_parent["gmv_ratio"] = (-refund_vs_parent["gmv"]) / refund_vs_parent["parent_gmv"]
    ratio_non_null = refund_vs_parent["gmv_ratio"].dropna()
    full_refund_count = int((ratio_non_null.round(4) == 1.0).sum())
    partial_refund_count = int((ratio_non_null.round(4) < 1.0).sum())
    over_refund_count = int((ratio_non_null.round(4) > 1.0).sum())
    refund_sample = refund_vs_parent.head(10).to_dict(orient="records")

    # Check suspicious / potential test orders where is_test == False
    non_test = orders[orders["is_test"] == False]  # noqa: E712
    potential_test_signals = {
        "customer_id_contains_test": int(non_test["customer_id"].astype(str).str.contains("test", case=False, na=False).sum()),
        "order_id_contains_test": int(non_test["order_id"].astype(str).str.contains("test", case=False, na=False).sum()),
        "gmv_zero_non_test": int((non_test["gmv"] == 0).sum()),
        "gmv_lt_10_non_test": int(((non_test["gmv"] > 0) & (non_test["gmv"] < 10)).sum()),
        "gmv_gt_5000_non_test": int((non_test["gmv"] > 5000).sum()),
        "delivered_minutes_gt_60_non_test": int((non_test["delivered_minutes"] > 60).sum()),
        "discount_gt_gmv_non_test": int((non_test["discount"] > non_test["gmv"]).sum()),
        "test_true_rows": int((orders["is_test"] == True).sum()),  # noqa: E712
        "test_true_unique_order_ids": int(orders[orders["is_test"] == True]["order_id"].nunique()),  # noqa: E712
        "test_true_customer_ids_sample": orders[orders["is_test"] == True]["customer_id"].unique()[:10].tolist(),  # noqa: E712
        "test_true_order_ids_sample": orders[orders["is_test"] == True]["order_id"].unique()[:10].tolist(),  # noqa: E712
        "test_true_gmv_min_max": [
            safe_float(orders[orders["is_test"] == True]["gmv"].min()),  # noqa: E712
            safe_float(orders[orders["is_test"] == True]["gmv"].max()),  # noqa: E712
        ],
    }

    # Check city/store/rider consistency
    orders_with_store = orders.merge(stores.rename(columns={"city": "store_city"}), on="store_id", how="left")
    orders_with_store = orders_with_store.merge(customers.rename(columns={"city": "customer_city"}), on="customer_id", how="left")
    orders_with_store = orders_with_store.merge(riders.rename(columns={"city": "rider_city"}), on="rider_id", how="left")
    orders_with_store["norm_city"] = orders_city_mapped
    city_mismatch_store = int((orders_with_store["norm_city"] != orders_with_store["store_city"]).sum())
    city_mismatch_customer = int((orders_with_store["norm_city"] != orders_with_store["customer_city"]).sum())
    city_mismatch_rider = int((orders_with_store["norm_city"] != orders_with_store["rider_city"]).sum())

    # Check night store orders before launch
    raw_df = pd.DataFrame(
        {
            "order_id": orders["order_id"],
            "created_at": created_raw,
            "source_system": orders_raw_str["source_system"],
            "is_test": orders["is_test"],
            "status": orders["status"],
        }
    )

    report = {
        "inventory": inventory,
        "cost_sheet": cost_sheet,
        "pk_checks": pk_checks,
        "fk_checks": fk_checks,
        "duplicates": {
            "exact_duplicate_rows_all": exact_dup_orders,
            "dup_non_refund_order_ids": dup_non_refund_ids,
            "exact_dup_non_refund_rows": exact_dup_non_refund,
            "conflicting_non_refund_ids": conflicting_non_refund_ids,
            "dup_refund_order_ids": dup_refund_ids,
            "exact_dup_refund_rows": exact_dup_refunds,
            "multi_row_order_id_status_patterns": {str(k): int(v) for k, v in list(dup_status_breakdown.items())[:20]},
        },
        "timestamps": {
            "patterns_by_source": ts_pattern_by_source,
            "has_z_count": int(has_z.sum()),
            "has_offset_count": int(has_offset.sum()),
            "naive_count": int((~has_z & ~has_offset).sum()),
            "invalid_z": invalid_z,
            "invalid_naive": invalid_naive,
            "z_min_ist": z_min_ist,
            "z_max_ist": z_max_ist,
            "naive_min": naive_min,
            "naive_max": naive_max,
            "z_utc_hours": {str(k): int(v) for k, v in z_utc_hours.items()},
            "z_ist_hours": {str(k): int(v) for k, v in z_ist_hours.items()},
            "naive_hours": {str(k): int(v) for k, v in naive_hours.items()},
            "source_system_counts": orders_raw_str["source_system"].value_counts(dropna=False).to_dict(),
        },
        "cities": city_counts,
        "city_consistency_preview": {
            "mismatch_with_store": city_mismatch_store,
            "mismatch_with_customer": city_mismatch_customer,
            "mismatch_with_rider": city_mismatch_rider,
        },
        "status_counts": {str(k): int(v) for k, v in status_counts.items()},
        "is_test_counts": {str(k): int(v) for k, v in is_test_counts.items()},
        "is_test_by_status": [{str(k): (int(v) if isinstance(v, (int,)) else str(v)) for k, v in r.items()} for r in is_test_by_status],
        "promo_counts": promo_counts,
        "experiment": {
            "group_counts": {str(k): int(v) for k, v in exp_group_counts.items()},
            "assigned_at_counts": {str(k): int(v) for k, v in exp_assigned_at_counts.items()},
        },
        "numeric_anomalies_by_status": neg_by_status,
        "refunds": {
            "total_refund_rows": int(len(refund_rows)),
            "unique_refund_order_ids": int(refund_rows["order_id"].nunique()),
            "refund_without_parent": refund_without_parent,
            "refund_parent_status": {str(k): int(v) for k, v in refund_parent_status.items()},
            "refund_is_test": {str(k): int(v) for k, v in refund_is_test.items()},
            "refund_source_system": {str(k): int(v) for k, v in refund_source_system.items()},
            "full_refund_count": full_refund_count,
            "partial_refund_count": partial_refund_count,
            "over_refund_count": over_refund_count,
            "gmv_ratio_summary": {
                "min": safe_float(ratio_non_null.min()) if len(ratio_non_null) else None,
                "median": safe_float(ratio_non_null.median()) if len(ratio_non_null) else None,
                "max": safe_float(ratio_non_null.max()) if len(ratio_non_null) else None,
            },
            "sample_rows": refund_sample,
        },
        "potential_test_signals": potential_test_signals,
        "stores_summary": {
            "total_stores": int(len(stores)),
            "night_enabled_by_city": {
                str(col): {str(k): int(v) for k, v in vals.items()}
                for col, vals in stores.groupby(["city", "night_enabled"]).size().unstack(fill_value=0).to_dict().items()
            },
        },
        "riders_summary": {
            "total_riders": int(len(riders)),
            "riders_by_city": riders["city"].value_counts().to_dict(),
        },
        "customers_summary": {
            "total_customers": int(len(customers)),
            "customers_by_city": customers["city"].value_counts().to_dict(),
            "signup_date_min": str(customers["signup_date"].min()),
            "signup_date_max": str(customers["signup_date"].max()),
        },
    }

    out_path = REPORTS_DIR / "raw_profile.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)

    print(f"Saved raw profile to {out_path}")
    print(f"orders rows={len(orders)}, exact_dups={exact_dup_orders}, dup_non_refund_ids={dup_non_refund_ids}, dup_refund_ids={dup_refund_ids}")
    print(f"has_Z={int(has_z.sum())}, has_offset={int(has_offset.sum())}, naive={int((~has_z & ~has_offset).sum())}")
    print(f"city_raw_unique={orders_raw_str['city'].nunique()}, city_values={sorted(orders_raw_str['city'].unique().tolist())}")
    print(f"status_counts={status_counts}")
    print(f"is_test_counts={is_test_counts}")


if __name__ == "__main__":
    main()
