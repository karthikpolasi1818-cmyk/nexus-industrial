"""Dataset schemas, synthetic run-to-failure generator and causal features."""
import argparse
from pathlib import Path
import zipfile
import urllib.request
import hashlib
import numpy as np
import pandas as pd
from .config import ROOT

SETTINGS = [f"setting_{i}" for i in range(1, 4)]
SENSORS = [f"sensor_{i}" for i in range(1, 22)]
SIGNALS = SETTINGS + SENSORS
COLS = ["unit", "cycle"] + SIGNALS
FEATURES = ["cycle"] + [f"{s}_{stat}" for s in SIGNALS for stat in ("value","mean","std","min","max","delta","ema")]
NASA_URL = "https://data.nasa.gov/docs/legacy/CMAPSSData.zip"
AI4I_URL = "https://archive.ics.uci.edu/static/public/601/ai4i%2B2020%2Bpredictive%2Bmaintenance%2Bdataset.zip"


def download(kind: str) -> None:
    folder = ROOT / "data" / kind
    folder.mkdir(parents=True, exist_ok=True)
    url = NASA_URL if kind == "cmapss" else AI4I_URL
    archive = folder / "source.zip"
    urllib.request.urlretrieve(url, archive)
    print("SHA256:", hashlib.sha256(archive.read_bytes()).hexdigest())
    wanted = {"train_FD001.txt", "test_FD001.txt", "RUL_FD001.txt"} if kind == "cmapss" else {"ai4i2020.csv"}
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            name = Path(member.filename).name
            if name in wanted:
                (folder / name).write_bytes(z.read(member))
    missing = [name for name in wanted if not (folder / name).exists()]
    if missing:
        raise ValueError(f"Download missing files: {missing}")
    print("Dataset files:", sorted(wanted))


def validate(df: pd.DataFrame) -> pd.DataFrame:
    if not set(COLS).issubset(df.columns):
        raise ValueError("Missing C-MAPSS columns")
    df = df[COLS].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Nonfinite dataset readings")
    if (df[["unit", "cycle"]] < 1).any().any() or (df[["unit","cycle"]] % 1 != 0).any().any():
        raise ValueError("Unit and cycle must be positive integers")
    df[["unit","cycle"]] = df[["unit","cycle"]].astype(int)
    if df.duplicated(["unit","cycle"]).any():
        raise ValueError("Duplicate unit/cycle")
    df = df.sort_values(["unit","cycle"]).reset_index(drop=True)
    if not df.groupby("unit")["cycle"].diff().dropna().eq(1).all():
        raise ValueError("Unexpected gap within run")
    return df


def load_cmapss(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, sep=r"\s+", header=None)
    if raw.shape[1] != 26:
        raise ValueError(f"Expected 26 columns for {path}, got {raw.shape[1]}")
    raw.columns = COLS
    return validate(raw)


def synthetic(units: int = 60, seed: int = 42, min_life: int = 90, max_life: int = 180) -> pd.DataFrame:
    """Original simulated measurements, NOT NASA measurements or a physical model."""
    rng = np.random.default_rng(seed)
    rows = []
    for unit in range(1, units + 1):
        life = int(rng.integers(min_life, max_life))
        offset = rng.normal(0, 0.12, 21)
        signs = np.where(np.arange(21) % 3 == 0, -1, 1)
        for cycle in range(1, life + 1):
            wear = (cycle / life) ** 2.1
            setting = rng.normal([0, 0.5, 1], [0.05, 0.08, 0.06])
            vals = 10 + np.arange(21) * 2 + offset + signs * wear * (2 + np.arange(21) / 10)
            vals += setting[1] * 0.25 + rng.normal(0, 0.10, 21)
            if rng.random() < 0.008:
                vals[int(rng.integers(0, 21))] += rng.normal(2, 0.25)
            rows.append([unit, cycle, *setting.tolist(), *vals.tolist()])
    return validate(pd.DataFrame(rows, columns=COLS))


def features(df: pd.DataFrame) -> pd.DataFrame:
    """Only past and present cycles; never use target, future cycles or equipment ID."""
    df = df.sort_values(["unit","cycle"])
    out = {"cycle": df.cycle.astype(float)}
    for s in SIGNALS:
        grouped = df.groupby("unit")[s]
        rolling = grouped.rolling(10, min_periods=1)
        for stat, value in {
            "value": df[s], "mean": rolling.mean().droplevel(0),
            "std": rolling.std(ddof=0).droplevel(0),
            "min": rolling.min().droplevel(0), "max": rolling.max().droplevel(0),
            "delta": grouped.diff().fillna(0),
            "ema": grouped.transform(lambda x: x.ewm(span=10, adjust=False).mean())
        }.items():
            # collect via a dict below to avoid repeated frame copy
            out[f"{s}_{stat}"] = value
    return pd.DataFrame(out, index=df.index)[FEATURES]


def target(df):
    return df.groupby("unit")["cycle"].transform("max") - df.cycle


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dataset", choices=["cmapss","ai4i","demo"])
    a = p.parse_args()
    if a.dataset == "demo":
        pth = ROOT / "data" / "demo.csv"
        synthetic().to_csv(pth, index=False)
        print(pth)
    else:
        download(a.dataset)
