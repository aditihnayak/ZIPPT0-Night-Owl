"""Automated validation tests for Day 2 cleaning pipeline.

Covers:
1. Primary key uniqueness across all cleaned tables
2. City standardization and cross-table consistency
3. Timestamp validity and timezone awareness (Parquet + CSV)
4. Canonical IST timezone (Asia/Kolkata / +05:30)
5. Night classification boundary rule (00:00:00 - 03:59:59 IST; 04:00:00 IST is DAY)
6. Raw file immutability (SHA-256 verification)
7. Refund preservation and parent-order linkage (no accidental deletion or double-counting)
8. Test-order exclusion rules and zero leakage into orders_clean
9. Foreign-key integrity across all tables
10. Reproducibility and row-count reconciliation + unit tests for edge cases
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.data.clean_rules import (
    ALLOWED_EXPERIMENT_GROUPS,
    ALLOWED_STATUSES,
    add_time_classifications,
    deduplicate_by_order_id,
    parse_timestamps_to_ist,
    standardize_city,
)
from src.utils.checksums import verify_checksums
from src.utils.config import (
    IST_TZ,
    LAUNCH_TIMESTAMP_IST,
    PROCESSED_DIR,
    RAW_CHECKSUMS_FILE,
    REPORTS_DIR,
)

EXPECTED_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


@pytest.fixture(scope="module")
def orders_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "orders_clean.parquet")


@pytest.fixture(scope="module")
def refunds_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "order_refunds_clean.parquet")


@pytest.fixture(scope="module")
def test_orders() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "excluded_test_orders.parquet")


@pytest.fixture(scope="module")
def customers_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "customers_clean.parquet")


@pytest.fixture(scope="module")
def stores_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "stores_clean.parquet")


@pytest.fixture(scope="module")
def riders_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "riders_clean.parquet")


@pytest.fixture(scope="module")
def exp_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "experiment_assignment_clean.parquet")


@pytest.fixture(scope="module")
def rider_cost_clean() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED_DIR / "cost_rider_by_hour_clean.parquet")


@pytest.fixture(scope="module")
def audit() -> dict:
    with open(REPORTS_DIR / "data_quality_audit.json", "r", encoding="utf-8") as f:
        return json.load(f)


# 1. Primary key uniqueness
def test_no_duplicate_primary_keys(
    orders_clean: pd.DataFrame,
    refunds_clean: pd.DataFrame,
    test_orders: pd.DataFrame,
    customers_clean: pd.DataFrame,
    stores_clean: pd.DataFrame,
    riders_clean: pd.DataFrame,
    exp_clean: pd.DataFrame,
    rider_cost_clean: pd.DataFrame,
) -> None:
    assert orders_clean["order_id"].is_unique
    assert refunds_clean["refund_order_id"].is_unique
    assert refunds_clean["parent_order_id"].is_unique
    assert test_orders["order_id"].is_unique
    assert customers_clean["customer_id"].is_unique
    assert stores_clean["store_id"].is_unique
    assert riders_clean["rider_id"].is_unique
    assert exp_clean["customer_id"].is_unique
    assert rider_cost_clean["hour"].is_unique


# 2. City standardization
def test_city_names_standardized_and_consistent(
    orders_clean: pd.DataFrame,
    refunds_clean: pd.DataFrame,
    customers_clean: pd.DataFrame,
    stores_clean: pd.DataFrame,
    riders_clean: pd.DataFrame,
) -> None:
    for df in [orders_clean, refunds_clean, customers_clean, stores_clean, riders_clean]:
        assert set(df["city_clean"].unique()) == EXPECTED_CITIES
        assert df["city_clean"].isna().sum() == 0

    merged = (
        orders_clean[["order_id", "customer_id", "store_id", "rider_id", "city_clean"]]
        .merge(customers_clean[["customer_id", "city_clean"]].rename(columns={"city_clean": "cust_city"}), on="customer_id")
        .merge(stores_clean[["store_id", "city_clean"]].rename(columns={"city_clean": "store_city"}), on="store_id")
        .merge(riders_clean[["rider_id", "city_clean"]].rename(columns={"city_clean": "rider_city"}), on="rider_id")
    )
    assert (merged["city_clean"] == merged["cust_city"]).all()
    assert (merged["city_clean"] == merged["store_city"]).all()
    assert (merged["city_clean"] == merged["rider_city"]).all()


def test_standardize_city_rejects_unknown_value() -> None:
    with pytest.raises(ValueError, match="Unmapped city"):
        standardize_city(pd.Series(["Bengaluru", "Delhi"]))


# 3 & 4. Timestamp validity, timezone-awareness, and canonical IST
def test_timestamps_valid_and_ist(orders_clean: pd.DataFrame, refunds_clean: pd.DataFrame) -> None:
    assert orders_clean["created_at_ist"].isna().sum() == 0
    assert refunds_clean["refunded_at_ist"].isna().sum() == 0

    assert str(orders_clean["created_at_ist"].dt.tz) == IST_TZ
    assert str(refunds_clean["refunded_at_ist"].dt.tz) == IST_TZ

    # Confirm CSV export also preserves explicit +05:30 offset
    csv_sample = pd.read_csv(PROCESSED_DIR / "orders_clean.csv", usecols=["created_at_ist"], nrows=100)
    assert csv_sample["created_at_ist"].str.endswith("+05:30").all()


def test_parse_timestamps_converts_utc_to_ist_correctly() -> None:
    sample = pd.DataFrame(
        {
            "created_at": ["2026-08-03T01:39:24Z", "2026-08-03 07:09:24"],
            "source_system": ["legacy_pos", "app"],
        }
    )
    parsed, stats = parse_timestamps_to_ist(sample)
    assert stats["raw_utc_z_rows"] == 1
    assert stats["raw_naive_ist_rows"] == 1
    assert stats["invalid_timestamps"] == 0
    assert parsed.loc[0, "created_at_ist"] == parsed.loc[1, "created_at_ist"]
    assert parsed.loc[0, "created_at_ist"].hour == 7
    assert parsed.loc[0, "created_at_ist"].minute == 9


# 5. Night classification boundary rule (00:00:00 - 03:59:59 IST)
def test_night_boundary_rule_exact() -> None:
    ts = pd.to_datetime(
        [
            "2026-09-27 23:59:59",
            "2026-09-28 00:00:00",
            "2026-09-28 03:59:59",
            "2026-09-28 04:00:00",
            "2026-09-28 04:00:01",
        ]
    ).tz_localize(IST_TZ)
    res = add_time_classifications(pd.DataFrame({"created_at_ist": ts}))
    assert res["is_night"].tolist() == [False, True, True, False, False]
    assert res["since_launch"].tolist() == [False, True, True, True, True]


def test_night_classification_in_processed_orders(orders_clean: pd.DataFrame) -> None:
    expected_night = orders_clean["created_at_ist"].dt.hour < 4
    assert (orders_clean["is_night"] == expected_night).all()
    launch_ts = pd.Timestamp(LAUNCH_TIMESTAMP_IST).tz_convert(IST_TZ)
    assert (orders_clean["since_launch"] == (orders_clean["created_at_ist"] >= launch_ts)).all()
    # Confirm no night orders exist before launch
    assert int((orders_clean["is_night"] & ~orders_clean["since_launch"]).sum()) == 0
    # Confirm 04:00 IST is never classified as night
    assert (orders_clean.loc[orders_clean["hour_ist"] == 4, "is_night"] == False).all()  # noqa: E712


# 6. Raw file integrity
def test_raw_files_unchanged() -> None:
    ok, messages = verify_checksums(RAW_CHECKSUMS_FILE)
    assert ok, "\n".join(m for m in messages if not m.startswith("OK:"))


# 7. Refund preservation and linkage
def test_refunds_preserved_and_linked(orders_clean: pd.DataFrame, refunds_clean: pd.DataFrame, audit: dict) -> None:
    assert len(refunds_clean) == audit["refunds"]["unique_refund_rows"]
    assert len(refunds_clean) > 0
    assert (refunds_clean["refund_gmv"] < 0).all()
    assert (refunds_clean["status"] == "REFUNDED").all()
    assert refunds_clean["refund_order_id"].str.endswith("-R").all()

    # No refund rows leaked into orders_clean
    assert (orders_clean["status"] != "REFUNDED").all()
    assert (orders_clean["gmv"] > 0).all()

    # Every refund maps to a DELIVERED real order
    assert refunds_clean["parent_order_id"].isin(orders_clean["order_id"]).all()
    assert (refunds_clean["parent_status"] == "DELIVERED").all()
    assert (refunds_clean["refunded_at_ist"] >= refunds_clean["parent_created_at_ist"]).all()

    # has_refund_record flag matches order_refunds_clean exactly
    assert int(orders_clean["has_refund_record"].sum()) == len(refunds_clean)


# 8. Test-order exclusions
def test_test_order_exclusions(orders_clean: pd.DataFrame, test_orders: pd.DataFrame) -> None:
    assert (orders_clean["is_test"] == False).all()  # noqa: E712
    assert (orders_clean["customer_id"] != "C_TEST_QA").all()
    assert (~orders_clean["order_id"].str.startswith("T")).all()

    assert len(test_orders) > 0
    assert (test_orders["is_test_excluded"] == True).all()  # noqa: E712
    assert (test_orders["customer_id"] == "C_TEST_QA").all()
    assert test_orders["test_exclusion_reason"].notna().all()


# 9. Foreign-key and domain integrity
def test_foreign_keys_and_domains(
    orders_clean: pd.DataFrame,
    customers_clean: pd.DataFrame,
    stores_clean: pd.DataFrame,
    riders_clean: pd.DataFrame,
    exp_clean: pd.DataFrame,
    rider_cost_clean: pd.DataFrame,
) -> None:
    assert orders_clean["customer_id"].isin(customers_clean["customer_id"]).all()
    assert orders_clean["store_id"].isin(stores_clean["store_id"]).all()
    assert orders_clean["rider_id"].isin(riders_clean["rider_id"]).all()

    assert set(customers_clean["customer_id"]) == set(exp_clean["customer_id"])
    assert set(exp_clean["experiment_group"].unique()) == ALLOWED_EXPERIMENT_GROUPS
    assert set(orders_clean["status"].unique()).issubset(ALLOWED_STATUSES - {"REFUNDED"})
    assert sorted(rider_cost_clean["hour"].tolist()) == list(range(24))

    # Delivered orders must have valid positive delivered_minutes; cancelled must be null
    delivered = orders_clean[orders_clean["status"] == "DELIVERED"]
    cancelled = orders_clean[orders_clean["status"] == "CANCELLED"]
    assert delivered["delivered_minutes"].isna().sum() == 0
    assert (delivered["delivered_minutes"] > 0).all()
    assert cancelled["delivered_minutes"].notna().sum() == 0
    assert (orders_clean["discount"] <= orders_clean["gmv"]).all()


# 10. Reconciliation & deduplication determinism
def test_row_count_reconciliation(
    orders_clean: pd.DataFrame,
    refunds_clean: pd.DataFrame,
    test_orders: pd.DataFrame,
    audit: dict,
) -> None:
    o = audit["orders_reconciliation"]
    d = audit["duplicates"]
    reconstructed = len(orders_clean) + len(refunds_clean) + len(test_orders) + d["total_duplicate_rows_removed"]
    assert reconstructed == o["raw_orders_rows"]
    assert o["reconciled"] is True
    assert d["post_standardization_conflicts"] == 0


def test_dedup_resolves_semantic_duplicates_deterministically() -> None:
    sample = pd.DataFrame(
        {
            "order_id": ["O1", "O1"],
            "customer_id": ["C1", "C1"],
            "store_id": ["S1", "S1"],
            "rider_id": ["R1", "R1"],
            "city": ["Bombay", "mumbai"],
            "city_clean": ["Mumbai", "Mumbai"],
            "created_at": ["2026-08-03T01:39:24Z", "2026-08-03 07:09:24"],
            "created_at_raw": ["2026-08-03T01:39:24Z", "2026-08-03 07:09:24"],
            "created_at_ist": pd.to_datetime(["2026-08-03 07:09:24", "2026-08-03 07:09:24"]).tz_localize(IST_TZ),
            "source_system": ["legacy_pos", "app"],
            "status": ["DELIVERED", "DELIVERED"],
            "gmv": [500.0, 500.0],
            "discount": [0.0, 0.0],
            "delivery_fee": [15.0, 15.0],
            "promo_code": pd.Series([pd.NA, pd.NA], dtype="string"),
            "promised_minutes": [10, 10],
            "delivered_minutes": [9.0, 9.0],
            "is_test": [False, False],
            "is_test_excluded": [False, False],
            "had_utc_in_raw": [True, False],
        }
    )
    deduped, stats = deduplicate_by_order_id(sample)
    assert len(deduped) == 1
    assert stats["total_duplicate_rows_removed"] == 1
    assert stats["semantic_only_duplicate_rows"] == 1
    assert deduped.loc[0, "source_system"] == "app"
    assert bool(deduped.loc[0, "had_utc_in_raw"]) is True
    assert bool(deduped.loc[0, "was_duplicate_in_raw"]) is True
    assert deduped.loc[0, "seen_source_systems"] == "app|legacy_pos"
