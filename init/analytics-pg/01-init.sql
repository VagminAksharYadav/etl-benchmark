CREATE SCHEMA IF NOT EXISTS bronze;

CREATE TABLE bronze.raw_requests (
    request_id TEXT,
    module TEXT,
    request_name TEXT,
    response_status TEXT,
    process_time_in_ms TEXT,
    start_time TEXT,
    end_time TEXT,
    response TEXT,
    created_by TEXT,
    updated_by TEXT,
    created_at TEXT,
    updated_at TEXT,
    zone_id TEXT
);
