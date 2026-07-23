"""Identify category-level conversion opportunities from user behavior events.

Analysis grain:
1. Aggregate to one row per user-category pair.
2. Summarize the resulting user-category pairs by category.

This avoids treating a purchase in one category as a purchase in every category
the same user browsed.
"""

from __future__ import annotations

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT_DIR = ROOT / "data" / "processed"

EXPECTED_START_TS = 1511539200
EXPECTED_END_TS = 1512316799
MIN_INTENT_USERS = 100


def copy_query(con: duckdb.DuckDBPyConnection, query: str, filename: str) -> None:
    output_path = (OUT_DIR / filename).as_posix()
    con.execute(f"COPY ({query}) TO '{output_path}' WITH (HEADER, DELIMITER ',')")


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Missing raw file: {RAW_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    raw_path = RAW_PATH.as_posix()

    con.execute(
        f"""
        CREATE OR REPLACE VIEW clean_events AS
        SELECT user_id, item_id, category_id, behavior_type, event_ts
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

    # One row = one user within one category.
    # A user can buy category A while abandoning category B, so user-level
    # purchase flags are not sufficient for this question.
    con.execute(
        """
        CREATE OR REPLACE TABLE user_category_features AS
        SELECT
            user_id,
            category_id,
            SUM(CASE WHEN behavior_type = 'pv' THEN 1 ELSE 0 END) AS pv_count,
            SUM(CASE WHEN behavior_type = 'fav' THEN 1 ELSE 0 END) AS fav_count,
            SUM(CASE WHEN behavior_type = 'cart' THEN 1 ELSE 0 END) AS cart_count,
            SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_count,
            COUNT(DISTINCT item_id) AS unique_items,
            MAX(event_ts) AS last_event_ts
        FROM clean_events
        GROUP BY user_id, category_id
        """
    )

    category_summary_query = f"""
        SELECT
            category_id,
            COUNT(*) AS engaged_users,
            SUM(CASE WHEN pv_count > 0 THEN 1 ELSE 0 END) AS viewed_users,
            SUM(CASE WHEN fav_count > 0 OR cart_count > 0 OR buy_count > 0 THEN 1 ELSE 0 END) AS intent_or_buy_users,
            SUM(CASE WHEN buy_count > 0 THEN 1 ELSE 0 END) AS buyer_users,
            SUM(CASE WHEN cart_count > 0 AND buy_count = 0 THEN 1 ELSE 0 END) AS cart_no_buy_users,
            SUM(CASE WHEN cart_count >= 2 AND buy_count = 0 THEN 1 ELSE 0 END) AS high_intent_no_buy_users,
            ROUND(
                SUM(CASE WHEN buy_count > 0 THEN 1 ELSE 0 END) * 100.0
                / NULLIF(SUM(CASE WHEN fav_count > 0 OR cart_count > 0 OR buy_count > 0 THEN 1 ELSE 0 END), 0),
                4
            ) AS intent_to_buy_user_rate_pct,
            ROUND(
                SUM(CASE WHEN cart_count >= 2 AND buy_count = 0 THEN 1 ELSE 0 END) * 100.0
                / NULLIF(SUM(CASE WHEN fav_count > 0 OR cart_count > 0 OR buy_count > 0 THEN 1 ELSE 0 END), 0),
                4
            ) AS high_intent_no_buy_share_pct,
            ROUND(AVG(pv_count), 2) AS avg_pv_per_engaged_user,
            ROUND(AVG(unique_items), 2) AS avg_unique_items_per_engaged_user
        FROM user_category_features
        GROUP BY category_id
    """

    # Materialize the two expensive aggregations once. The following exports and
    # validation checks can then reuse the same user-category and category tables.
    con.execute(f"CREATE OR REPLACE TABLE category_summary AS {category_summary_query}")
    category_summary_query = "SELECT * FROM category_summary"

    top_opportunities_query = f"""
        SELECT
            *,
            RANK() OVER (
                ORDER BY high_intent_no_buy_users DESC,
                         high_intent_no_buy_share_pct DESC,
                         intent_to_buy_user_rate_pct ASC
            ) AS opportunity_rank
        FROM ({category_summary_query})
        WHERE intent_or_buy_users >= {MIN_INTENT_USERS}
          AND high_intent_no_buy_users > 0
        ORDER BY opportunity_rank
        LIMIT 50
    """

    high_intent_user_category_query = """
        SELECT
            user_id,
            category_id,
            pv_count,
            fav_count,
            cart_count,
            buy_count,
            unique_items,
            last_event_ts
        FROM user_category_features
        WHERE cart_count >= 2 AND buy_count = 0
        ORDER BY cart_count DESC, fav_count DESC, pv_count DESC
        LIMIT 1000
    """

    validation_query = f"""
        SELECT
            (SELECT COUNT(DISTINCT category_id) FROM clean_events) AS raw_categories,
            (SELECT COUNT(*) FROM ({category_summary_query})) AS summarized_categories,
            (SELECT COUNT(*) FROM ({category_summary_query}) WHERE buyer_users > intent_or_buy_users) AS invalid_buyer_counts,
            (SELECT COUNT(*) FROM ({category_summary_query}) WHERE high_intent_no_buy_users > cart_no_buy_users) AS invalid_high_intent_counts
    """

    copy_query(con, category_summary_query, "04_category_conversion_summary.csv")
    copy_query(con, top_opportunities_query, "04_top_high_intent_no_buy_categories.csv")
    copy_query(con, high_intent_user_category_query, "04_high_intent_no_buy_user_category_top1000.csv")

    print("Category opportunity analysis complete")
    print("\nTop opportunity categories:")
    print(con.execute(top_opportunities_query).fetchdf().to_string(index=False))
    print("\nValidation checks:")
    print(con.execute(validation_query).fetchdf().to_string(index=False))
    print("\nOutputs written to data/processed/")


if __name__ == "__main__":
    main()
