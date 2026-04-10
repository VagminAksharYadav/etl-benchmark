MODEL (
    name silver.requests,
    kind FULL,
    grain request_id
);

SELECT
    request_id,
    module,
    request_name,
    CAST(response_status AS INTEGER) AS response_status,
    CAST(process_time_in_ms AS DOUBLE PRECISION) AS process_time_ms,
    CAST(start_time AS TIMESTAMPTZ) AS start_time,
    CAST(end_time AS TIMESTAMPTZ) AS end_time,
    zone_id,
    CAST(created_at AS TIMESTAMPTZ) AS created_at
FROM bronze.raw_requests
WHERE process_time_in_ms IS NOT NULL
    AND TRIM(process_time_in_ms) != ''
