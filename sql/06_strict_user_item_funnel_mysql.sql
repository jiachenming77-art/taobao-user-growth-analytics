-- 第 6 课：用户 × 商品严格顺序漏斗（MySQL 8+）
-- 练习表：user_behavior_sample。样本结果只用于学习 SQL，不能当作全量业务结论。
-- 一行原始数据代表一次用户—商品行为事件。

USE taobao_user_growth;

WITH first_view AS (
    SELECT
        user_id,
        item_id,
        MIN(event_timestamp) AS first_view_timestamp
    FROM user_behavior_sample
    WHERE behavior_type = 'pv'
    GROUP BY user_id, item_id
),
first_intent_after_view AS (
    SELECT
        view_pair.user_id,
        view_pair.item_id,
        MIN(event.event_timestamp) AS first_intent_timestamp
    FROM first_view AS view_pair
    INNER JOIN user_behavior_sample AS event
        ON event.user_id = view_pair.user_id
       AND event.item_id = view_pair.item_id
       AND event.behavior_type IN ('fav', 'cart')
       AND event.event_timestamp >= view_pair.first_view_timestamp
    GROUP BY view_pair.user_id, view_pair.item_id
),
first_buy_after_intent AS (
    SELECT
        intent_pair.user_id,
        intent_pair.item_id,
        MIN(event.event_timestamp) AS first_buy_timestamp
    FROM first_intent_after_view AS intent_pair
    INNER JOIN user_behavior_sample AS event
        ON event.user_id = intent_pair.user_id
       AND event.item_id = intent_pair.item_id
       AND event.behavior_type = 'buy'
       AND event.event_timestamp >= intent_pair.first_intent_timestamp
    GROUP BY intent_pair.user_id, intent_pair.item_id
),
stage_counts AS (
    SELECT 1 AS stage_order, '01_viewed_item' AS stage, COUNT(*) AS pair_count
    FROM first_view

    UNION ALL

    SELECT 2, '02_intent_after_view', COUNT(*)
    FROM first_intent_after_view

    UNION ALL

    SELECT 3, '03_buy_after_intent', COUNT(*)
    FROM first_buy_after_intent
),
rates AS (
    SELECT
        stage_order,
        stage,
        pair_count,
        MAX(pair_count) OVER () AS viewed_pair_count,
        LAG(pair_count) OVER (ORDER BY stage_order) AS previous_pair_count
    FROM stage_counts
)
SELECT
    stage,
    pair_count,
    ROUND(pair_count * 100.0 / NULLIF(viewed_pair_count, 0), 4)
        AS pct_of_view_pairs,
    CASE
        WHEN previous_pair_count IS NULL THEN 100.0000
        ELSE ROUND(pair_count * 100.0 / NULLIF(previous_pair_count, 0), 4)
    END AS step_conversion_pct,
    CASE
        WHEN previous_pair_count IS NULL THEN 0.0000
        ELSE ROUND(
            (previous_pair_count - pair_count) * 100.0
            / NULLIF(previous_pair_count, 0),
            4
        )
    END AS step_loss_pct
FROM rates
ORDER BY stage_order;
