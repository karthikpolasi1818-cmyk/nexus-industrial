# NEXUS INDUSTRIAL — Predictive Maintenance & Digital Twin AI

Complete source-code release for a local portfolio demonstration, with optional infrastructure and experiments. All commands below run from the unzipped nexus-industrial directory unless otherwise stated.

## Windows installation (PowerShell)
Install Python 3.12 (include the Python launcher), Node.js 22 LTS, Git, VS Code. Docker Desktop with WSL2 is optional. Check:
```powershell
py -3.12 --version
node --version
npm.cmd --version
git --version
docker version
```
Extract the ZIP into C:\Users\DELL\Projects. Run:
```powershell
cd C:\Users\DELL\Projects\nexus-industrial
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup.ps1
```
This creates .venv and a private .env, installs pinned dependencies, trains the demo models, runs integration tests, installs the frontend with package-lock.json, and checks its TypeScript. Keep the generated passwords private. If a port is occupied, stop the process using it or change both service and frontend API URL consistently.

### Terminal 1 — backend
```powershell
cd C:\Users\DELL\Projects\nexus-industrial
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-api.ps1
```
Open http://localhost:8000/docs and check http://localhost:8000/ready.

### Terminal 2 — frontend
```powershell
cd C:\Users\DELL\Projects\nexus-industrial
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-ui.ps1
```
Open http://localhost:3000, choose admin or viewer, and use your matching password:
```powershell
Get-Content .env | Select-String "NEXUS_(ADMIN|VIEWER)_PASSWORD="
```

### Terminal 3 — stream live demo
```powershell
cd C:\Users\DELL\Projects\nexus-industrial
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-demo.ps1
```
The simulator transmits 5 independent seeded synthetic engine trajectories. Every dashboard metric is derived from persisted data. Source and model domain are clearly labeled. Ctrl+C stops a process. Restart the simulator to generate new IDs.

## Real NASA FD001 dataset training and replay
Stop API and simulator first. The source dataset is simulated turbofan data, not real-life telemetry. Folder data/cmapss will be populated by the download.
```powershell
cd C:\Users\DELL\Projects\nexus-industrial
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\switch-to-cmapss.ps1
```
This downloads official archive files, installs XGBoost, trains and compares candidates, writes artifacts/cmapss.joblib and artifacts/cmapss.json, and changes .env to use a separate C-MAPSS database/artifact. The original demo files are preserved.
In terminal 1 restart API:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run-api.ps1
```
Then terminal 3:
```powershell
.\.venv\Scripts\python.exe -m nexus.simulator --dataset cmapss --units 5 --cycles 100 --delay 0.2
```
Evaluate results in docs/evaluations and artifacts/cmapss.json. To return to demo, stop API and replace just NEXUS_DB and NEXUS_ARTIFACT in .env with data/nexus.sqlite and artifacts/model.joblib; restart.

## Optional AI/ML experiments
```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m nexus.data ai4i
& $py -m nexus.ai4i
& $py -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
& $py -m nexus.deep --dataset cmapss --epochs 8
& $py -m pip install shap==0.47.2
& $py -m nexus.explain
& $py -m pip install mlflow==2.22.0
& $py -m mlflow ui --host 127.0.0.1 --port 5000
```
Run training again in a different terminal with MLflow installed to produce tracking runs (UI http://localhost:5000).
Deep models are experimental; inspect artifacts/deep.json, and compare without claiming that an undeployed checkpoint is the serving model. SHAP report is separate from dashboard perturbation-based attributions.
Train and review candidate against current champion with same source/seed:
```powershell
& $py -m nexus.train --dataset cmapss --artifact artifacts/candidate.joblib
& $py -m nexus.promote artifacts/candidate.joblib
# Approve only after reviewing evaluation output. Stop the API beforehand.
& $py -m nexus.promote artifacts/candidate.joblib --approve
# Restart API; to roll back, substitute the saved backup filename and use --rollback --approve.
```

## Test and benchmark
Run tests against the demo artifact even if your primary .env uses C-MAPSS:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\api-smoke.ps1
cd frontend
npm.cmd run typecheck
npm.cmd run build
cd ..
```
For a running demo API:
```powershell
.\.venv\Scripts\python.exe -m scripts.benchmark --units 5 --cycles 10
```
The printed p50/p95 and events/sec are measurements, not guaranteed engineering targets. The benchmark ingests synthetic rows into your demo database.

## CSV ingestion
Use header: equipment_id,cycle,observed_at,source,setting_1,setting_2,setting_3,sensor_1 through sensor_21 (all sensor columns required). observed_at must be ISO8601 with timezone, source must match model domain, cycle increasing.
```powershell
.\.venv\Scripts\python.exe -m scripts.import_csv data\your-telemetry.csv
```

## Docker deployment (optional)
Run scripts/setup.ps1 first to produce .env and train the artifact. Stop host API/UI to free ports.
```powershell
docker compose config
docker compose build
# For an XGBoost-containing artifact, build this alternative API image:
# docker compose build --build-arg INSTALL_XGBOOST=1 api
docker compose up -d
docker compose ps
docker compose logs -f api
```
Then start the simulator on the host exactly as above.
```powershell
docker compose down
```
Do not use down -v unless you intend to delete Docker volumes.

### Streaming: MQTT → Kafka → API (local development)
```powershell
docker compose --profile stream up -d
.\.venv\Scripts\python.exe -m pip install -r requirements-stream.txt
```
Separate terminals at the project root:
```powershell
.\.venv\Scripts\python.exe -m nexus.stream gateway
```
```powershell
.\.venv\Scripts\python.exe -m nexus.stream consumer
```
```powershell
.\.venv\Scripts\python.exe -m nexus.simulator --dataset demo --units 3 --cycles 40 --delay 0.5 --mqtt
```
If the active model is C-MAPSS, switch --dataset to cmapss. Inspect Kafka logs and DLQ with:
```powershell
docker compose logs kafka mqtt
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic nexus.deadletter --from-beginning --timeout-ms 10000
```

### Monitoring
```powershell
docker compose --profile monitor up -d
```
Prometheus: http://localhost:9090; Grafana: http://localhost:3001 (admin and local admin password). Optional profiles need validation on your local Docker installation.
### Optional TimescaleDB analytics warehouse
```powershell
docker compose --profile warehouse up -d
.\.venv\Scripts\python.exe -m pip install -r requirements-timescale.txt
.\.venv\Scripts\python.exe -m nexus.timescale
docker compose exec timescale psql -U nexus -d nexus -c "SELECT COUNT(*) FROM sensor_samples;"
```
SQLite remains the transactional operational store. The analytics mirror duplicates records idempotently; it does not replace operational persistence.

## Ollama
Install Ollama separately if desired; run:
```powershell
ollama pull llama3.2:3b
ollama list
```
Copilot view supports optional local model intent routing. It never executes external commands or fabricates measurements; evidence is assembled by allowlisted read-only tools.

## Backup / restore
```powershell
.\.venv\Scripts\python.exe -m scripts.backup data\backup.sqlite
```
Stop backend before restoring, choose the active filename shown in .env, save the existing DB and its WAL/SHM files in a separate backup directory, then copy the verified backup to that filename. Do not restore a demo DB with C-MAPSS model.
```powershell
docker compose exec -T timescale pg_dump -U nexus -d nexus --file=/tmp/nexus.sql
docker compose cp timescale:/tmp/nexus.sql data/timescale-backup.sql
```

## WSL2 Ubuntu alternative
```bash
cd /mnt/c/Users/DELL/Projects/nexus-industrial
bash scripts/setup.sh
.venv/bin/python -m uvicorn nexus.api:app --host 127.0.0.1 --port 8000
# In terminal 2:
cd frontend && npm run dev -- --hostname 127.0.0.1
# In terminal 3, from project root:
.venv/bin/python -m nexus.simulator --dataset demo --units 5 --cycles 100
```
Use a separate extraction/virtual environment for WSL vs Windows; do not reuse a Windows venv from WSL.

## GitHub
```powershell
git init
git add .
git status
git commit -m "Build NEXUS Industrial predictive maintenance platform"
git branch -M main
# Create an empty private/public repository and substitute its URL.
git remote add origin https://github.com/karthikpolasi1818-cmyk/nexus-industrial.git
git push -u origin main
```
Never commit .env, datasets, .venv, artifacts, or node_modules. The .gitignore excludes them. Keep measured JSON reports in docs/evaluations. Run dependency audits before exposing anything publicly.

## Documentation
- docs/ARCHITECTURE.md: data flow, ER, training, security and sequence diagrams.
- docs/DATASETS.md: official sources, license, feature/label documentation.
- docs/PLAN.md: 20-day execution plan.
- docs/STATE.md: scope and limitations.
- docs/evaluations/: observed evaluation reports and verification logs.
- Complete source is in nexus/, frontend/, scripts/, infra/, tests/, and .github/workflows/.

This is a local research/portfolio system, not a validated industrial safety controller.
