-- 01_data_quality.sql
-- DuckDB SQL template for profiling the raw Taobao UserBehavior CSV.
-- Raw file has no header. Column order:
-- user_id, item_id, category_id, behavior_type, timestamp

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

-- Row count and entity coverage
SELECT
    COUNT(*) AS row_count,
    COUNT(DISTINCT user_id) AS user_count,
    COUNT(DISTINCT item_id) AS item_count,
    COUNT(DISTINCT category_id) AS category_count
FROM raw_user_behavior;

-- Behavior value distribution
SELECT
    behavior_type,
    COUNT(*) AS event_count,
    COUNT(*) * 1.0 / SUM(COUNT(*)) OVER () AS event_share
FROM raw_user_behavior
GROUP BY behavior_type
ORDER BY event_count DESC;

-- Timestamp range
SELECT
    MIN(to_timestamp(event_ts)) AS min_event_time,
    MAX(to_timestamp(event_ts)) AS max_event_time
FROM raw_user_behavior;

-- Exact duplicate check
SELECT
    COUNT(*) AS duplicate_rows
FROM (
    SELECT user_id, item_id, category_id, behavior_type, event_ts, COUNT(*) AS n
    FROM raw_user_behavior
    GROUP BY 1, 2, 3, 4, 5
    HAVING COUNT(*) > 1
);
