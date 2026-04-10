MODEL (
    name gold.hourly_latency,
    kind FULL
);

SELECT
    toStartOfHour(start_time) AS hour,
    request_name,
    count() AS total_requests,
    round(avg(process_time_ms), 2) AS avg_ms,
    round(quantile(0.50)(process_time_ms), 2) AS p50_ms,
    round(quantile(0.95)(process_time_ms), 2) AS p95_ms,
    round(quantile(0.99)(process_time_ms), 2) AS p99_ms
FROM silver.requests
GROUP BY toStartOfHour(start_time), request_name
