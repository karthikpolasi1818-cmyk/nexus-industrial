#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3.12 --version
node --version
npm --version
python3.12 -m venv .venv
if [[ ! -f .env ]]; then
  .venv/bin/python - <<'PY'
from pathlib import Path
from secrets import token_urlsafe
Path(".env").write_text(f"NEXUS_SECRET={token_urlsafe(48)}\nNEXUS_ADMIN_PASSWORD={token_urlsafe(18)}\nNEXUS_VIEWER_PASSWORD={token_urlsafe(18)}\nNEXUS_DB=data/nexus.sqlite\nNEXUS_ARTIFACT=artifacts/model.joblib\nNEXUS_ORIGIN=http://localhost:3000\n")
PY
fi
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
.venv/bin/python -m pip install -r requirements-dev.txt
if [[ ! -f artifacts/model.joblib ]]; then .venv/bin/python -m nexus.train --dataset demo; fi
if .venv/bin/python -c 'import json,sys;sys.exit(json.load(open("artifacts/model.json"))["dataset"]!="demo")'; then .venv/bin/python -m unittest discover -s tests -v; fi
(cd frontend; if [[ -e package-lock.json ]]; then npm ci; else npm install; fi; npm run typecheck)
grep -E 'NEXUS_(ADMIN|VIEWER)_PASSWORD=' .env
