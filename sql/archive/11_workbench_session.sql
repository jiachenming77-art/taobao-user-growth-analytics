USE taobao_user_growth;

SET time_zone = '+08:00';

SELECT
    COUNT(*) AS event_row_count,
    MIN(event_timestamp) AS min_event_timestamp,
    MAX(event_timestamp) AS max_event_timestamp,
    FROM_UNIXTIME(MIN(event_timestamp)) AS min_event_time,
    FROM_UNIXTIME(MAX(event_timestamp)) AS max_event_time
FROM user_behavior;


USE taobao_user_growth;

SELECT
    COUNT(*) AS total_rows,

    SUM(
        CASE
            WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
            THEN 1 ELSE 0
        END
    ) AS project_window_rows,

    SUM(
        CASE
            WHEN event_timestamp NOT BETWEEN 1511539200 AND 1512316799
            THEN 1 ELSE 0
        END
    ) AS outside_window_rows,

    ROUND(
        SUM(
            CASE
                WHEN event_timestamp NOT BETWEEN 1511539200 AND 1512316799
                THEN 1 ELSE 0
            END
        ) * 100.0 / COUNT(*),
        6
    ) AS outside_window_pct,

    FROM_UNIXTIME(
        MIN(
            CASE
                WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
                THEN event_timestamp
            END
        )
    ) AS project_start_time,

    FROM_UNIXTIME(
        MAX(
            CASE
                WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
                THEN event_timestamp
            END
        )
    ) AS project_end_time

FROM user_behavior;


USE taobao_user_growth;

SELECT
    COUNT(*) AS total_rows,

    SUM(
        CASE
            WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
            THEN 1 ELSE 0
        END
    ) AS project_window_rows,

    SUM(
        CASE
            WHEN event_timestamp NOT BETWEEN 1511539200 AND 1512316799
            THEN 1 ELSE 0
        END
    ) AS outside_window_rows,

    ROUND(
        SUM(
            CASE
                WHEN event_timestamp NOT BETWEEN 1511539200 AND 1512316799
                THEN 1 ELSE 0
            END
        ) * 100.0 / COUNT(*),
        6
    ) AS outside_window_pct,

    FROM_UNIXTIME(
        MIN(
            CASE
                WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
                THEN event_timestamp
            END
        )
    ) AS project_start_time,

    FROM_UNIXTIME(
        MAX(
            CASE
                WHEN event_timestamp BETWEEN 1511539200 AND 1512316799
                THEN event_timestamp
            END
        )
    ) AS project_end_time

FROM user_behavior;



USE taobao_user_growth;

CREATE OR REPLACE VIEW clean_user_behavior AS
SELECT
    user_id,
    item_id,
    category_id,
    behavior_type,
    event_timestamp
FROM user_behavior
WHERE event_timestamp BETWEEN 1511539200 AND 1512316799;

SELECT
    behavior_type,
    COUNT(*) AS event_count,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        4
    ) AS event_share_pct
FROM clean_user_behavior
GROUP BY behavior_type
ORDER BY event_count DESC;


USE taobao_user_growth;

WITH user_flags AS (
    SELECT
        user_id,
        MAX(
            CASE WHEN behavior_type = 'pv'
                 THEN 1 ELSE 0 END
        ) AS has_pv,
        MAX(
            CASE WHEN behavior_type = 'fav'
                 THEN 1 ELSE 0 END
        ) AS has_fav,
        MAX(
            CASE WHEN behavior_type = 'cart'
                 THEN 1 ELSE 0 END
        ) AS has_cart,
        MAX(
            CASE WHEN behavior_type = 'buy'
                 THEN 1 ELSE 0 END
        ) AS has_buy
    FROM clean_user_behavior
    GROUP BY user_id
)

SELECT
    COUNT(*) AS active_users,

    SUM(has_pv) AS view_users,
    ROUND(SUM(has_pv) * 100.0 / COUNT(*), 4)
        AS view_user_penetration_pct,

    SUM(has_fav) AS favorite_users,
    ROUND(SUM(has_fav) * 100.0 / COUNT(*), 4)
        AS favorite_user_penetration_pct,

    SUM(has_cart) AS cart_users,
    ROUND(SUM(has_cart) * 100.0 / COUNT(*), 4)
        AS cart_user_penetration_pct,

    SUM(has_buy) AS buyer_users,
    ROUND(SUM(has_buy) * 100.0 / COUNT(*), 4)
        AS buyer_user_penetration_pct

FROM user_flags;



USE taobao_user_growth;

SET time_zone = '+08:00';

CREATE TABLE user_behavior_features AS
SELECT
    user_id,

    COUNT(*) AS total_event_count,

    SUM(
        CASE WHEN behavior_type = 'pv'
             THEN 1 ELSE 0 END
    ) AS pv_count,

    SUM(
        CASE WHEN behavior_type = 'fav'
             THEN 1 ELSE 0 END
    ) AS fav_count,

    SUM(
        CASE WHEN behavior_type = 'cart'
             THEN 1 ELSE 0 END
    ) AS cart_count,

    SUM(
        CASE WHEN behavior_type = 'buy'
             THEN 1 ELSE 0 END
    ) AS buy_count,

    COUNT(
        DISTINCT DATE(FROM_UNIXTIME(event_timestamp))
    ) AS active_days,

    MIN(event_timestamp) AS first_event_timestamp,
    MAX(event_timestamp) AS last_event_timestamp

FROM clean_user_behavior
GROUP BY user_id;

ALTER TABLE user_behavior_features
ADD PRIMARY KEY (user_id);



WITH funnel_counts AS (
    SELECT
        SUM(
            CASE WHEN pv_count > 0
                 THEN 1 ELSE 0 END
        ) AS viewed_users,

        SUM(
            CASE
                WHEN pv_count > 0
                 AND (fav_count > 0 OR cart_count > 0)
                THEN 1 ELSE 0
            END
        ) AS view_and_intent_users,

        SUM(
            CASE
                WHEN pv_count > 0
                 AND (fav_count > 0 OR cart_count > 0)
                 AND buy_count > 0
                THEN 1 ELSE 0
            END
        ) AS complete_coverage_users

    FROM user_behavior_features
)

SELECT
    viewed_users,
    view_and_intent_users,
    complete_coverage_users,

    ROUND(
        view_and_intent_users * 100.0
        / NULLIF(viewed_users, 0),
        4
    ) AS view_to_intent_rate_pct,

    ROUND(
        complete_coverage_users * 100.0
        / NULLIF(view_and_intent_users, 0),
        4
    ) AS intent_to_buy_rate_pct,

    ROUND(
        complete_coverage_users * 100.0
        / NULLIF(viewed_users, 0),
        4
    ) AS view_to_buy_rate_pct,

    viewed_users - view_and_intent_users
        AS view_to_intent_lost_users,

    view_and_intent_users - complete_coverage_users
        AS intent_to_buy_lost_users

FROM funnel_counts;


USE taobao_user_growth;

SET time_zone = '+08:00';

SELECT
    DATE(FROM_UNIXTIME(event_timestamp)) AS event_date,

    COUNT(*) AS total_events,

    COUNT(DISTINCT user_id) AS active_users,

    SUM(
        CASE WHEN behavior_type = 'buy'
             THEN 1 ELSE 0 END
    ) AS buy_events,

    COUNT(
        DISTINCT CASE
            WHEN behavior_type = 'buy'
            THEN user_id
        END
    ) AS buyer_users,

    ROUND(
        SUM(
            CASE WHEN behavior_type = 'buy'
                 THEN 1 ELSE 0 END
        ) * 100.0 / COUNT(*),
        4
    ) AS buy_event_share_pct,

    ROUND(
        COUNT(
            DISTINCT CASE
                WHEN behavior_type = 'buy'
                THEN user_id
            END
        ) * 100.0
        / COUNT(DISTINCT user_id),
        4
    ) AS buyer_user_penetration_pct

FROM clean_user_behavior

GROUP BY
    DATE(FROM_UNIXTIME(event_timestamp))

ORDER BY event_date;


USE taobao_user_growth;

SET time_zone = '+08:00';

SELECT
    HOUR(FROM_UNIXTIME(event_timestamp)) AS event_hour,

    COUNT(*) AS total_events,

    COUNT(DISTINCT user_id) AS active_users,

    SUM(
        CASE WHEN behavior_type = 'buy'
             THEN 1 ELSE 0 END
    ) AS buy_events,

    COUNT(
        DISTINCT CASE
            WHEN behavior_type = 'buy'
            THEN user_id
        END
    ) AS buyer_users,

    ROUND(
        SUM(
            CASE WHEN behavior_type = 'buy'
                 THEN 1 ELSE 0 END
        ) * 100.0 / COUNT(*),
        4
    ) AS buy_event_share_pct,

    ROUND(
        COUNT(
            DISTINCT CASE
                WHEN behavior_type = 'buy'
                THEN user_id
            END
        ) * 100.0
        / COUNT(DISTINCT user_id),
        4
    ) AS buyer_user_penetration_pct

FROM clean_user_behavior

GROUP BY
    HOUR(FROM_UNIXTIME(event_timestamp))

ORDER BY event_hour;

USE taobao_user_growth;

CREATE OR REPLACE VIEW user_segments AS
SELECT
    user_id,
    total_event_count,
    pv_count,
    fav_count,
    cart_count,
    buy_count,
    active_days,
    first_event_timestamp,
    last_event_timestamp,

    CASE
        WHEN buy_count > 0
            THEN '01_buyer'

        WHEN buy_count = 0
             AND cart_count >= 2
            THEN '02_high_intent_no_buy'

        WHEN buy_count = 0
             AND (fav_count > 0 OR cart_count > 0)
            THEN '03_hesitant_no_buy'

        ELSE '04_browse_only'
    END AS user_segment

FROM user_behavior_features;


SELECT
    user_segment,

    COUNT(*) AS user_count,

    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        4
    ) AS user_share_pct,

    ROUND(AVG(pv_count), 2) AS avg_pv_count,
    ROUND(AVG(fav_count), 2) AS avg_fav_count,
    ROUND(AVG(cart_count), 2) AS avg_cart_count,
    ROUND(AVG(buy_count), 2) AS avg_buy_count,
    ROUND(AVG(active_days), 2) AS avg_active_days

FROM user_segments

GROUP BY user_segment

ORDER BY user_segment;







SELECT
    category_id,
    engaged_users,
    viewed_users,
    intent_or_buy_users,
    buyer_users,
    cart_no_buy_users,
    high_intent_no_buy_users,

    ROUND(
        buyer_users * 100.0
        / NULLIF(intent_or_buy_users, 0),
        4
    ) AS buyer_coverage_pct,

    ROUND(
        high_intent_no_buy_users * 100.0
        / NULLIF(intent_or_buy_users, 0),
        4
    ) AS high_intent_no_buy_share_pct,

    avg_pv_per_engaged_user,
    avg_unique_items_per_engaged_user

FROM category_opportunity_summary

WHERE intent_or_buy_users >= 100
  AND high_intent_no_buy_users > 0

ORDER BY
    high_intent_no_buy_users DESC,
    high_intent_no_buy_share_pct DESC

LIMIT 20;






USE taobao_user_growth;

SET time_zone = '+08:00';

WITH top_category AS (
    SELECT
        category_id
    FROM category_opportunity_summary
    WHERE intent_or_buy_users >= 100
      AND high_intent_no_buy_users > 0
    ORDER BY
        high_intent_no_buy_users DESC,
        high_intent_no_buy_users * 1.0
            / NULLIF(intent_or_buy_users, 0) DESC
    LIMIT 1
),

candidate_features AS (
    SELECT
        event.user_id,
        event.category_id,

        SUM(
            CASE WHEN event.behavior_type = 'pv'
                 THEN 1 ELSE 0 END
        ) AS pv_count,

        SUM(
            CASE WHEN event.behavior_type = 'fav'
                 THEN 1 ELSE 0 END
        ) AS fav_count,

        SUM(
            CASE WHEN event.behavior_type = 'cart'
                 THEN 1 ELSE 0 END
        ) AS cart_count,

        SUM(
            CASE WHEN event.behavior_type = 'buy'
                 THEN 1 ELSE 0 END
        ) AS buy_count,

        COUNT(DISTINCT event.item_id)
            AS unique_item_count,

        MAX(event.event_timestamp)
            AS last_event_timestamp

    FROM clean_user_behavior AS event

    INNER JOIN top_category
        ON event.category_id = top_category.category_id

    GROUP BY
        event.user_id,
        event.category_id
)

SELECT
    user_id,
    category_id,
    pv_count,
    fav_count,
    cart_count,
    buy_count,
    unique_item_count,
    FROM_UNIXTIME(last_event_timestamp)
        AS last_event_time

FROM candidate_features

WHERE cart_count >= 2
  AND buy_count = 0

ORDER BY
    cart_count DESC,
    fav_count DESC,
    pv_count DESC,
    last_event_timestamp DESC

LIMIT 1000;



USE taobao_user_growth;

WITH core_metrics AS (
    SELECT
        COUNT(*) AS active_users,

        SUM(
            CASE WHEN pv_count > 0
                 THEN 1 ELSE 0 END
        ) AS viewed_users,

        SUM(
            CASE
                WHEN fav_count > 0 OR cart_count > 0
                THEN 1 ELSE 0
            END
        ) AS intent_users,

        SUM(
            CASE WHEN cart_count > 0
                 THEN 1 ELSE 0 END
        ) AS cart_users,

        SUM(
            CASE WHEN buy_count > 0
                 THEN 1 ELSE 0 END
        ) AS buyer_users,

        SUM(
            CASE
                WHEN (fav_count > 0 OR cart_count > 0)
                 AND buy_count > 0
                THEN 1 ELSE 0
            END
        ) AS intent_and_buyer_users,

        SUM(
            CASE
                WHEN (fav_count > 0 OR cart_count > 0)
                 AND buy_count = 0
                THEN 1 ELSE 0
            END
        ) AS intent_no_buy_users,

        SUM(
            CASE
                WHEN cart_count >= 2
                 AND buy_count = 0
                THEN 1 ELSE 0
            END
        ) AS repeat_cart_no_buy_users

    FROM user_behavior_features
)

SELECT
    active_users,
    viewed_users,
    intent_users,
    cart_users,
    buyer_users,
    intent_and_buyer_users,
    intent_no_buy_users,
    repeat_cart_no_buy_users,

    ROUND(
        buyer_users * 100.0
        / NULLIF(active_users, 0),
        4
    ) AS buyer_user_coverage_pct,

    ROUND(
        intent_and_buyer_users * 100.0
        / NULLIF(intent_users, 0),
        4
    ) AS intent_user_buy_coverage_pct,

    ROUND(
        intent_no_buy_users * 100.0
        / NULLIF(intent_users, 0),
        4
    ) AS intent_no_buy_share_pct,

    ROUND(
        repeat_cart_no_buy_users * 100.0
        / NULLIF(intent_no_buy_users, 0),
        4
    ) AS repeat_cart_share_of_intent_no_buy_pct

FROM core_metrics;






USE taobao_user_growth;

SET time_zone = '+08:00';

SELECT
    user_id,
    pv_count,
    fav_count,
    cart_count,
    buy_count,
    active_days,
    total_event_count,

    FROM_UNIXTIME(first_event_timestamp)
        AS first_event_time,

    FROM_UNIXTIME(last_event_timestamp)
        AS last_event_time

FROM user_behavior_features

WHERE cart_count >= 2
  AND buy_count = 0

ORDER BY
    cart_count DESC,
    fav_count DESC,
    pv_count DESC,
    active_days DESC

LIMIT 1000;