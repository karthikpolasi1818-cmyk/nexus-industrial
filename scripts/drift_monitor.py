import argparse
import json
import time

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from nexus.config import ROOT, ARTIFACT, DB
from nexus.data import load_cmapss, SENSORS
from nexus.train import split_groups
from nexus.db import connect


def ks_distance(reference, current):

    a = np.sort(np.asarray(reference, dtype=float))
    b = np.sort(np.asarray(current, dtype=float))

    grid = np.sort(np.concatenate([a, b]))

    cdf_a = np.searchsorted(a, grid, side="right") / len(a)
    cdf_b = np.searchsorted(b, grid, side="right") / len(b)

    return float(np.max(np.abs(cdf_a - cdf_b)))


def monitor(threshold):

    report = json.loads(
        ARTIFACT.with_suffix(".json").read_text()
    )

    if report["dataset"] != "cmapss":
        raise RuntimeError("C-MAPSS model required.")

    if not DB.exists():
        raise RuntimeError("Operational database not found.")

    reference = load_cmapss(
        ROOT / "data/cmapss/train_FD001.txt"
    )

    train_ids, _, _ = split_groups(
        reference,
        report["seed"]
    )

    reference = reference[
        reference["unit"].isin(train_ids)
    ].copy()

    reference["cycle_band"] = (
        (reference["cycle"] - 1) // 25
    )

    with connect() as con:

        rows = con.execute("""
            SELECT
                t.equipment_id,
                t.cycle,
                t.signals
            FROM telemetry t
            JOIN equipment e
              ON e.id = t.equipment_id
            WHERE e.source = 'cmapss'
            ORDER BY t.rowid DESC
            LIMIT 5000
        """).fetchall()

    records = []

    for row in rows:

        signals = json.loads(row["signals"])

        records.append({
            "equipment_id": row["equipment_id"],
            "cycle": row["cycle"],
            **{
                sensor: signals.get(sensor)
                for sensor in SENSORS
            }
        })

    comparisons = []

    if records:

        live = pd.DataFrame(records)

        live["cycle_band"] = (
            (live["cycle"] - 1) // 25
        )

        for band, current in live.groupby("cycle_band"):

            baseline = reference[
                reference["cycle_band"] == band
            ]

            if len(baseline) < 30 or len(current) < 30:
                continue

            if baseline["unit"].nunique() < 3:
                continue

            if current["equipment_id"].nunique() < 3:
                continue

            for sensor in SENSORS:

                old_values = baseline[sensor].dropna()
                new_values = current[sensor].dropna()

                if len(old_values) < 30 or len(new_values) < 30:
                    continue

                score = ks_distance(
                    old_values,
                    new_values
                )

                comparisons.append({
                    "sensor": sensor,
                    "cycle_start": int(band * 25 + 1),
                    "cycle_end": int((band + 1) * 25),
                    "ks_distance": round(score, 4),
                    "reference_samples": len(old_values),
                    "current_samples": len(new_values),
                    "drift_flag": score >= threshold
                })

    flagged = [
        item for item in comparisons
        if item["drift_flag"]
    ]

    if not comparisons:
        status = "insufficient_data"
    elif flagged:
        status = "review_required"
    else:
        status = "no_drift_flag"

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset": "cmapss",
        "model_version": report["version"],
        "status": status,
        "threshold": threshold,
        "telemetry_records": len(records),
        "comparisons": len(comparisons),
        "flagged_comparisons": len(flagged),
        "top_drift_signals": sorted(
            comparisons,
            key=lambda item: item["ks_distance"],
            reverse=True
        )[:15],
        "retraining_policy": (
            "Require reviewed labeled data before retraining. "
            "Never automatically promote a model."
        ),
        "note": (
            "Cycle-matched KS effect-size heuristic. "
            "Repeated equipment readings are correlated."
        )
    }

    output = ROOT / "artifacts/drift_report.json"
    temp = output.with_suffix(".tmp")

    temp.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8"
    )

    temp.replace(output)

    print(json.dumps(result, indent=2), flush=True)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.30
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=60
    )

    parser.add_argument(
        "--watch",
        action="store_true"
    )

    args = parser.parse_args()

    if not 0 < args.threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")

    if args.interval < 10:
        raise ValueError("Interval must be at least 10 seconds.")

    while True:

        monitor(args.threshold)

        if not args.watch:
            break

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
