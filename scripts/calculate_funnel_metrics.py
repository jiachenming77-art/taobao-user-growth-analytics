from __future__ import annotations

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_DIR = ROOT / "data" / "processed"

EXPECTED_START_TS = 1511539200
EXPECTED_END_TS = 1512316799


def write_csv(con: duckdb.DuckDBPyConnection, query: str, output_name: str) -> None:
    out_path = (OUT_DIR / output_name).as_posix()
    con.execute(f"COPY ({query}) TO '{out_path}' WITH (HEADER, DELIMITER ',')")


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    raw_path = RAW_PATH.as_posix()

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

    con.execute(
        f"""
        CREATE OR REPLACE VIEW clean_events AS
        SELECT
            user_id,
            item_id,
            category_id,
            behavior_type,
            event_ts,
            to_timestamp(event_ts) AS event_time,
            CAST(to_timestamp(event_ts) AS DATE) AS event_date,
            EXTRACT(hour FROM to_timestamp(event_ts)) AS event_hour
        FROM raw_user_behavior
        WHERE event_ts BETWEEN {EXPECTED_START_TS} AND {EXPECTED_END_TS}
          AND behavior_type IN ('pv', 'fav', 'cart', 'buy');
        """
    )

    overview_query = """
        SELECT
            COUNT(*) AS total_events,
            COUNT(DISTINCT user_id) AS active_users,
            COUNT(DISTINCT item_id) AS active_items,
            COUNT(DISTINCT category_id) AS active_categories,
            MIN(event_time) AS min_event_time,
            MAX(event_time) AS max_event_time,
            ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT user_id), 2) AS events_per_user
        FROM clean_events
    """

    behavior_query = """
        SELECT
            behavior_type,
            COUNT(*) AS event_count,
            COUNT(DISTINCT user_id) AS user_count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS event_share_pct,
            ROUND(COUNT(DISTINCT user_id) * 100.0 / MAX(total_users), 4) AS user_penetration_pct
        FROM clean_events
        CROSS JOIN (SELECT COUNT(DISTINCT user_id) AS total_users FROM clean_events)
        GROUP BY behavior_type
        ORDER BY
            CASE behavior_type
                WHEN 'pv' THEN 1
                WHEN 'fav' THEN 2
                WHEN 'cart' THEN 3
                WHEN 'buy' THEN 4
            END
    """

    user_funnel_query = """
        WITH user_flags AS (
            SELECT
                user_id,
                MAX(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS has_pv,
                MAX(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS has_fav,
                MAX(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS has_cart,
                MAX(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS has_buy
            FROM clean_events
            GROUP BY user_id
        ),
        totals AS (
            SELECT COUNT(*) AS active_users FROM user_flags
        )
        SELECT
            step,
            users,
            ROUND(users * 100.0 / active_users, 4) AS pct_of_active_users
        FROM (
            SELECT '01_any_behavior' AS step, COUNT(*) AS users FROM user_flags
            UNION ALL SELECT '02_viewed_item', SUM(has_pv) FROM user_flags
            UNION ALL SELECT '03_favorited_or_carted', SUM(CASE WHEN has_fav = 1 OR has_cart = 1 THEN 1 ELSE 0 END) FROM user_flags
            UNION ALL SELECT '04_added_to_cart', SUM(has_cart) FROM user_flags
            UNION ALL SELECT '05_purchased', SUM(has_buy) FROM user_flags
        )
        CROSS JOIN totals
        ORDER BY step
    """

    conversion_query = """
        WITH user_flags AS (
            SELECT
                user_id,
                MAX(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS has_pv,
                MAX(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS has_fav,
                MAX(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS has_cart,
                MAX(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS has_buy
            FROM clean_events
            GROUP BY user_id
        ),
        counts AS (
            SELECT
                SUM(has_pv) AS viewed_users,
                SUM(CASE WHEN has_fav = 1 OR has_cart = 1 THEN 1 ELSE 0 END) AS intent_users,
                SUM(has_cart) AS cart_users,
                SUM(has_buy) AS buyer_users,
                SUM(CASE WHEN has_cart = 1 AND has_buy = 1 THEN 1 ELSE 0 END) AS cart_and_buy_users,
                SUM(CASE WHEN (has_fav = 1 OR has_cart = 1) AND has_buy = 0 THEN 1 ELSE 0 END) AS high_intent_no_buy_users
            FROM user_flags
        )
        SELECT
            viewed_users,
            intent_users,
            cart_users,
            buyer_users,
            high_intent_no_buy_users,
            ROUND(buyer_users * 100.0 / viewed_users, 4) AS view_to_buy_user_rate_pct,
            ROUND(intent_users * 100.0 / viewed_users, 4) AS view_to_intent_user_rate_pct,
            ROUND(buyer_users * 100.0 / intent_users, 4) AS intent_to_buy_user_rate_pct,
            ROUND(buyer_users * 100.0 / cart_users, 4) AS cart_user_to_buy_user_rate_pct,
            ROUND(high_intent_no_buy_users * 100.0 / intent_users, 4) AS high_intent_no_buy_share_pct
        FROM counts
    """

    high_intent_query = """
        SELECT
            user_id,
            SUM(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS pv_count,
            SUM(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS fav_count,
            SUM(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS cart_count,
            SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_count,
            COUNT(DISTINCT event_date) AS active_days,
            MAX(event_time) AS last_event_time
        FROM clean_events
        GROUP BY user_id
        HAVING buy_count = 0 AND (cart_count > 0 OR fav_count > 0)
        ORDER BY cart_count DESC, fav_count DESC, pv_count DESC
        LIMIT 1000
    """

    overview = con.execute(overview_query).fetchdf()
    behavior = con.execute(behavior_query).fetchdf()
    user_funnel = con.execute(user_funnel_query).fetchdf()
    conversion = con.execute(conversion_query).fetchdf()

    write_csv(con, overview_query, "02_overview_metrics.csv")
    write_csv(con, behavior_query, "02_behavior_metrics.csv")
    write_csv(con, user_funnel_query, "02_user_funnel.csv")
    write_csv(con, conversion_query, "02_conversion_summary.csv")
    write_csv(con, high_intent_query, "02_high_intent_no_buy_users_top1000.csv")

    print("Funnel metrics complete")
    print()
    print("Overview:")
    print(overview.to_string(index=False))
    print()
    print("Behavior metrics:")
    print(behavior.to_string(index=False))
    print()
    print("User funnel:")
    print(user_funnel.to_string(index=False))
    print()
    print("Conversion summary:")
    print(conversion.to_string(index=False))
    print()
    print("Outputs written to data/processed/")


if __name__ == "__main__":
    main()
