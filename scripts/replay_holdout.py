import os
import json
import time
import uuid
import argparse
import httpx

from datetime import datetime, timezone
from nexus.config import ROOT, ARTIFACT
from nexus.data import load_cmapss, SIGNALS
from nexus.train import split_groups


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--units", type=int, default=2)
    parser.add_argument("--delay", type=float, default=0.1)
    args = parser.parse_args()

    report = json.loads(
        ARTIFACT.with_suffix(".json").read_text()
    )

    if report["dataset"] != "cmapss":
        raise RuntimeError("Activate the C-MAPSS model first.")

    df = load_cmapss(
        ROOT / "data/cmapss/train_FD001.txt"
    )

    train_ids, validation_ids, holdout_ids = split_groups(
        df, report["seed"]
    )

    heldout = df[df["unit"].isin(holdout_ids)]

    ids = (
        heldout.groupby("unit")
        .size()
        .sort_values()
        .head(args.units)
        .index
    )

    run_id = uuid.uuid4().hex[:8]

    with httpx.Client(
        base_url="http://127.0.0.1:8000",
        timeout=60
    ) as client:

        response = client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": os.environ["NEXUS_ADMIN_PASSWORD"]
            }
        )

        response.raise_for_status()

        client.headers["Authorization"] = (
            "Bearer " + response.json()["access_token"]
        )

        for uid in ids:

            engine = heldout[
                heldout["unit"] == uid
            ].sort_values("cycle")

            equipment_id = (
                f"cmapss-holdout-{run_id}-{int(uid):03d}"
            )

            print(f"\nReplaying {equipment_id}")

            for _, row in engine.iterrows():

                cycle = int(row["cycle"])

                payload = {
                    "event_id": f"{equipment_id}:{cycle}",
                    "equipment_id": equipment_id,
                    "source": "cmapss",
                    "cycle": cycle,
                    "observed_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "signals": {
                        sensor: float(row[sensor])
                        for sensor in SIGNALS
                    }
                }

                response = client.post(
                    "/api/v1/telemetry",
                    json=payload
                )

                if not response.is_success:
                    print(response.status_code, response.text)

                response.raise_for_status()

                prediction = response.json().get(
                    "prediction", {}
                )

                print(
                    f"Engine: {equipment_id} | "
                    f"Cycle: {cycle} | "
                    f"Risk: {prediction.get('risk')} | "
                    f"RUL: {prediction.get('rul_cycles')} | "
                    f"Failure probability: "
                    f"{prediction.get('failure_probability')}",
                    flush=True
                )

                time.sleep(args.delay)

    print("\nHeld-out degradation replay completed.")


if __name__ == "__main__":
    main()
