"""Read-only raw data ingestion module.

All functions load original files from data/raw/ without modifying them.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.utils.checksums import verify_checksums
from src.utils.config import RAW_CHECKSUMS_FILE, RAW_DIR


def assert_raw_integrity(checksum_file: Path = RAW_CHECKSUMS_FILE) -> None:
    """Abort if any raw file is missing or its SHA-256 checksum changed."""
    ok, messages = verify_checksums(checksum_file)
    if not ok:
        details = "\n".join(m for m in messages if not m.startswith("OK:"))
        raise RuntimeError(f"Raw data integrity check failed:\n{details}")


def load_raw_tables(raw_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame | dict]:
    """Load every raw dataset table preserving exact string formats where needed."""
    orders = pd.read_csv(
        raw_dir / "orders.csv",
        dtype={
            "order_id": "string",
            "customer_id": "string",
            "store_id": "string",
            "rider_id": "string",
            "city": "string",
            "created_at": "string",
            "source_system": "string",
            "status": "string",
            "promo_code": "string",
            "is_test": "boolean",
        },
        keep_default_na=True,
    )
    customers = pd.read_csv(
        raw_dir / "customers.csv",
        dtype={"customer_id": "string", "city": "string", "signup_date": "string"},
    )
    stores = pd.read_csv(
        raw_dir / "stores.csv",
        dtype={"store_id": "string", "city": "string", "night_enabled": "boolean"},
    )
    riders = pd.read_csv(
        raw_dir / "riders.csv",
        dtype={"rider_id": "string", "city": "string"},
    )
    experiment_assignment = pd.read_csv(
        raw_dir / "experiment_assignment.csv",
        dtype={"customer_id": "string", "experiment_group": "string", "assigned_at": "string"},
    )
    cost_rider_by_hour = pd.read_csv(
        raw_dir / "cost_rider_by_hour.csv",
        dtype={"hour": "int64", "rider_cost_per_order": "float64"},
    )
    with open(raw_dir / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    return {
        "orders": orders,
        "customers": customers,
        "stores": stores,
        "riders": riders,
        "experiment_assignment": experiment_assignment,
        "cost_rider_by_hour": cost_rider_by_hour,
        "cost_sheet": cost_sheet,
    }
