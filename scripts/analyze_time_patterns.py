"""Summarize daily and hourly behavior patterns in the Taobao event data."""

from __future__ import annotations

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_DIR = ROOT / "data" / "processed"
EXPECTED_START_TS = 1511539200
EXPECTED_END_TS = 1512316799


def copy_query(con: duckdb.DuckDBPyConnection, query: str, filename: str) -> None:
    path = (OUT_DIR / filename).as_posix()
    con.execute(f"COPY ({query}) TO '{path}' WITH (HEADER, DELIMITER ',')")


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    raw_path = RAW_PATH.as_posix()

    con.execute(
        f"""
        CREATE OR REPLACE VIEW clean_events AS
        SELECT
            user_id,
            behavior_type,
            CAST(to_timestamp(event_ts) AS DATE) AS event_date,
            EXTRACT(hour FROM to_timestamp(event_ts)) AS event_hour
        FROM read_csv(
            '{raw_path}',
            header = false,
            columns = {{
                'user_id': 'BIGINT', 'item_id': 'BIGINT', 'category_id': 'BIGINT',
                'behavior_type': 'VARCHAR', 'event_ts': 'BIGINT'
            }}
        )
        WHERE event_ts BETWEEN {EXPECTED_START_TS} AND {EXPECTED_END_TS}
          AND behavior_type IN ('pv', 'fav', 'cart', 'buy')
        """
    )

    daily_query = """
        SELECT
            event_date,
            COUNT(*) AS total_events,
            COUNT(DISTINCT user_id) AS active_users,
            SUM(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS pv_events,
            SUM(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS fav_events,
            SUM(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS cart_events,
            SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_events,
            COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) AS buyer_users,
            ROUND(SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 4) AS buy_event_share_pct,
            ROUND(COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) * 100.0 / COUNT(DISTINCT user_id), 4) AS buyer_user_penetration_pct
        FROM clean_events
        GROUP BY event_date
        ORDER BY event_date
    """

    hourly_query = """
        SELECT
            event_hour,
            COUNT(*) AS total_events,
            COUNT(DISTINCT user_id) AS active_users,
            SUM(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS pv_events,
            SUM(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS fav_events,
            SUM(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS cart_events,
            SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_events,
            ROUND(SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 4) AS buy_event_share_pct
        FROM clean_events
        GROUP BY event_hour
        ORDER BY event_hour
    """

    validation_query = """
        SELECT
            (SELECT COUNT(*) FROM clean_events) AS raw_events,
            (SELECT SUM(total_events) FROM (""" + daily_query + """)) AS daily_events,
            (SELECT SUM(total_events) FROM (""" + hourly_query + """)) AS hourly_events,
            (SELECT COUNT(*) FROM (""" + daily_query + """)) AS days,
            (SELECT COUNT(*) FROM (""" + hourly_query + """)) AS hours
    """

    copy_query(con, daily_query, "05_daily_behavior_summary.csv")
    copy_query(con, hourly_query, "05_hourly_behavior_summary.csv")

    print("Time-pattern analysis complete")
    print("\nDaily summary:")
    print(con.execute(daily_query).fetchdf().to_string(index=False))
    print("\nTop 5 hours by purchase events:")
    print(con.execute(f"SELECT * FROM ({hourly_query}) ORDER BY buy_events DESC LIMIT 5").fetchdf().to_string(index=False))
    print("\nValidation checks:")
    print(con.execute(validation_query).fetchdf().to_string(index=False))


if __name__ == "__main__":
    main()
