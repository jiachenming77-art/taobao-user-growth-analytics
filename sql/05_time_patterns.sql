-- Daily and hourly behavior patterns, using the same nine-calendar-day China-time window.
WITH clean_events AS (
    SELECT
        user_id,
        behavior_type,
        CAST(to_timestamp(event_ts) AS DATE) AS event_date,
        EXTRACT(hour FROM to_timestamp(event_ts)) AS event_hour
    FROM read_csv(
        'data/raw/UserBehavior.csv', header = false,
        columns = {
            'user_id': 'BIGINT', 'item_id': 'BIGINT', 'category_id': 'BIGINT',
            'behavior_type': 'VARCHAR', 'event_ts': 'BIGINT'
        }
    )
    WHERE event_ts BETWEEN 1511539200 AND 1512316799
      AND behavior_type IN ('pv', 'fav', 'cart', 'buy')
)
SELECT
    event_hour,
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_id) AS active_users,
    SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) AS buy_events,
    ROUND(SUM(CASE WHEN behavior_type = 'buy' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 4) AS buy_event_share_pct
FROM clean_events
GROUP BY event_hour
ORDER BY event_hour;
