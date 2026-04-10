# ETL Benchmark: PostgreSQL vs ClickHouse

Benchmarks PostgreSQL (OLTP) against ClickHouse (OLAP) for analytics transformations using a medallion architecture (Bronze -> Silver -> Gold) with SQLMesh.

## Project Structure

```
etl-benchmark/
├── scripts/
│   ├── generate_data.py      # Generates ~200K synthetic API request logs
│   ├── extract.py             # Loads data into all databases (Bronze layer)
│   └── benchmark.py           # Runs SQLMesh transforms + query comparison
├── sqlmesh-pg/                # SQLMesh models for PostgreSQL
├── sqlmesh-ch/                # SQLMesh models for ClickHouse
├── init/                      # Database init scripts
│   ├── source-pg/
│   ├── analytics-pg/
│   └── clickhouse/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Prerequisites

- Docker & Docker Compose
- Python 3.10+

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
# 1. Start databases
docker compose up -d

# 2. Generate synthetic data (~200K rows)
python scripts/generate_data.py

# 3. Load data into all databases (Bronze layer)
python scripts/extract.py

# 4. Run benchmark (SQLMesh transforms + query comparison)
python scripts/benchmark.py
```

## Teardown

```bash
docker compose down
```
