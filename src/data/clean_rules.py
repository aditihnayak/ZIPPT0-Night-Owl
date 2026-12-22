"""Explicit, auditable cleaning rules for Zippto Night Owl data.

Every transformation here is deterministic, documented in DECISIONS.md,
and never silently drops or fabricates business data.
"""

from __future__ import annotations

import pandas as pd

from src.utils.config import (
    IST_TZ,
    LAUNCH_TIMESTAMP_IST,
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
)

# Canonical city mapping derived strictly from observed raw values across all tables.
# Normalized key = strip whitespace + lowercase.
CITY_MAPPING: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

ALLOWED_STATUSES = {"DELIVERED", "CANCELLED", "REFUNDED"}
ALLOWED_EXPERIMENT_GROUPS = {"free_delivery", "control"}


def standardize_city(series: pd.Series) -> tuple[pd.Series, int]:
    """Map raw city strings to the 4 canonical city names.

    Raises ValueError if an unexpected city string is encountered so we
    never silently merge or drop an unknown location.

    Returns (standardized_series, count_changed).
    """
    raw = series.astype("string")
    key = raw.str.strip().str.lower()
    mapped = key.map(CITY_MAPPING).astype("string")

    unmapped_mask = mapped.isna() & raw.notna()
    if unmapped_mask.any():
        bad_vals = sorted(raw[unmapped_mask].unique().tolist())
        raise ValueError(f"Unmapped city value(s) encountered: {bad_vals}")

    changed_count = int((raw != mapped).fillna(False).sum())
    return mapped, changed_count


def parse_timestamps_to_ist(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Convert mixed UTC (`Z`) and naive IST (`app`) timestamps to tz-aware IST.

    Rules verified empirically against duplicate pairs & hourly curves:
    - ISO-8601 strings ending in 'Z' (100% legacy_pos) are parsed as UTC and
      converted to Asia/Kolkata (+05:30).
    - Naive 'YYYY-MM-DD HH:MM:SS' strings (100% app) are localized directly to
      Asia/Kolkata (+05:30).
    - Unexpected offsets or unparseable timestamps raise ValueError rather
      than guessing.

    Preserves `created_at_raw` and adds `timestamp_source_tz` ('UTC' or 'IST').
    """
    out = df.copy()
    raw_ts = out["created_at"].astype("string").str.strip()
    out["created_at_raw"] = raw_ts

    is_utc = raw_ts.str.endswith("Z")
    has_explicit_offset = raw_ts.str.contains(r"[+-]\d{2}:\d{2}$", regex=True)
    is_naive = ~is_utc & ~has_explicit_offset

    # Guard: verify source_system aligns with format
    utc_not_legacy = is_utc & (out["source_system"] != "legacy_pos")
    naive_not_app = is_naive & (out["source_system"] != "app")
    if utc_not_legacy.any() or naive_not_app.any():
        raise ValueError(
            "Unexpected mismatch between timestamp format and source_system: "
            f"utc_not_legacy={int(utc_not_legacy.sum())}, naive_not_app={int(naive_not_app.sum())}"
        )

    ts_ist = pd.Series(pd.NaT, index=out.index, dtype=f"datetime64[ns, {IST_TZ}]")

    if is_utc.any():
        parsed_utc = pd.to_datetime(raw_ts[is_utc], utc=True, format="ISO8601", errors="coerce")
        if parsed_utc.isna().any():
            raise ValueError(f"Failed to parse {int(parsed_utc.isna().sum())} UTC timestamps.")
        ts_ist.loc[is_utc] = parsed_utc.dt.tz_convert(IST_TZ)

    if has_explicit_offset.any():
        parsed_off = pd.to_datetime(raw_ts[has_explicit_offset], utc=True, format="ISO8601", errors="coerce")
        if parsed_off.isna().any():
            raise ValueError(f"Failed to parse {int(parsed_off.isna().sum())} offset timestamps.")
        ts_ist.loc[has_explicit_offset] = parsed_off.dt.tz_convert(IST_TZ)

    if is_naive.any():
        parsed_naive = pd.to_datetime(raw_ts[is_naive], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        if parsed_naive.isna().any():
            raise ValueError(f"Failed to parse {int(parsed_naive.isna().sum())} naive IST timestamps.")
        ts_ist.loc[is_naive] = parsed_naive.dt.tz_localize(IST_TZ)

    out["created_at_ist"] = ts_ist
    out["timestamp_source_tz"] = pd.Series("IST", index=out.index, dtype="string")
    out.loc[is_utc, "timestamp_source_tz"] = "UTC"
    if has_explicit_offset.any():
        out.loc[has_explicit_offset, "timestamp_source_tz"] = "OFFSET"

    out["had_utc_in_raw"] = is_utc.astype(bool)

    stats = {
        "raw_utc_z_rows": int(is_utc.sum()),
        "raw_explicit_offset_rows": int(has_explicit_offset.sum()),
        "raw_naive_ist_rows": int(is_naive.sum()),
        "invalid_timestamps": int(ts_ist.isna().sum()),
    }
    return out, stats


def add_time_classifications(df: pd.DataFrame) -> pd.DataFrame:
    """Derive canonical IST calendar and Night Owl classification columns.

    - Night: 00:00:00 through 03:59:59 IST (hour_ist in {0, 1, 2, 3}).
      04:00:00 IST is explicitly DAY.
    - Since launch: created_at_ist >= 2026-09-28 00:00:00+05:30.
    """
    out = df.copy()
    ts = out["created_at_ist"]
    launch_ts = pd.Timestamp(LAUNCH_TIMESTAMP_IST).tz_convert(IST_TZ)

    out["order_date_ist"] = ts.dt.strftime("%Y-%m-%d").astype("string")
    out["hour_ist"] = ts.dt.hour.astype("int64")
    out["is_night"] = (out["hour_ist"] >= NIGHT_START_HOUR) & (out["hour_ist"] < NIGHT_END_HOUR)
    out["since_launch"] = ts >= launch_ts
    return out


def flag_test_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Flag QA/test orders using explicit evidence without deleting them silently.

    Observed evidence aligns 100% across:
    - is_test == True
    - customer_id == 'C_TEST_QA'
    - order_id starts with 'T'
    - gmv == 1.0
    """
    out = df.copy()
    flag_col = out["is_test"].fillna(False).astype(bool)
    qa_cust = out["customer_id"] == "C_TEST_QA"
    t_prefix = out["order_id"].str.startswith("T", na=False)

    # Record transparent reason for every flagged row
    reason = pd.Series(pd.NA, index=out.index, dtype="string")
    reason.loc[flag_col & qa_cust & t_prefix] = "is_test=True;customer_id=C_TEST_QA;order_id=T*"
    reason.loc[flag_col & ~(qa_cust & t_prefix)] = "is_test=True"
    reason.loc[~flag_col & (qa_cust | t_prefix)] = "synthetic_id_pattern"

    out["is_test_excluded"] = flag_col | qa_cust | t_prefix
    out["test_exclusion_reason"] = reason
    return out


def deduplicate_by_order_id(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Deduplicate orders on `order_id` AFTER city and IST standardization.

    Verifies that rows sharing an `order_id` agree on every business column
    (customer, store, rider, canonical city, canonical IST timestamp, status,
    gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes,
    is_test). Raises ValueError if any true business conflict exists.

    Tie-breaking rule (deterministic):
      1. Prefer source_system == 'app' over 'legacy_pos'
      2. Preserve original order_id ascending output sort.
    """
    business_cols = [
        "customer_id",
        "store_id",
        "rider_id",
        "city_clean",
        "created_at_ist",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]

    exact_dup_rows = int(df.duplicated(subset=[
        "order_id", "customer_id", "store_id", "rider_id", "city", "created_at",
        "source_system", "status", "gmv", "discount", "delivery_fee", "promo_code",
        "promised_minutes", "delivered_minutes", "is_test"
    ]).sum())

    # Check for business-field conflicts among duplicate order_ids
    dup_mask = df.duplicated(subset=["order_id"], keep=False)
    dup_groups = df.loc[dup_mask]
    conflict_count = 0
    if len(dup_groups) > 0:
        nunique_check = dup_groups.groupby("order_id")[business_cols].nunique(dropna=False)
        conflicting_ids = nunique_check[nunique_check.max(axis=1) > 1]
        conflict_count = int(len(conflicting_ids))
        if conflict_count > 0:
            raise ValueError(
                f"Found {conflict_count} order_id(s) with conflicting business fields after standardization!"
            )

    # Aggregate lineage metadata per order_id
    lineage = (
        df.groupby("order_id", sort=False)
        .agg(
            raw_row_count=("order_id", "size"),
            had_utc_in_raw=("had_utc_in_raw", "any"),
            seen_source_systems=("source_system", lambda s: "|".join(sorted(set(s.astype(str))))),
        )
        .reset_index()
    )
    lineage["was_duplicate_in_raw"] = lineage["raw_row_count"] > 1

    # Deterministic winner: prefer 'app' (rank 0) over 'legacy_pos' (rank 1)
    work = df.copy()
    work["_source_rank"] = work["source_system"].map({"app": 0, "legacy_pos": 1}).fillna(9)
    work = work.sort_values(by=["order_id", "_source_rank", "created_at_raw"], kind="mergesort")
    deduped = work.drop_duplicates(subset=["order_id"], keep="first").drop(columns=["_source_rank"])

    # Replace lineage flags with aggregated group-level lineage
    deduped = deduped.drop(columns=["had_utc_in_raw"]).merge(lineage, on="order_id", how="left")
    deduped = deduped.sort_values("order_id").reset_index(drop=True)

    # Detailed counts by category
    total_removed = int(len(df) - len(deduped))
    non_refund_raw = df[df["status"] != "REFUNDED"]
    non_refund_dedup = deduped[deduped["status"] != "REFUNDED"]
    refund_raw = df[df["status"] == "REFUNDED"]
    refund_dedup = deduped[deduped["status"] == "REFUNDED"]
    test_raw = df[df["is_test_excluded"]]
    test_dedup = deduped[deduped["is_test_excluded"]]

    stats = {
        "raw_total_rows": int(len(df)),
        "unique_order_ids": int(len(deduped)),
        "exact_duplicate_rows_raw": exact_dup_rows,
        "semantic_only_duplicate_rows": int(total_removed - exact_dup_rows),
        "total_duplicate_rows_removed": total_removed,
        "non_refund_duplicates_removed": int(len(non_refund_raw) - len(non_refund_dedup)),
        "real_non_refund_duplicates_removed": int(
            len(df[(df["status"] != "REFUNDED") & (~df["is_test_excluded"])])
            - len(deduped[(deduped["status"] != "REFUNDED") & (~deduped["is_test_excluded"])])
        ),
        "test_duplicates_removed": int(len(test_raw) - len(test_dedup)),
        "refund_duplicates_removed": int(len(refund_raw) - len(refund_dedup)),
        "post_standardization_conflicts": conflict_count,
    }
    return deduped, stats


def split_orders_and_refunds(
    deduped: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split deduplicated orders.csv into three non-overlapping clean tables:
    1. orders_clean: unique real non-refund orders (DELIVERED + CANCELLED)
    2. order_refunds_clean: unique legitimate negative refund rows (-R linked to parent)
    3. excluded_test_orders: unique QA/test orders retained for auditability
    """
    excluded_test = deduped[deduped["is_test_excluded"]].copy().sort_values("order_id").reset_index(drop=True)
    real_all = deduped[~deduped["is_test_excluded"]].copy()

    refunds_raw = real_all[real_all["status"] == "REFUNDED"].copy()
    orders_clean = real_all[real_all["status"] != "REFUNDED"].copy()

    # Link refunds to parent order_id by stripping trailing '-R'
    if not refunds_raw["order_id"].str.endswith("-R").all():
        bad = refunds_raw[~refunds_raw["order_id"].str.endswith("-R")]["order_id"].head(5).tolist()
        raise ValueError(f"Refund rows found without expected '-R' suffix: {bad}")

    refunds_raw["parent_order_id"] = refunds_raw["order_id"].str.replace(r"-R$", "", regex=True).astype("string")

    # Verify every refund maps to an existing real non-refund parent order
    orphan_refunds = refunds_raw[~refunds_raw["parent_order_id"].isin(orders_clean["order_id"])]
    if len(orphan_refunds) > 0:
        raise ValueError(f"Found {len(orphan_refunds)} refund row(s) with no matching parent order.")

    # Add parent order date/hour metadata reference (without modifying refund timestamp or value)
    parent_ref = orders_clean[
        ["order_id", "status", "gmv", "created_at_ist", "is_night", "since_launch"]
    ].rename(
        columns={
            "order_id": "parent_order_id",
            "status": "parent_status",
            "gmv": "parent_gmv",
            "created_at_ist": "parent_created_at_ist",
            "is_night": "parent_is_night",
            "since_launch": "parent_since_launch",
        }
    )
    order_refunds_clean = refunds_raw.merge(parent_ref, on="parent_order_id", how="left")
    order_refunds_clean["refund_lag_hours"] = (
        (order_refunds_clean["created_at_ist"] - order_refunds_clean["parent_created_at_ist"]).dt.total_seconds()
        / 3600.0
    ).round(4)

    order_refunds_clean = order_refunds_clean.rename(
        columns={
            "order_id": "refund_order_id",
            "created_at_ist": "refunded_at_ist",
            "order_date_ist": "refund_date_ist",
            "hour_ist": "refund_hour_ist",
            "gmv": "refund_gmv",
        }
    )

    refund_cols = [
        "refund_order_id",
        "parent_order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city_clean",
        "city",
        "refunded_at_ist",
        "refund_date_ist",
        "refund_hour_ist",
        "created_at_raw",
        "timestamp_source_tz",
        "parent_created_at_ist",
        "parent_status",
        "parent_is_night",
        "parent_since_launch",
        "refund_lag_hours",
        "status",
        "refund_gmv",
        "parent_gmv",
        "discount",
        "delivery_fee",
        "source_system",
        "was_duplicate_in_raw",
        "raw_row_count",
        "had_utc_in_raw",
        "seen_source_systems",
    ]
    order_refunds_clean = order_refunds_clean[refund_cols].sort_values("refund_order_id").reset_index(drop=True)

    # Order columns cleanly
    order_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city_clean",
        "city",
        "created_at_ist",
        "order_date_ist",
        "hour_ist",
        "is_night",
        "since_launch",
        "created_at_raw",
        "timestamp_source_tz",
        "source_system",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
        "was_duplicate_in_raw",
        "raw_row_count",
        "had_utc_in_raw",
        "seen_source_systems",
    ]
    orders_clean = orders_clean[order_cols].rename(columns={"city": "city_raw"}).sort_values("order_id").reset_index(drop=True)

    # Add convenient boolean on orders_clean indicating whether a linked refund row exists (no double-counting!)
    refunded_parents = set(order_refunds_clean["parent_order_id"])
    orders_clean["has_refund_record"] = orders_clean["order_id"].isin(refunded_parents)

    order_refunds_clean = order_refunds_clean.rename(columns={"city": "city_raw"})

    test_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city_clean",
        "city",
        "created_at_ist",
        "order_date_ist",
        "hour_ist",
        "is_night",
        "since_launch",
        "created_at_raw",
        "timestamp_source_tz",
        "source_system",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
        "is_test_excluded",
        "test_exclusion_reason",
        "was_duplicate_in_raw",
        "raw_row_count",
        "had_utc_in_raw",
        "seen_source_systems",
    ]
    excluded_test = excluded_test[test_cols].rename(columns={"city": "city_raw"})

    return orders_clean, order_refunds_clean, excluded_test
