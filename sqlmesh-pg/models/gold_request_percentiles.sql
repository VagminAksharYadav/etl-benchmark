MODEL (
    name gold.request_percentiles,
    kind FULL
);

SELECT
    request_name,
    response_status,
    COUNT(*) AS total_requests,
    ROUND(AVG(process_time_ms)::NUMERIC, 2) AS avg_ms,
    ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p50_ms,
    ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p95_ms,
    ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY process_time_ms)::NUMERIC, 2) AS p99_ms,
    MIN(process_time_ms) AS min_ms,
    MAX(process_time_ms) AS max_ms
FROM silver.requests
GROUP BY request_name, response_status
