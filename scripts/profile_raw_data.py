from __future__ import annotations

import csv
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_PATH = ROOT / "data" / "processed" / "raw_profile_summary.csv"


def ts_to_utc(value: int) -> str:
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except (OSError, OverflowError, ValueError):
        return f"invalid_timestamp:{value}"


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    row_count = 0
    malformed_rows = 0
    invalid_timestamp_rows = 0
    behavior_counts: Counter[str] = Counter()
    min_ts: int | None = None
    max_ts: int | None = None
    min_valid_ts: int | None = None
    max_valid_ts: int | None = None
    first_rows: list[list[str]] = []

    with RAW_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            row_count += 1
            if row_count <= 5:
                first_rows.append(row)
            if len(row) != 5:
                malformed_rows += 1
                continue
            behavior_counts[row[3]] += 1
            try:
                event_ts = int(row[4])
            except ValueError:
                invalid_timestamp_rows += 1
                continue
            min_ts = event_ts if min_ts is None else min(min_ts, event_ts)
            max_ts = event_ts if max_ts is None else max(max_ts, event_ts)
            converted_ts = ts_to_utc(event_ts)
            if not converted_ts.startswith("invalid_timestamp"):
                min_valid_ts = event_ts if min_valid_ts is None else min(min_valid_ts, event_ts)
                max_valid_ts = event_ts if max_valid_ts is None else max(max_valid_ts, event_ts)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerow(["raw_file", str(RAW_PATH)])
        writer.writerow(["file_size_gb", round(RAW_PATH.stat().st_size / 1024**3, 3)])
        writer.writerow(["row_count", row_count])
        writer.writerow(["malformed_rows", malformed_rows])
        writer.writerow(["invalid_timestamp_rows", invalid_timestamp_rows])
        if min_ts is not None and max_ts is not None:
            writer.writerow(["min_timestamp", min_ts])
            writer.writerow(["max_timestamp", max_ts])
            writer.writerow(["min_event_time_utc", ts_to_utc(min_ts)])
            writer.writerow(["max_event_time_utc", ts_to_utc(max_ts)])
        if min_valid_ts is not None and max_valid_ts is not None:
            writer.writerow(["min_valid_timestamp", min_valid_ts])
            writer.writerow(["max_valid_timestamp", max_valid_ts])
            writer.writerow(["min_valid_event_time_utc", ts_to_utc(min_valid_ts)])
            writer.writerow(["max_valid_event_time_utc", ts_to_utc(max_valid_ts)])
        for behavior, count in sorted(behavior_counts.items()):
            writer.writerow([f"behavior_{behavior}", count])

    print(f"Profile complete: {OUT_PATH}")
    print(f"Rows: {row_count:,}")
    print(f"Malformed rows: {malformed_rows:,}")
    print(f"Invalid timestamp rows: {invalid_timestamp_rows:,}")
    print(f"Behavior counts: {dict(sorted(behavior_counts.items()))}")
    if min_ts is not None and max_ts is not None:
        print(f"Raw timestamp range UTC: {ts_to_utc(min_ts)} to {ts_to_utc(max_ts)}")
    if min_valid_ts is not None and max_valid_ts is not None:
        print(f"Valid time range UTC: {ts_to_utc(min_valid_ts)} to {ts_to_utc(max_valid_ts)}")
    print("First rows:")
    for row in first_rows:
        print(row)


if __name__ == "__main__":
    main()
