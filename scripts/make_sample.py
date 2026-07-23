from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
SAMPLE_PATH = ROOT / "data" / "processed" / "user_behavior_sample_100k.csv"

HEADER = ["user_id", "item_id", "category_id", "behavior_type", "timestamp"]


def main(limit: int = 100_000) -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RAW_PATH.open("r", encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        with SAMPLE_PATH.open("w", encoding="utf-8", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(HEADER)
            for i, row in enumerate(reader):
                if i >= limit:
                    break
                writer.writerow(row)

    print(f"Sample created: {SAMPLE_PATH}")


if __name__ == "__main__":
    main()
