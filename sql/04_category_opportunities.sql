-- 04_category_opportunities.sql
-- Question: which anonymous category IDs contain the most high-intent
-- user-category pairs that did not purchase in the project window?

CREATE OR REPLACE VIEW clean_events AS
SELECT user_id, item_id, category_id, behavior_type, event_ts
FROM read_csv(
    'data/raw/UserBehavior.csv',
    header = false,
    columns = {
        'user_id': 'BIGINT',
        'item_id': 'BIGINT',
        'category_id': 'BIGINT',
        'behavior_type': 'VARCHAR',
        'event_ts': 'BIGINT'
    }
)
WHERE event_ts BETWEEN 1511539200 AND 1512316799
  AND behavior_type IN ('pv', 'fav', 'cart', 'buy');

-- Correct grain: one row equals one user in one category.
CREATE OR REPLACE VIEW user_category_features AS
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
GROUP BY user_id, category_id;

-- Category-level conversion opportunity summary.
WITH category_summary AS (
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
        ) AS high_intent_no_buy_share_pct
    FROM user_category_features
    GROUP BY category_id
)
SELECT
    *,
    RANK() OVER (
        ORDER BY high_intent_no_buy_users DESC,
                 high_intent_no_buy_share_pct DESC,
                 intent_to_buy_user_rate_pct ASC
    ) AS opportunity_rank
FROM category_summary
WHERE intent_or_buy_users >= 100
  AND high_intent_no_buy_users > 0
ORDER BY opportunity_rank
LIMIT 50;
