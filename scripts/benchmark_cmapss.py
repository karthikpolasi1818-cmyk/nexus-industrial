import os
import json
import time
import uuid

import httpx
import numpy as np

from datetime import datetime, timezone

from nexus.config import ROOT
from nexus.data import load_cmapss, SIGNALS


def main():

    df = load_cmapss(
        ROOT / "data/cmapss/test_FD001.txt"
    )

    units = df.unit.unique()[:3]

    df = df[
        df.unit.isin(units) &
        (df.cycle <= 10)
    ]

    run_id = uuid.uuid4().hex[:8]

    latencies = []
    rejected = 0

    with httpx.Client(
        base_url="http://localhost:8000",
        timeout=60
    ) as client:

        login = client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": os.environ["NEXUS_ADMIN_PASSWORD"]
            }
        )

        login.raise_for_status()

        client.headers["Authorization"] = (
            "Bearer " + login.json()["access_token"]
        )

        start = time.perf_counter()

        for _, row in df.iterrows():

            eid = f"cmapss-benchmark-{run_id}-{int(row.unit)}"

            event = {
                "event_id": f"{eid}:{int(row.cycle)}",
                "equipment_id": eid,
                "source": "cmapss",
                "cycle": int(row.cycle),
                "observed_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "signals": {
                    sensor: float(row[sensor])
                    for sensor in SIGNALS
                }
            }

            before = time.perf_counter()

            try:

                response = client.post(
                    "/api/v1/telemetry",
                    json=event
                )

                response.raise_for_status()

                if response.json().get("status") == "accepted":
                    latencies.append(
                        time.perf_counter() - before
                    )
                else:
                    rejected += 1

            except httpx.HTTPError as exc:

                rejected += 1
                print("Request failed:", exc)

        elapsed = time.perf_counter() - start

    result = {
        "benchmark": "Serial C-MAPSS telemetry ingestion",
        "requests": len(df),
        "successful": len(latencies),
        "rejected": rejected,
        "elapsed_seconds": round(elapsed, 3),
        "events_per_second": round(
            len(latencies) / elapsed, 3
        ),
        "average_latency_ms": round(
            float(np.mean(latencies)) * 1000, 2
        ) if latencies else None,
        "p95_latency_ms": round(
            float(np.quantile(latencies, 0.95)) * 1000, 2
        ) if latencies else None
    }

    folder = ROOT / "docs/evaluations"
    folder.mkdir(parents=True, exist_ok=True)

    (folder / "benchmark-cmapss.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
