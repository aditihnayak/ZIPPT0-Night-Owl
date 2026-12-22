"""SHA-256 verification helper for raw dataset integrity."""

from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_checksums(checksum_file: Path) -> tuple[bool, list[str]]:
    """Verify every file listed in a `shasum -a 256` manifest.

    Returns (all_ok, messages).
    """
    messages: list[str] = []
    all_ok = True
    if not checksum_file.exists():
        return False, [f"Checksum file missing: {checksum_file}"]

    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected_hash, filepath_str = line.split(maxsplit=1)
        filepath = Path(filepath_str.strip())
        if not filepath.exists():
            all_ok = False
            messages.append(f"MISSING: {filepath}")
            continue
        actual_hash = sha256_file(filepath)
        if actual_hash != expected_hash:
            all_ok = False
            messages.append(f"MISMATCH: {filepath} (expected {expected_hash}, got {actual_hash})")
        else:
            messages.append(f"OK: {filepath.name}")
    return all_ok, messages
