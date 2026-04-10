CREATE DATABASE IF NOT EXISTS bronze;

CREATE TABLE IF NOT EXISTS bronze.raw_requests (
    request_id String,
    module String,
    request_name String,
    response_status String,
    process_time_in_ms String,
    start_time String,
    end_time String,
    response String,
    created_by String,
    updated_by String,
    created_at String,
    updated_at String,
    zone_id String
) ENGINE = MergeTree()
ORDER BY tuple();
