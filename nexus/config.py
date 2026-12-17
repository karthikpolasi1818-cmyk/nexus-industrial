import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines() if (ROOT / ".env").exists() else []:
    if line.strip() and not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())
DB = ROOT / os.getenv("NEXUS_DB", "data/nexus.sqlite")
ARTIFACT = ROOT / os.getenv("NEXUS_ARTIFACT", "artifacts/model.joblib")
SECRET = os.getenv("NEXUS_SECRET", "")
ORIGIN = os.getenv("NEXUS_ORIGIN", "http://localhost:3000")
