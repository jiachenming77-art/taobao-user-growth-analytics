-- 03_user_segmentation.sql
-- Goal: turn event-level Taobao behavior data into user-level operational segments.
-- Scope: 2017-11-25 00:00:00 to 2017-12-03 23:59:59 China time.

CREATE OR REPLACE VIEW clean_events AS
SELECT
    user_id,
    item_id,
    category_id,
    behavior_type,
    event_ts,
    CAST(to_timestamp(event_ts) AS DATE) AS event_date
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

-- One row equals one user. Do not group by item here: we are deciding who to target.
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
    ROUND((1512316799 - last_event_ts) / 86400.0, 2) AS recency_days,
    ROUND(pv_count * 0.1 + fav_count * 2 + cart_count * 3, 2) AS intent_score,
    CASE
        WHEN buy_count > 0 THEN '01_buyer'
        WHEN cart_count >= 2 THEN '02_high_intent_no_buy'
        WHEN cart_count = 1 OR fav_count > 0 THEN '03_hesitant_no_buy'
        ELSE '04_browse_only'
    END AS user_segment,
    CASE
        WHEN buy_count > 0 THEN 'P0_not_targeted_buyer'
        WHEN cart_count >= 2 AND (1512316799 - last_event_ts) / 86400.0 <= 1 THEN 'P1_hot'
        WHEN cart_count >= 2
          OR (cart_count = 1 AND (1512316799 - last_event_ts) / 86400.0 <= 1)
          OR (fav_count >= 2 AND (1512316799 - last_event_ts) / 86400.0 <= 1)
            THEN 'P2_warm'
        WHEN cart_count > 0 OR fav_count > 0 THEN 'P3_nurture'
        ELSE 'P4_browse_only'
    END AS operation_priority
FROM base;

-- Segment scale and behavior depth. Segment shares should sum to 100%.
WITH totals AS (SELECT COUNT(*) AS active_users FROM user_features)
SELECT
    user_segment,
    COUNT(*) AS users,
    ROUND(COUNT(*) * 100.0 / MAX(active_users), 4) AS user_share_pct,
    ROUND(AVG(pv_count), 2) AS avg_pv_count,
    ROUND(AVG(fav_count), 2) AS avg_fav_count,
    ROUND(AVG(cart_count), 2) AS avg_cart_count,
    ROUND(AVG(active_days), 2) AS avg_active_days,
    ROUND(AVG(recency_days), 2) AS avg_recency_days
FROM user_features
CROSS JOIN totals
GROUP BY user_segment
ORDER BY user_segment;

-- The audience list is only an analytical output: the raw data has no user identity
-- or marketing-consent fields, so it cannot be used for actual outreach.
SELECT
    user_id,
    operation_priority,
    user_segment,
    pv_count,
    fav_count,
    cart_count,
    active_days,
    recency_days,
    intent_score
FROM user_features
WHERE operation_priority IN ('P1_hot', 'P2_warm')
ORDER BY
    CASE operation_priority WHEN 'P1_hot' THEN 1 ELSE 2 END,
    intent_score DESC,
    recency_days ASC
LIMIT 1000;
