from __future__ import annotations

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_DIR = ROOT / "data" / "processed"
OUT_PATH = OUT_DIR / "raw_profile_summary_duckdb.csv"
EXPECTED_START_TS = 1511539200
EXPECTED_END_TS = 1512316799


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    raw_path = str(RAW_PATH).replace("\\", "/")
    out_path = str(OUT_PATH).replace("\\", "/")

    con.execute(
        f"""
        CREATE OR REPLACE VIEW raw_user_behavior AS
        SELECT *
        FROM read_csv(
            '{raw_path}',
            header = false,
            columns = {{
                'user_id': 'BIGINT',
                'item_id': 'BIGINT',
                'category_id': 'BIGINT',
                'behavior_type': 'VARCHAR',
                'event_ts': 'BIGINT'
            }}
        );
        """
    )

    overview = con.execute(
        """
        SELECT
            COUNT(*) AS row_count,
            COUNT(DISTINCT user_id) AS user_count,
            COUNT(DISTINCT item_id) AS item_count,
            COUNT(DISTINCT category_id) AS category_count,
            MIN(event_ts) AS min_timestamp,
            MAX(event_ts) AS max_timestamp,
            MIN(to_timestamp(event_ts)) AS min_event_time_utc,
            MAX(to_timestamp(event_ts)) AS max_event_time_utc
        FROM raw_user_behavior
        WHERE event_ts BETWEEN 0 AND 4102444800
        """
    ).fetchdf()

    behavior = con.execute(
        """
        SELECT
            behavior_type,
            COUNT(*) AS event_count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS event_share_pct
        FROM raw_user_behavior
        GROUP BY behavior_type
        ORDER BY event_count DESC
        """
    ).fetchdf()

    first_rows = con.execute(
        """
        SELECT *
        FROM raw_user_behavior
        LIMIT 5
        """
    ).fetchdf()

    invalid_time = con.execute(
        """
        SELECT COUNT(*) AS invalid_timestamp_rows
        FROM raw_user_behavior
        WHERE event_ts < 0 OR event_ts > 4102444800
        """
    ).fetchdf()

    expected_window = con.execute(
        f"""
        SELECT
            COUNT(*) AS total_rows,
            SUM(CASE WHEN event_ts BETWEEN {EXPECTED_START_TS} AND {EXPECTED_END_TS} THEN 1 ELSE 0 END) AS expected_window_rows,
            SUM(CASE WHEN event_ts < {EXPECTED_START_TS} OR event_ts > {EXPECTED_END_TS} THEN 1 ELSE 0 END) AS outside_expected_window_rows,
            ROUND(
                SUM(CASE WHEN event_ts < {EXPECTED_START_TS} OR event_ts > {EXPECTED_END_TS} THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
                6
            ) AS outside_expected_window_pct
        FROM raw_user_behavior
        """
    ).fetchdf()

    expected_behavior = con.execute(
        f"""
        SELECT
            behavior_type,
            COUNT(*) AS event_count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS event_share_pct
        FROM raw_user_behavior
        WHERE event_ts BETWEEN {EXPECTED_START_TS} AND {EXPECTED_END_TS}
        GROUP BY behavior_type
        ORDER BY event_count DESC
        """
    ).fetchdf()

    con.execute(
        f"""
        COPY (
            SELECT 'row_count' AS metric, CAST(row_count AS VARCHAR) AS value FROM overview
            UNION ALL SELECT 'user_count', CAST(user_count AS VARCHAR) FROM overview
            UNION ALL SELECT 'item_count', CAST(item_count AS VARCHAR) FROM overview
            UNION ALL SELECT 'category_count', CAST(category_count AS VARCHAR) FROM overview
            UNION ALL SELECT 'min_event_time_utc', CAST(min_event_time_utc AS VARCHAR) FROM overview
            UNION ALL SELECT 'max_event_time_utc', CAST(max_event_time_utc AS VARCHAR) FROM overview
            UNION ALL SELECT 'invalid_timestamp_rows', CAST(invalid_timestamp_rows AS VARCHAR) FROM invalid_time
            UNION ALL SELECT 'expected_window_rows', CAST(expected_window_rows AS VARCHAR) FROM expected_window
            UNION ALL SELECT 'outside_expected_window_rows', CAST(outside_expected_window_rows AS VARCHAR) FROM expected_window
            UNION ALL SELECT 'outside_expected_window_pct', CAST(outside_expected_window_pct AS VARCHAR) FROM expected_window
        )
        TO '{out_path}'
        WITH (HEADER, DELIMITER ',');
        """
    )

    print("Profile complete")
    print(f"Output: {OUT_PATH}")
    print()
    print("Overview:")
    print(overview.to_string(index=False))
    print()
    print("Behavior distribution:")
    print(behavior.to_string(index=False))
    print()
    print("Invalid timestamp rows:")
    print(invalid_time.to_string(index=False))
    print()
    print("Expected business window check:")
    print(expected_window.to_string(index=False))
    print()
    print("Behavior distribution within expected business window:")
    print(expected_behavior.to_string(index=False))
    print()
    print("First 5 rows:")
    print(first_rows.to_string(index=False))


if __name__ == "__main__":
    main()
