MODEL (
    name gold.request_percentiles,
    kind FULL
);

SELECT
    request_name,
    response_status,
    count() AS total_requests,
    round(avg(process_time_ms), 2) AS avg_ms,
    round(quantile(0.50)(process_time_ms), 2) AS p50_ms,
    round(quantile(0.95)(process_time_ms), 2) AS p95_ms,
    round(quantile(0.99)(process_time_ms), 2) AS p99_ms,
    min(process_time_ms) AS min_ms,
    max(process_time_ms) AS max_ms
FROM silver.requests
GROUP BY request_name, response_status
