# Project state and scope

## Implemented
- Runnable source for local data validation, seeded synthetic runs, FD001 and AI4I loaders and training, group-disjoint feature engineering, tree/regression/classification comparison, anomaly detection, horizon reporting, empirical uncertainty band, evaluation JSON.
- Optional XGBoost, PyTorch LSTM/GRU/autoencoder/forecast experiments, SHAP and MLflow experiment tracking.
- Live authenticated REST/batch/CSV ingestion, duplicate rejection/idempotency, SQLite WAL transactional storage, recorded predictions, WebSocket, read-only evidence assistant, rule-based maintenance approval and audit log, CSV report.
- Next.js/TypeScript dashboard with 14 views, actual API metrics, Three.js conceptual equipment visual and what-if scenario.
- Dockerfiles, Compose lightweight plus optional streaming, warehouse mirror and monitoring profiles; Prometheus/Grafana provisioning; GitHub Actions.
- Test suite and controlled load script; backup script and explicit local model promotion/rollback helper.

## Engineering choices / known limitations
1. SQLite is the operational database for the lightweight release. Optional TimescaleDB is a batch analytics mirror, not integrated real-time PostgreSQL/Alembic primary persistence. There is no Redis.
2. Only FD001 turbofan degradation and a synthetic equivalent schema are supported by deployed inference. Equipment type and sensor unit adapters, real calibration, missing-value imputation and frequency-domain FFT features for appropriately sampled signals remain future work. Invalid readings are rejected, not silently imputed.
3. Model artifact is loaded from a trusted local path; never upload arbitrary pickle/joblib. Model version promotion is a reviewed local copy operation (restart required), not a production registry. MLflow tracking is optional; DVC/Optuna automation and scheduled retraining are not integrated.
4. Local baseline/boosting models are deployed. Optional sequence and autoencoder experiments save checkpoint/metrics but are not wired as selectable serving models. Forecast displayed by the API is naive/linear, not the experimental LSTM.
5. Feature counterfactuals in dashboard are not SHAP; separate SHAP script exports global attributions. Anomaly score and health proxy aren't physical health measures. The residual band is empirical, not guaranteed calibrated confidence. No validated root-cause diagnosis. 
6. Maintenance cost and digital twin scenario are illustrative rules. No production controls, technician allocation solver, real spares estimates, or actual equipment actuation.
7. Authentication uses two local environment-provided role credentials, JWT and a basic in-memory login limit. No real account administration, passwords database, distributed rate limiting, mTLS, or enterprise auth. MQTT/Kafka profile is localhost-only development infrastructure.
8. Optional Ollama is used solely to route an allowlisted read-only query; returned values are deterministic evidence rather than generated measurements.
9. The telemetry inference recomputes features from stored history, stores JSON and serializes writes; it is designed for a laptop demonstration, not a verified 1,000 events/s production workload. Monitoring is basic request/event/error and prediction duration metrics.
10. Docker, broker, warehouse, Ollama, MLflow and deep-learning extensions are supplied as code/config with commands; each must be tested in the target environment. No claim of industrial safety validation.
