"""
Benchmark: PostgreSQL vs ClickHouse for analytics transformations.
Compares SQLMesh transformation time and direct query performance.
"""

import os
import subprocess
import sys
import time
import psycopg2
import clickhouse_connect

SQLMESH = os.path.join(os.path.dirname(sys.executable), "sqlmesh")


def run_sqlmesh(project_path, label):
    """Run SQLMesh plan --auto-apply and return execution time."""
    print(f"\n--- SQLMesh: {label} ---")

    start = time.time()
    result = subprocess.run(
        [SQLMESH, "-p", project_path, "plan", "--auto-apply"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    elapsed = time.time() - start

    if result.returncode != 0:
        print(f"  FAILED (exit {result.returncode})")
        print(f"  stdout: {result.stdout[-500:]}")
        print(f"  stderr: {result.stderr[-500:]}")
    else:
        print(f"  Completed in {elapsed:.2f}s")

    return elapsed


def query_pg(query):
    """Execute a query on analytics PostgreSQL and return (time, rows)."""
    conn = psycopg2.connect(
        host="localhost", port=5502,
        dbname="analytics", user="analytics_user", password="analytics_pass",
    )
    start = time.time()
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
    elapsed = time.time() - start
    conn.close()
    return elapsed, rows, cols


def query_ch(query):
    """Execute a query on ClickHouse and return (time, rows)."""
    client = clickhouse_connect.get_client(
        host="localhost", port=8123,
        username="default", password="clickhouse_pass",
    )
    start = time.time()
    result = client.query(query)
    elapsed = time.time() - start
    client.close()
    return elapsed, result.result_rows, result.column_names


def print_table(title, rows, cols, max_rows=15):
    """Print a formatted result table."""
    print(f"\n  {title}")
    widths = [max(len(str(c)), max(len(str(r[i])) for r in rows[:max_rows]) if rows else 0) for i, c in enumerate(cols)]
    header = " | ".join(str(c).ljust(w) for c, w in zip(cols, widths))
    print(f"  {header}")
    print(f"  {'-' * len(header)}")
    for row in rows[:max_rows]:
        line = " | ".join(str(v).ljust(w) for v, w in zip(row, widths))
        print(f"  {line}")
    if len(rows) > max_rows:
        print(f"  ... and {len(rows) - max_rows} more rows")


if __name__ == "__main__":
    print("=" * 70)
    print("  ETL BENCHMARK: PostgreSQL vs ClickHouse")
    print("  ~200K API request logs | P50 / P95 / P99 latency")
    print("=" * 70)

    # ---------------------------------------------------------------
    # 1. SQLMesh transformations (Bronze -> Silver -> Gold)
    # ---------------------------------------------------------------
    print("\n\n[1] SQLMesh Transformations (Bronze -> Silver -> Gold)")
    print("=" * 70)

    root = os.path.join(os.path.dirname(__file__), "..")
    pg_sqlmesh = run_sqlmesh(os.path.join(root, "sqlmesh-pg"), "PostgreSQL")
    ch_sqlmesh = run_sqlmesh(os.path.join(root, "sqlmesh-ch"), "ClickHouse")

    # ---------------------------------------------------------------
    # 2. Direct analytical query on raw bronze data (no pre-aggregation)
    # ---------------------------------------------------------------
    print("\n\n[2] Direct P95/P99 Query on Raw Bronze Data")
    print("=" * 70)

    pg_raw_query = """
        SELECT
            request_name,
            CAST(response_status AS INTEGER) AS status,
            COUNT(*) AS total,
            ROUND(AVG(CAST(process_time_in_ms AS DOUBLE PRECISION))::NUMERIC, 2) AS avg_ms,
            ROUND(PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY CAST(process_time_in_ms AS DOUBLE PRECISION))::NUMERIC, 2) AS p95,
            ROUND(PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY CAST(process_time_in_ms AS DOUBLE PRECISION))::NUMERIC, 2) AS p99
        FROM bronze.raw_requests
        WHERE process_time_in_ms IS NOT NULL AND TRIM(process_time_in_ms) != ''
        GROUP BY request_name, response_status
        ORDER BY total DESC
    """

    ch_raw_query = """
        SELECT
            request_name,
            toUInt16OrZero(response_status) AS status,
            count() AS total,
            round(avg(toFloat64OrZero(process_time_in_ms)), 2) AS avg_ms,
            round(quantile(0.95)(toFloat64OrZero(process_time_in_ms)), 2) AS p95,
            round(quantile(0.99)(toFloat64OrZero(process_time_in_ms)), 2) AS p99
        FROM bronze.raw_requests
        WHERE process_time_in_ms != ''
        GROUP BY request_name, response_status
        ORDER BY total DESC
    """

    pg_raw_time, pg_raw_rows, pg_raw_cols = query_pg(pg_raw_query)
    ch_raw_time, ch_raw_rows, ch_raw_cols = query_ch(ch_raw_query)

    print(f"\n  PostgreSQL: {pg_raw_time:.4f}s")
    print(f"  ClickHouse: {ch_raw_time:.4f}s")

    # ---------------------------------------------------------------
    # 3. Query pre-aggregated Gold tables (the fast path)
    # ---------------------------------------------------------------
    print("\n\n[3] Query Pre-Aggregated Gold Tables")
    print("=" * 70)

    pg_gold_time, pg_gold_rows, pg_gold_cols = query_pg(
        "SELECT * FROM gold.request_percentiles ORDER BY total_requests DESC"
    )
    ch_gold_time, ch_gold_rows, ch_gold_cols = query_ch(
        "SELECT * FROM gold.request_percentiles ORDER BY total_requests DESC"
    )

    print(f"\n  PostgreSQL gold query: {pg_gold_time:.4f}s ({len(pg_gold_rows)} rows)")
    print(f"  ClickHouse gold query: {ch_gold_time:.4f}s ({len(ch_gold_rows)} rows)")

    print_table("PostgreSQL Gold - Top Endpoints", pg_gold_rows, pg_gold_cols)

    # Hourly
    pg_hourly_time, pg_hourly_rows, _ = query_pg(
        "SELECT * FROM gold.hourly_latency ORDER BY hour, request_name"
    )
    ch_hourly_time, ch_hourly_rows, _ = query_ch(
        "SELECT * FROM gold.hourly_latency ORDER BY hour, request_name"
    )

    print(f"\n  PostgreSQL hourly query: {pg_hourly_time:.4f}s ({len(pg_hourly_rows)} rows)")
    print(f"  ClickHouse hourly query: {ch_hourly_time:.4f}s ({len(ch_hourly_rows)} rows)")

    # ---------------------------------------------------------------
    # 4. Summary
    # ---------------------------------------------------------------
    print("\n\n" + "=" * 70)
    print("  SUMMARY")
    print("=" * 70)

    print(f"""
  {'Metric':<45} {'PostgreSQL':>12} {'ClickHouse':>12}
  {'-'*69}
  {'SQLMesh transform (Bronze->Silver->Gold)':<45} {pg_sqlmesh:>10.2f}s {ch_sqlmesh:>10.2f}s
  {'Direct P95/P99 on raw data':<45} {pg_raw_time:>10.4f}s {ch_raw_time:>10.4f}s
  {'Gold table read (pre-aggregated)':<45} {pg_gold_time:>10.4f}s {ch_gold_time:>10.4f}s
  {'Hourly latency read':<45} {pg_hourly_time:>10.4f}s {ch_hourly_time:>10.4f}s
    """)

    faster = "ClickHouse" if ch_sqlmesh < pg_sqlmesh else "PostgreSQL"
    ratio = max(pg_sqlmesh, ch_sqlmesh) / max(min(pg_sqlmesh, ch_sqlmesh), 0.001)
    print(f"  Winner (transform): {faster} ({ratio:.1f}x faster)")

    faster = "ClickHouse" if ch_raw_time < pg_raw_time else "PostgreSQL"
    ratio = max(pg_raw_time, ch_raw_time) / max(min(pg_raw_time, ch_raw_time), 0.0001)
    print(f"  Winner (raw query): {faster} ({ratio:.1f}x faster)")
    print()
