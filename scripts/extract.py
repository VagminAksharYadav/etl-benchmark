"""
1. Load CSV into source PostgreSQL (Python csv module handles messy JSON fields)
2. Extract from source PG into both analytics targets (Bronze layer)
"""

import csv
import os
import time
import sys
import psycopg2
from psycopg2.extras import execute_values
import clickhouse_connect

ROOT = os.path.join(os.path.dirname(__file__), "..")
CSV_PATH = os.path.join(ROOT, "data", "synthetic_requests.csv")


def wait_for_db(host, port, dbname, user, password, label, max_retries=30):
    """Wait for a PostgreSQL database to be ready."""
    for i in range(max_retries):
        try:
            conn = psycopg2.connect(
                host=host, port=port, dbname=dbname, user=user, password=password
            )
            conn.close()
            return True
        except Exception:
            pass
        print(f"  Waiting for {label}... ({i+1}/{max_retries})")
        time.sleep(2)
    print(f"ERROR: {label} not ready")
    sys.exit(1)


def load_csv_to_source():
    """Read CSV with Python csv module and load into source PG."""
    # Read CSV
    with open(CSV_PATH, "r") as f:
        reader = csv.reader(f)
        columns = next(reader)
        expected = len(columns)
        rows = [tuple(row) for row in reader if len(row) == expected]

    # Load into source PG
    conn = psycopg2.connect(
        host="localhost", port=5501,
        dbname="source", user="source_user", password="source_pass"
    )
    with conn.cursor() as cur:
        cur.execute("TRUNCATE requests")
        cols = ",".join(columns)
        execute_values(
            cur,
            f"INSERT INTO requests ({cols}) VALUES %s",
            rows,
            page_size=5000,
        )
    conn.commit()
    conn.close()
    return len(rows), columns


def extract_from_source():
    """Read all rows from source PG."""
    conn = psycopg2.connect(
        host="localhost", port=5501,
        dbname="source", user="source_user", password="source_pass"
    )
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM requests")
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
    conn.close()
    return rows, columns


def load_to_postgres(rows, columns):
    """Load rows into analytics PostgreSQL bronze table."""
    conn = psycopg2.connect(
        host="localhost", port=5502,
        dbname="analytics", user="analytics_user", password="analytics_pass"
    )
    with conn.cursor() as cur:
        cur.execute("TRUNCATE bronze.raw_requests")
        cols = ",".join(columns)
        execute_values(
            cur,
            f"INSERT INTO bronze.raw_requests ({cols}) VALUES %s",
            rows,
            page_size=5000,
        )
    conn.commit()
    conn.close()


def load_to_clickhouse(rows, columns):
    """Load rows into ClickHouse bronze table."""
    client = clickhouse_connect.get_client(
        host="localhost", port=8123,
        username="default", password="clickhouse_pass"
    )
    client.command("TRUNCATE TABLE bronze.raw_requests")
    client.insert(
        "raw_requests",
        data=[list(r) for r in rows],
        column_names=columns,
        database="bronze",
    )
    client.close()


if __name__ == "__main__":
    print("=" * 60)
    print("Bronze Layer Extraction")
    print("=" * 60)

    # Step 1: Wait for databases
    print("\n1. Waiting for databases...")
    wait_for_db("localhost", 5501, "source", "source_user", "source_pass", "Source PG")
    wait_for_db("localhost", 5502, "analytics", "analytics_user", "analytics_pass", "Analytics PG")
    print("   All databases ready")

    # Step 2: Load CSV into source PG
    print("\n2. Loading CSV into source PostgreSQL...")
    start = time.time()
    row_count, columns = load_csv_to_source()
    csv_load_time = time.time() - start
    print(f"   Loaded {row_count} rows in {csv_load_time:.2f}s")

    # Step 3: Extract from source PG
    print("\n3. Extracting from source PostgreSQL...")
    start = time.time()
    rows, columns = extract_from_source()
    extract_time = time.time() - start
    print(f"   Extracted {len(rows)} rows in {extract_time:.2f}s")

    # Step 4: Load to Analytics PostgreSQL
    print("\n4. Loading into Analytics PostgreSQL (bronze)...")
    start = time.time()
    load_to_postgres(rows, columns)
    pg_load_time = time.time() - start
    print(f"   Loaded in {pg_load_time:.2f}s")

    # Step 5: Load to ClickHouse
    print("\n5. Loading into ClickHouse (bronze)...")
    start = time.time()
    load_to_clickhouse(rows, columns)
    ch_load_time = time.time() - start
    print(f"   Loaded in {ch_load_time:.2f}s")

    print("\n" + "=" * 60)
    print("Extraction complete!")
    print(f"  CSV → Source PG:        {csv_load_time:.2f}s")
    print(f"  Source PG → PG Bronze:  {pg_load_time:.2f}s")
    print(f"  Source PG → CH Bronze:  {ch_load_time:.2f}s")
    print("=" * 60)
