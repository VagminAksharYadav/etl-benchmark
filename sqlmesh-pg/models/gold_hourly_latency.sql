MODEL (
    name gold.hourly_latency,
    kind FULL
);

SELECT
    DATE_TRUNC('hour', start_time) AS hour,
    request_name,
    COUNT(*) AS total_requests,
    ROUND(AVG(process_time_ms)::NUMERIC, 2) AS avg_ms,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p50_ms,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p95_ms,
    ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p99_ms
FROM silver.requests
GROUP BY DATE_TRUNC('hour', start_time), request_name
