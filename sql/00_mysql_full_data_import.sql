-- 00_mysql_full_data_import.sql
-- Import the complete Taobao UserBehavior.csv into MySQL 8.0.
-- Source grain: one user-item behavior event at one Unix timestamp.
-- Run this import once on a new database. The raw CSV has no header row.

SET GLOBAL local_infile = 1;

CREATE DATABASE IF NOT EXISTS taobao_user_growth
    DEFAULT CHARACTER SET utf8mb4;

USE taobao_user_growth;

CREATE TABLE user_behavior (
    user_id BIGINT NOT NULL,
    item_id BIGINT NOT NULL,
    category_id BIGINT NOT NULL,
    behavior_type VARCHAR(10) NOT NULL,
    event_timestamp BIGINT NOT NULL
) ENGINE = InnoDB;

LOAD DATA LOCAL INFILE
    'D:/Onedirve/OneDrive - mail.nankai.edu.cn/桌面/taobao-user-growth-analytics/data/raw/UserBehavior.csv'
INTO TABLE user_behavior
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
LINES TERMINATED BY '\n'
(user_id, item_id, category_id, behavior_type, event_timestamp);

SHOW WARNINGS LIMIT 20;

SELECT COUNT(*) AS imported_row_count
FROM user_behavior;

SELECT
    user_id,
    item_id,
    category_id,
    behavior_type,
    event_timestamp
FROM user_behavior
LIMIT 10;
