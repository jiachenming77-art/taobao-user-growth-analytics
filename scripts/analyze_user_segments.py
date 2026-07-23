"""Build user-level features and actionable segments for the Taobao behavior data.

The script intentionally uses the same official nine-calendar-day window as the funnel
analysis, so that the funnel and segmentation numbers can be compared directly.
"""

from __future__ import annotations

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_DIR = ROOT / "data" / "processed"

EXPECTED_START_TS = 1511539200  # 2017-11-25 00:00:00 China time
EXPECTED_END_TS = 1512316799  # 2017-12-03 23:59:59 China time


def copy_query(con: duckdb.DuckDBPyConnection, query: str, filename: str) -> None:
    """Write a query result into the processed-data directory."""
    output_path = (OUT_DIR / filename).as_posix()
    con.execute(f"COPY ({query}) TO '{output_path}' WITH (HEADER, DELIMITER ',')")


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    raw_path = RAW_PATH.as_posix()

    # 1. Read the source file and keep only the documented project window.
    con.execute(
        f"""
        CREATE OR REPLACE VIEW clean_events AS
        SELECT
            user_id,
            item_id,
            category_id,
            behavior_type,
            event_ts,
            CAST(to_timestamp(event_ts) AS DATE) AS event_date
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
        )
        WHERE event_ts BETWEEN {EXPECTED_START_TS} AND {EXPECTED_END_TS}
          AND behavior_type IN ('pv', 'fav', 'cart', 'buy')
        """
    )

    # 2. Aggregate event-level data to one row per user.
    # These features are the inputs for both the segment label and priority level.
    con.execute(
        f"""
        CREATE OR REPLACE VIEW user_features AS
        WITH base AS (
            SELECT
                user_id,
                SUM(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS pv_count,
                SUM(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS fav_count,
                SUM(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS cart_count,
                SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_count,
                COUNT(DISTINCT event_date) AS active_days,
                COUNT(DISTINCT item_id) AS unique_items,
                COUNT(DISTINCT category_id) AS unique_categories,
                MAX(event_ts) AS last_event_ts
            FROM clean_events
            GROUP BY user_id
        )
        SELECT
            *,
            CAST(to_timestamp(last_event_ts) AS DATE) AS last_event_date,
            ROUND(({EXPECTED_END_TS} - last_event_ts) / 86400.0, 2) AS recency_days,
            ROUND(pv_count * 0.1 + fav_count * 2 + cart_count * 3, 2) AS intent_score,
            CASE
                WHEN buy_count > 0 THEN '01_buyer'
                WHEN cart_count >= 2 THEN '02_high_intent_no_buy'
                WHEN cart_count = 1 OR fav_count > 0 THEN '03_hesitant_no_buy'
                ELSE '04_browse_only'
            END AS user_segment,
            CASE
                WHEN buy_count > 0 THEN 'P0_not_targeted_buyer'
                WHEN cart_count >= 2 AND ({EXPECTED_END_TS} - last_event_ts) / 86400.0 <= 1 THEN 'P1_hot'
                WHEN cart_count >= 2
                  OR (cart_count = 1 AND ({EXPECTED_END_TS} - last_event_ts) / 86400.0 <= 1)
                  OR (fav_count >= 2 AND ({EXPECTED_END_TS} - last_event_ts) / 86400.0 <= 1)
                    THEN 'P2_warm'
                WHEN cart_count > 0 OR fav_count > 0 THEN 'P3_nurture'
                ELSE 'P4_browse_only'
            END AS operation_priority
        FROM base
        """
    )

    segment_summary_query = """
        WITH totals AS (SELECT COUNT(*) AS active_users FROM user_features)
        SELECT
            user_segment,
            COUNT(*) AS users,
            ROUND(COUNT(*) * 100.0 / MAX(active_users), 4) AS user_share_pct,
            ROUND(AVG(pv_count), 2) AS avg_pv_count,
            ROUND(AVG(fav_count), 2) AS avg_fav_count,
            ROUND(AVG(cart_count), 2) AS avg_cart_count,
            ROUND(AVG(buy_count), 2) AS avg_buy_count,
            ROUND(AVG(active_days), 2) AS avg_active_days,
            ROUND(AVG(unique_items), 2) AS avg_unique_items,
            ROUND(AVG(recency_days), 2) AS avg_recency_days,
            ROUND(AVG(intent_score), 2) AS avg_intent_score
        FROM user_features
        CROSS JOIN totals
        GROUP BY user_segment
        ORDER BY user_segment
    """

    priority_summary_query = """
        WITH totals AS (SELECT COUNT(*) AS non_buyers FROM user_features WHERE buy_count = 0)
        SELECT
            operation_priority,
            COUNT(*) AS users,
            ROUND(COUNT(*) * 100.0 / MAX(non_buyers), 4) AS share_of_non_buyers_pct,
            ROUND(AVG(pv_count), 2) AS avg_pv_count,
            ROUND(AVG(fav_count), 2) AS avg_fav_count,
            ROUND(AVG(cart_count), 2) AS avg_cart_count,
            ROUND(AVG(recency_days), 2) AS avg_recency_days,
            ROUND(AVG(intent_score), 2) AS avg_intent_score
        FROM user_features
        CROSS JOIN totals
        WHERE buy_count = 0
        GROUP BY operation_priority
        ORDER BY operation_priority
    """

    priority_users_query = """
        SELECT
            user_id,
            operation_priority,
            user_segment,
            pv_count,
            fav_count,
            cart_count,
            buy_count,
            active_days,
            unique_items,
            unique_categories,
            recency_days,
            intent_score,
            last_event_ts
        FROM user_features
        WHERE operation_priority IN ('P1_hot', 'P2_warm')
        ORDER BY
            CASE operation_priority WHEN 'P1_hot' THEN 1 ELSE 2 END,
            intent_score DESC,
            recency_days ASC,
            pv_count DESC
        LIMIT 1000
    """

    last_active_date_query = """
        SELECT
            last_event_date,
            COUNT(*) AS users,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS user_share_pct
        FROM user_features
        GROUP BY last_event_date
        ORDER BY last_event_date
    """

    # A compact completeness check: segment counts must equal the active-user count.
    validation_query = """
        SELECT
            (SELECT COUNT(*) FROM user_features) AS active_users,
            (SELECT SUM(users) FROM (""" + segment_summary_query + """)) AS segment_users,
            (SELECT COUNT(*) FROM user_features WHERE buy_count = 0) AS non_buyers,
            (SELECT SUM(users) FROM (""" + priority_summary_query + """)) AS priority_users
    """

    copy_query(con, segment_summary_query, "03_user_segment_summary.csv")
    copy_query(con, priority_summary_query, "03_operation_priority_summary.csv")
    copy_query(con, priority_users_query, "03_priority_users_top1000.csv")
    copy_query(con, last_active_date_query, "03_last_active_date_distribution.csv")

    print("User segmentation complete")
    print("\nSegment summary:")
    print(con.execute(segment_summary_query).fetchdf().to_string(index=False))
    print("\nNon-buyer priority summary:")
    print(con.execute(priority_summary_query).fetchdf().to_string(index=False))
    print("\nLast active-date distribution:")
    print(con.execute(last_active_date_query).fetchdf().to_string(index=False))
    print("\nCompleteness check:")
    print(con.execute(validation_query).fetchdf().to_string(index=False))
    print("\nOutputs written to data/processed/")


if __name__ == "__main__":
    main()
