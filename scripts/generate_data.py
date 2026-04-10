"""Generate synthetic API request log data (~200K rows) for the ETL benchmark."""

import csv
import os
import random
import uuid
from datetime import datetime, timedelta, timezone

OUTPUT = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_requests.csv")
ROW_COUNT = 199_863

ENDPOINTS = [
    ("/api/orders", 0.35),
    ("/api/inventory/status", 0.18),
    ("/api/shipments/track", 0.12),
    ("/api/payments/process", 0.08),
    ("/api/users/profile", 0.07),
    ("/api/notifications/send", 0.06),
    ("/api/products/search", 0.05),
    ("/api/auth/login", 0.04),
    ("/api/webhooks/dispatch", 0.03),
    ("/api/reports/generate", 0.02),
]

STATUS_WEIGHTS = {
    "200": 0.82,
    "201": 0.05,
    "400": 0.08,
    "500": 0.03,
    "404": 0.02,
}

# Latency profiles per endpoint (mean_ms, stddev_ms)
LATENCY_PROFILES = {
    "/api/orders": (320, 450),
    "/api/inventory/status": (180, 280),
    "/api/shipments/track": (250, 350),
    "/api/payments/process": (450, 600),
    "/api/notifications/send": (120, 200),
    "/api/users/profile": (90, 150),
    "/api/products/search": (200, 300),
    "/api/auth/login": (60, 100),
    "/api/webhooks/dispatch": (350, 500),
    "/api/reports/generate": (800, 1200),
}

ZONES = ["zone-a", "zone-b", "zone-c", "zone-d"]
USERS = ["svc-api", "svc-worker", "svc-scheduler"]

COLUMNS = [
    "request_id", "module", "request_name", "response_status",
    "process_time_in_ms", "start_time", "end_time", "response",
    "created_by", "updated_by", "created_at", "updated_at", "zone_id",
]


def generate():
    random.seed(42)

    endpoints = [e[0] for e in ENDPOINTS]
    endpoint_weights = [e[1] for e in ENDPOINTS]
    statuses = list(STATUS_WEIGHTS.keys())
    status_weights = list(STATUS_WEIGHTS.values())

    base_time = datetime(2026, 1, 14, 13, 49, 0, tzinfo=timezone.utc)
    span_seconds = 26 * 3600

    rows = []
    for _ in range(ROW_COUNT):
        endpoint = random.choices(endpoints, weights=endpoint_weights, k=1)[0]
        status = random.choices(statuses, weights=status_weights, k=1)[0]

        mean, std = LATENCY_PROFILES[endpoint]
        # Error responses tend to be slower
        if status in ("400", "500"):
            mean *= 1.8
            std *= 2.0
        latency = max(1, random.gauss(mean, std))

        offset = random.uniform(0, span_seconds)
        start = base_time + timedelta(seconds=offset)
        end = start + timedelta(milliseconds=latency)

        rid = str(uuid.uuid4())
        zone = random.choice(ZONES)
        user = random.choice(USERS)
        created_at = start.isoformat()

        response_body = f'{{"status":"{status}","endpoint":"{endpoint}"}}'

        rows.append([
            rid,
            "api-gateway",
            endpoint,
            status,
            f"{latency:.2f}",
            start.isoformat(),
            end.isoformat(),
            response_body,
            user,
            user,
            created_at,
            created_at,
            zone,
        ])

    rows.sort(key=lambda r: r[5])

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows -> {OUTPUT}")


if __name__ == "__main__":
    generate()
