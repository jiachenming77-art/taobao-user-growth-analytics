-- MySQL 8.0 全量分析层
-- 前置条件：sql/00_mysql_full_data_import.sql 已导入 user_behavior。
-- 本脚本只重建派生视图/表，不删除或修改原始表 user_behavior。

USE taobao_user_growth;
SET time_zone = '+08:00';

-- 项目窗口清洗视图。一行仍是一条用户—商品行为事件。
CREATE OR REPLACE VIEW clean_user_behavior AS
SELECT
    user_id,
    item_id,
    category_id,
    behavior_type,
    event_timestamp
FROM user_behavior
WHERE event_timestamp BETWEEN 1511539200 AND 1512316799
  AND behavior_type IN ('pv', 'fav', 'cart', 'buy');

-- 一人一行的行为特征。重跑时只替换派生表。
DROP TABLE IF EXISTS user_behavior_features;
CREATE TABLE user_behavior_features AS
SELECT
    user_id,
    SUM(behavior_type = 'pv') AS pv_count,
    SUM(behavior_type = 'fav') AS fav_count,
    SUM(behavior_type = 'cart') AS cart_count,
    SUM(behavior_type = 'buy') AS buy_count,
    COUNT(DISTINCT DATE(FROM_UNIXTIME(event_timestamp))) AS active_days,
    COUNT(DISTINCT item_id) AS unique_items,
    COUNT(DISTINCT category_id) AS unique_categories,
    MIN(event_timestamp) AS first_event_timestamp,
    MAX(event_timestamp) AS last_event_timestamp,
    COUNT(*) AS total_event_count
FROM clean_user_behavior
GROUP BY user_id;

ALTER TABLE user_behavior_features
    ADD PRIMARY KEY (user_id),
    ADD INDEX idx_user_intent (buy_count, cart_count, fav_count);

-- 用户分层视图：四类互斥并覆盖所有活跃用户。
CREATE OR REPLACE VIEW user_segments AS
SELECT
    *,
    CASE
        WHEN buy_count > 0 THEN '01_buyer'
        WHEN cart_count >= 2 THEN '02_high_intent_no_buy'
        WHEN cart_count = 1 OR fav_count > 0 THEN '03_hesitant_no_buy'
        ELSE '04_browse_only'
    END AS user_segment
FROM user_behavior_features;

-- 一名用户在一个类目一行，用于避免跨类目购买掩盖类目内未转化。
DROP TABLE IF EXISTS user_category_features;
CREATE TABLE user_category_features AS
SELECT
    user_id,
    category_id,
    SUM(behavior_type = 'pv') AS pv_count,
    SUM(behavior_type = 'fav') AS fav_count,
    SUM(behavior_type = 'cart') AS cart_count,
    SUM(behavior_type = 'buy') AS buy_count,
    COUNT(DISTINCT item_id) AS unique_item_count,
    MAX(event_timestamp) AS last_event_timestamp
FROM clean_user_behavior
GROUP BY user_id, category_id;

ALTER TABLE user_category_features
    ADD PRIMARY KEY (user_id, category_id),
    ADD INDEX idx_category_opportunity (category_id, buy_count, cart_count);

-- 类目机会汇总表。
DROP TABLE IF EXISTS category_opportunity_summary;
CREATE TABLE category_opportunity_summary AS
SELECT
    category_id,
    COUNT(*) AS engaged_users,
    SUM(pv_count > 0) AS viewed_users,
    SUM(fav_count > 0 OR cart_count > 0 OR buy_count > 0) AS intent_or_buy_users,
    SUM(buy_count > 0) AS buyer_users,
    SUM(cart_count > 0 AND buy_count = 0) AS cart_no_buy_users,
    SUM(cart_count >= 2 AND buy_count = 0) AS high_intent_no_buy_users,
    ROUND(
        SUM(buy_count > 0) * 100.0 /
        NULLIF(SUM(fav_count > 0 OR cart_count > 0 OR buy_count > 0), 0),
        4
    ) AS buyer_coverage_pct,
    ROUND(
        SUM(cart_count >= 2 AND buy_count = 0) * 100.0 /
        NULLIF(SUM(fav_count > 0 OR cart_count > 0 OR buy_count > 0), 0),
        4
    ) AS high_intent_no_buy_share_pct,
    ROUND(AVG(pv_count), 2) AS avg_pv_per_engaged_user,
    ROUND(AVG(unique_item_count), 2) AS avg_unique_items_per_engaged_user
FROM user_category_features
GROUP BY category_id;

ALTER TABLE category_opportunity_summary
    ADD PRIMARY KEY (category_id),
    ADD INDEX idx_opportunity_rank (high_intent_no_buy_users, intent_or_buy_users);

-- 闭环检查：两项都应与项目基准一致。
SELECT COUNT(*) AS clean_event_rows FROM clean_user_behavior;       -- 100095231
SELECT COUNT(*) AS active_users FROM user_behavior_features;        -- 987991
