-- MySQL practice script for the 100k Taobao UserBehavior sample.
-- This file is for learning SQL only. Do not use the 100k sample for final business conclusions.

CREATE DATABASE IF NOT EXISTS taobao_user_growth;
USE taobao_user_growth;

DROP TABLE IF EXISTS user_behavior_sample;

CREATE TABLE user_behavior_sample (
    user_id BIGINT NOT NULL,
    item_id BIGINT NOT NULL,
    category_id BIGINT NOT NULL,
    behavior_type VARCHAR(10) NOT NULL,
    event_timestamp BIGINT NOT NULL
);

-- If LOAD DATA LOCAL INFILE is disabled, enable it in your MySQL client/connection first.
-- Windows path notes:
-- 1. Use forward slashes, or
-- 2. Escape backslashes as double backslashes.
--
-- Example:
-- LOAD DATA LOCAL INFILE 'C:/Users/100626/Documents/Codex/2026-07-20/new-chat-2/taobao-user-growth-analytics/data/processed/user_behavior_sample_100k.csv'
-- INTO TABLE user_behavior_sample
-- FIELDS TERMINATED BY ','
-- ENCLOSED BY '"'
-- LINES TERMINATED BY '\r\n'
-- IGNORE 1 LINES
-- (user_id, item_id, category_id, behavior_type, event_timestamp);

-- 1. Check imported rows and basic schema logic.
SELECT
    COUNT(*) AS row_count,
    COUNT(DISTINCT user_id) AS active_users,
    COUNT(DISTINCT item_id) AS active_items,
    COUNT(DISTINCT category_id) AS active_categories
FROM user_behavior_sample;

-- 2. Check behavior distribution.
SELECT
    behavior_type,
    COUNT(*) AS event_count,
    ROUND(COUNT(*) / (SELECT COUNT(*) FROM user_behavior_sample) * 100, 2) AS event_share_pct
FROM user_behavior_sample
GROUP BY behavior_type
ORDER BY event_count DESC;

-- 3. Convert Unix timestamp to readable time.
-- Set the session timezone to China time before using FROM_UNIXTIME.
SET time_zone = '+08:00';

SELECT
    user_id,
    item_id,
    category_id,
    behavior_type,
    event_timestamp,
    FROM_UNIXTIME(event_timestamp) AS event_time,
    DATE(FROM_UNIXTIME(event_timestamp)) AS event_date
FROM user_behavior_sample
LIMIT 20;

-- 4. Daily behavior trend.
SELECT
    DATE(FROM_UNIXTIME(event_timestamp)) AS event_date,
    behavior_type,
    COUNT(*) AS event_count
FROM user_behavior_sample
GROUP BY event_date, behavior_type
ORDER BY event_date, behavior_type;

-- 5. User-level funnel flags.
-- This means: did the user perform each behavior at least once in this sample?
WITH user_flags AS (
    SELECT
        user_id,
        MAX(behavior_type = 'pv') AS has_pv,
        MAX(behavior_type = 'fav') AS has_fav,
        MAX(behavior_type = 'cart') AS has_cart,
        MAX(behavior_type = 'buy') AS has_buy
    FROM user_behavior_sample
    GROUP BY user_id
)
SELECT
    COUNT(*) AS active_users,
    SUM(has_pv) AS view_users,
    SUM(has_fav OR has_cart) AS intent_users,
    SUM(has_cart) AS cart_users,
    SUM(has_buy) AS buyer_users,
    ROUND(SUM(has_buy) / SUM(has_pv) * 100, 2) AS view_to_buy_user_rate_pct,
    ROUND(SUM(has_buy) / SUM(has_fav OR has_cart) * 100, 2) AS intent_to_buy_user_rate_pct,
    ROUND((SUM(has_fav OR has_cart) - SUM(has_buy)) / SUM(has_fav OR has_cart) * 100, 2) AS intent_no_buy_user_share_pct
FROM user_flags;

-- 6. High-intent users without purchase.
WITH user_behavior_counts AS (
    SELECT
        user_id,
        SUM(behavior_type = 'pv') AS pv_count,
        SUM(behavior_type = 'fav') AS fav_count,
        SUM(behavior_type = 'cart') AS cart_count,
        SUM(behavior_type = 'buy') AS buy_count,
        COUNT(DISTINCT DATE(FROM_UNIXTIME(event_timestamp))) AS active_days,
        MAX(FROM_UNIXTIME(event_timestamp)) AS last_event_time
    FROM user_behavior_sample
    GROUP BY user_id
)
SELECT
    user_id,
    pv_count,
    fav_count,
    cart_count,
    buy_count,
    active_days,
    last_event_time
FROM user_behavior_counts
WHERE buy_count = 0
  AND (cart_count > 0 OR fav_count > 0)
ORDER BY cart_count DESC, fav_count DESC, pv_count DESC
LIMIT 100;
