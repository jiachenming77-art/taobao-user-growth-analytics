-- MySQL 8.0 作品集最终结果
-- 在 Workbench 中一次选中一个“表”对应的 SQL，点击黄色闪电执行。
-- SELECT 只产生临时 Result Grid；需要展示时再导出为 CSV。

USE taobao_user_growth;
SET time_zone = '+08:00';

-- 表 1：全量用户行为原始时间边界检查
SELECT
    COUNT(*) AS event_row_count,
    MIN(event_timestamp) AS min_event_timestamp,
    MAX(event_timestamp) AS max_event_timestamp,
    FROM_UNIXTIME(MIN(event_timestamp)) AS min_event_time,
    FROM_UNIXTIME(MAX(event_timestamp)) AS max_event_time
FROM user_behavior;

-- 表 2：全量用户行为数据时间窗口清洗统计
SELECT
    COUNT(*) AS total_rows,
    SUM(event_timestamp BETWEEN 1511539200 AND 1512316799) AS project_window_rows,
    SUM(event_timestamp NOT BETWEEN 1511539200 AND 1512316799) AS outside_window_rows,
    ROUND(SUM(event_timestamp NOT BETWEEN 1511539200 AND 1512316799) * 100.0 / COUNT(*), 5) AS outside_window_pct,
    FROM_UNIXTIME(1511539200) AS project_start_time,
    FROM_UNIXTIME(1512316799) AS project_end_time
FROM user_behavior;

-- 表 3：项目窗口内用户行为类型分布
SELECT
    behavior_type,
    COUNT(*) AS event_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS event_share_pct
FROM clean_user_behavior
GROUP BY behavior_type
ORDER BY event_count DESC;

-- 表 4：项目窗口内用户行为覆盖统计
SELECT
    COUNT(*) AS active_users,
    SUM(pv_count > 0) AS view_users,
    ROUND(SUM(pv_count > 0) * 100.0 / COUNT(*), 4) AS view_user_penetration_pct,
    SUM(fav_count > 0) AS favorite_users,
    ROUND(SUM(fav_count > 0) * 100.0 / COUNT(*), 4) AS favorite_user_penetration_pct,
    SUM(cart_count > 0) AS cart_users,
    ROUND(SUM(cart_count > 0) * 100.0 / COUNT(*), 4) AS cart_user_penetration_pct,
    SUM(buy_count > 0) AS buyer_users,
    ROUND(SUM(buy_count > 0) * 100.0 / COUNT(*), 4) AS buyer_user_penetration_pct
FROM user_behavior_features;

-- 表 5：每日行为规模与购买用户覆盖情况
SELECT
    DATE(FROM_UNIXTIME(event_timestamp)) AS event_date,
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_id) AS active_users,
    SUM(behavior_type = 'buy') AS buy_events,
    COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) AS buyer_users,
    ROUND(SUM(behavior_type = 'buy') * 100.0 / COUNT(*), 4) AS buy_event_share_pct,
    ROUND(
        COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) * 100.0 /
        COUNT(DISTINCT user_id), 4
    ) AS buyer_user_penetration_pct
FROM clean_user_behavior
GROUP BY DATE(FROM_UNIXTIME(event_timestamp))
ORDER BY event_date;

-- 表 6：每小时行为规模与购买用户覆盖情况
SELECT
    HOUR(FROM_UNIXTIME(event_timestamp)) AS event_hour,
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_id) AS active_users,
    SUM(behavior_type = 'buy') AS buy_events,
    COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) AS buyer_users,
    ROUND(SUM(behavior_type = 'buy') * 100.0 / COUNT(*), 4) AS buy_event_share_pct,
    ROUND(
        COUNT(DISTINCT CASE WHEN behavior_type = 'buy' THEN user_id END) * 100.0 /
        COUNT(DISTINCT user_id), 4
    ) AS buyer_user_penetration_pct
FROM clean_user_behavior
GROUP BY HOUR(FROM_UNIXTIME(event_timestamp))
ORDER BY event_hour;

-- 表 7：用户分群规模与平均行为特征
SELECT
    user_segment,
    COUNT(*) AS user_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 4) AS user_share_pct,
    ROUND(AVG(pv_count), 2) AS avg_pv_count,
    ROUND(AVG(fav_count), 2) AS avg_fav_count,
    ROUND(AVG(cart_count), 2) AS avg_cart_count,
    ROUND(AVG(buy_count), 2) AS avg_buy_count,
    ROUND(AVG(active_days), 2) AS avg_active_days
FROM user_segments
GROUP BY user_segment
ORDER BY user_segment;

-- 表 8：高意向未购买用户最多的类目 Top 20
SELECT
    category_id,
    engaged_users,
    viewed_users,
    intent_or_buy_users,
    buyer_users,
    cart_no_buy_users,
    high_intent_no_buy_users,
    buyer_coverage_pct,
    high_intent_no_buy_share_pct,
    avg_pv_per_engaged_user,
    avg_unique_items_per_engaged_user
FROM category_opportunity_summary
WHERE intent_or_buy_users >= 100
  AND high_intent_no_buy_users > 0
ORDER BY high_intent_no_buy_users DESC,
         high_intent_no_buy_share_pct DESC,
         buyer_coverage_pct ASC
LIMIT 20;

-- 表 9：头部机会类目的高意向未购买用户候选名单 Top 1000
WITH top_category AS (
    SELECT category_id
    FROM category_opportunity_summary
    WHERE intent_or_buy_users >= 100
      AND high_intent_no_buy_users > 0
    ORDER BY high_intent_no_buy_users DESC,
             high_intent_no_buy_share_pct DESC,
             buyer_coverage_pct ASC
    LIMIT 1
)
SELECT
    feature.user_id,
    feature.category_id,
    feature.pv_count,
    feature.fav_count,
    feature.cart_count,
    feature.buy_count,
    feature.unique_item_count,
    FROM_UNIXTIME(feature.last_event_timestamp) AS last_event_time
FROM user_category_features AS feature
INNER JOIN top_category
    ON top_category.category_id = feature.category_id
WHERE feature.cart_count >= 2
  AND feature.buy_count = 0
ORDER BY feature.cart_count DESC,
         feature.fav_count DESC,
         feature.pv_count DESC
LIMIT 1000;

-- 表 10：项目核心用户指标与运营机会汇总
SELECT
    COUNT(*) AS active_users,
    SUM(pv_count > 0) AS viewed_users,
    SUM(fav_count > 0 OR cart_count > 0) AS intent_users,
    SUM(cart_count > 0) AS cart_users,
    SUM(buy_count > 0) AS buyer_users,
    SUM((fav_count > 0 OR cart_count > 0) AND buy_count > 0) AS intent_and_buyer_users,
    SUM((fav_count > 0 OR cart_count > 0) AND buy_count = 0) AS intent_no_buy_users,
    SUM(cart_count >= 2 AND buy_count = 0) AS repeat_cart_no_buy_users,
    ROUND(SUM(buy_count > 0) * 100.0 / COUNT(*), 4) AS buyer_user_coverage_pct,
    ROUND(
        SUM((fav_count > 0 OR cart_count > 0) AND buy_count > 0) * 100.0 /
        NULLIF(SUM(fav_count > 0 OR cart_count > 0), 0), 4
    ) AS intent_user_buy_coverage_pct,
    ROUND(
        SUM((fav_count > 0 OR cart_count > 0) AND buy_count = 0) * 100.0 /
        NULLIF(SUM(fav_count > 0 OR cart_count > 0), 0), 4
    ) AS intent_no_buy_share_pct,
    ROUND(
        SUM(cart_count >= 2 AND buy_count = 0) * 100.0 /
        NULLIF(SUM((fav_count > 0 OR cart_count > 0) AND buy_count = 0), 0), 4
    ) AS repeat_cart_share_of_intent_no_buy_pct
FROM user_behavior_features;

-- 表 11：全平台高意向未购买用户 Top 1000
SELECT
    user_id,
    pv_count,
    fav_count,
    cart_count,
    buy_count,
    active_days,
    total_event_count,
    FROM_UNIXTIME(first_event_timestamp) AS first_event_time,
    FROM_UNIXTIME(last_event_timestamp) AS last_event_time
FROM user_behavior_features
WHERE cart_count >= 2
  AND buy_count = 0
ORDER BY cart_count DESC,
         fav_count DESC,
         pv_count DESC
LIMIT 1000;
