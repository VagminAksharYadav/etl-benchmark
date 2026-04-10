MODEL (
    name silver.requests,
    kind FULL,
    grain request_id
);

SELECT
    request_id,
    module,
    request_name,
    toUInt16OrZero(response_status) AS response_status,
    toFloat64OrZero(process_time_in_ms) AS process_time_ms,
    parseDateTimeBestEffort(start_time) AS start_time,
    parseDateTimeBestEffort(end_time) AS end_time,
    zone_id,
    parseDateTimeBestEffort(created_at) AS created_at
FROM bronze.raw_requests
WHERE process_time_in_ms != ''
