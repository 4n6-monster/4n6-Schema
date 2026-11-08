#!/usr/bin/env python3
"""Lossless field-value CSV staging export from a 4n6Schema JSON bundle.

Each record type gets a separate CSV. Structured values become compact JSON
strings. This is not a normalized relational database or safe spreadsheet view.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path


def export(bundle_path: Path, destination: Path) -> dict[str, int]:
    data = json.loads(bundle_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("Expected a 4n6Schema exchange bundle with records")
    destination.mkdir(parents=True, exist_ok=True)
    by_type: dict[str, list[dict]] = defaultdict(list)
    for record in data["records"]:
        record_type = record["recordType"]
        if not isinstance(record_type, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", record_type):
            raise ValueError(f"Unsafe or malformed recordType: {record_type!r}")
        by_type[record_type].append(record)
    stats = {}
    for record_type, records in sorted(by_type.items()):
        headers = sorted({key for record in records for key in record})
        output = destination / f"{record_type}.csv"
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=headers)
            writer.writeheader()
            for record in records:
                writer.writerow({key: json.dumps(v, ensure_ascii=False, separators=(",", ":")) if isinstance(v, (dict, list)) else v for key, v in record.items()})
        stats[record_type] = len(records)
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Export a 4n6Schema JSON bundle to per-type CSV files")
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        stats = export(args.bundle, args.out)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(f"Wrote {len(stats)} CSVs with {sum(stats.values())} record(s) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
