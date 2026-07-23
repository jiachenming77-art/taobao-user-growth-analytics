-- 第 1 课：检查全量表结构、数据规模和原始时间边界。
-- 本文件只查询数据，不创建新表，也不修改原始记录。

USE taobao_user_growth;

SET time_zone = '+08:00';

DESCRIBE user_behavior;

SELECT
    COUNT(*) AS event_row_count,
    COUNT(DISTINCT user_id) AS user_count,
    COUNT(DISTINCT item_id) AS item_count,
    COUNT(DISTINCT category_id) AS category_count,
    MIN(event_timestamp) AS min_event_timestamp,
    MAX(event_timestamp) AS max_event_timestamp,
    FROM_UNIXTIME(MIN(event_timestamp)) AS min_event_time,
    FROM_UNIXTIME(MAX(event_timestamp)) AS max_event_time
FROM user_behavior;
