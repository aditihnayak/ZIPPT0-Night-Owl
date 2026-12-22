"""Utilities for Zippto Night Owl Intelligence."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
DOCS_DIR = PROJECT_ROOT / "docs"
RAW_CHECKSUMS_FILE = DATA_DIR / "raw_checksums.sha256"

IST_TZ = "Asia/Kolkata"
LAUNCH_TIMESTAMP_IST = "2026-09-28 00:00:00+05:30"
NIGHT_START_HOUR = 0  # inclusive (00:00:00 IST)
NIGHT_END_HOUR = 4    # exclusive (through 03:59:59 IST)
