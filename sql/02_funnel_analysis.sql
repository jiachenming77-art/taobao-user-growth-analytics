-- 02_funnel_analysis.sql
-- Core user-level funnel metrics for Taobao behavior events.
-- This is a user-flag funnel, not a strict ordered path funnel.
-- Official analysis window used in this project:
-- 2017-11-25 00:00:00 to 2017-12-03 23:59:59 China time.

CREATE OR REPLACE VIEW raw_user_behavior AS
SELECT *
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
);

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
WHERE event_ts BETWEEN 1511539200 AND 1512316799
  AND behavior_type IN ('pv', 'fav', 'cart', 'buy');

-- Overall event, user, item, and category coverage.
SELECT
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_id) AS active_users,
    COUNT(DISTINCT item_id) AS active_items,
    COUNT(DISTINCT category_id) AS active_categories,
    MIN(event_time) AS min_event_time,
    MAX(event_time) AS max_event_time,
    ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT user_id), 2) AS events_per_user
FROM clean_events;

-- Event volume and user penetration by behavior type.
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
    END;

-- User-level funnel.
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
ORDER BY step;

-- Conversion summary and operation opportunity size.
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
FROM counts;

-- Top high-intent users who did not purchase in the analysis window.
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
LIMIT 1000;
