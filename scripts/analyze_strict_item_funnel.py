"""Build an ordered funnel at the user-item grain.

A pair reaches the last stage when at least one intent event occurs between a
view and a later purchase. This avoids relying only on each behavior's first
timestamp, which can undercount pairs whose earlier events happened out of
order but whose later events form a valid sequence.
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "UserBehavior.csv"
OUT = ROOT / "data" / "processed"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    p = RAW.as_posix()
    query = f"""
    WITH user_item AS (
        SELECT
            user_id,
            item_id,
            MIN(event_ts) FILTER (WHERE behavior_type = 'pv') AS first_view_ts,
            LIST(event_ts ORDER BY event_ts)
                FILTER (WHERE behavior_type IN ('fav', 'cart')) AS intent_timestamps,
            MAX(event_ts) FILTER (WHERE behavior_type = 'buy') AS last_buy_ts
        FROM read_csv(
            '{p}',
            header = false,
            columns = {{
                'user_id': 'BIGINT',
                'item_id': 'BIGINT',
                'category_id': 'BIGINT',
                'behavior_type': 'VARCHAR',
                'event_ts': 'BIGINT'
            }}
        )
        WHERE event_ts BETWEEN 1511539200 AND 1512316799
          AND behavior_type IN ('pv', 'fav', 'cart', 'buy')
        GROUP BY user_id, item_id
    ),
    flags AS (
        SELECT
            first_view_ts IS NOT NULL AS has_view,
            first_view_ts IS NOT NULL
                AND COALESCE(
                    LEN(LIST_FILTER(intent_timestamps, ts -> ts >= first_view_ts)),
                    0
                ) > 0 AS has_intent_after_view,
            first_view_ts IS NOT NULL
                AND last_buy_ts IS NOT NULL
                AND COALESCE(
                    LEN(
                        LIST_FILTER(
                            intent_timestamps,
                            ts -> ts BETWEEN first_view_ts AND last_buy_ts
                        )
                    ),
                    0
                ) > 0 AS has_buy_after_intent
        FROM user_item
    ),
    stage_counts AS (
        SELECT 1 AS stage_order, '01_viewed_item' AS stage,
               COUNT(*) FILTER (WHERE has_view) AS pairs
        FROM flags
        UNION ALL
        SELECT 2, '02_intent_after_view',
               COUNT(*) FILTER (WHERE has_intent_after_view)
        FROM flags
        UNION ALL
        SELECT 3, '03_buy_after_intent',
               COUNT(*) FILTER (WHERE has_buy_after_intent)
        FROM flags
    ),
    rates AS (
        SELECT
            *,
            MAX(pairs) OVER () AS viewed_pairs,
            LAG(pairs) OVER (ORDER BY stage_order) AS previous_pairs
        FROM stage_counts
    )
    SELECT
        stage,
        pairs,
        ROUND(pairs * 100.0 / NULLIF(viewed_pairs, 0), 4) AS pct_of_view_pairs,
        CASE
            WHEN previous_pairs IS NULL THEN 100.0
            ELSE ROUND(pairs * 100.0 / NULLIF(previous_pairs, 0), 4)
        END AS step_conversion_pct,
        CASE
            WHEN previous_pairs IS NULL THEN 0.0
            ELSE ROUND((previous_pairs - pairs) * 100.0 / NULLIF(previous_pairs, 0), 4)
        END AS step_loss_pct
    FROM rates
    ORDER BY stage_order
    """
    output_path = (OUT / "06_strict_user_item_funnel.csv").as_posix()
    con.execute(f"CREATE OR REPLACE TEMP TABLE funnel_result AS {query}")
    con.execute(f"COPY funnel_result TO '{output_path}' WITH (HEADER)")

    cursor = con.execute("SELECT * FROM funnel_result")
    column_names = [column[0] for column in cursor.description]
    print("\t".join(column_names))
    for row in cursor.fetchall():
        print("\t".join(str(value) for value in row))


if __name__ == "__main__":
    main()
