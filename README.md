# NEXUS INDUSTRIAL

### Intelligent Predictive Maintenance & Digital Twin Platform

**Predict failures. Prevent downtime. Optimize industrial operations.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-Frontend-000000?style=for-the-badge&logo=nextdotjs)
![PyTorch](https://img.shields.io/badge/PyTorch-Deep_Learning-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Deployment-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache_Kafka-Streaming-231F20?style=for-the-badge&logo=apachekafka)
![MLflow](https://img.shields.io/badge/MLflow-MLOps-0194E2?style=for-the-badge)
![Grafana](https://img.shields.io/badge/Grafana-Observability-F46800?style=for-the-badge&logo=grafana)

---

## Overview

NEXUS INDUSTRIAL is an end-to-end AI systems engineering platform designed to monitor industrial equipment, estimate remaining useful life, identify abnormal operating conditions and support predictive maintenance decisions.

The platform combines machine learning, deep learning, time-series analytics, industrial IoT streaming, an interactive 3D digital twin, MLOps and system observability within a unified architecture.

Built around the NASA C-MAPSS turbofan degradation dataset, NEXUS INDUSTRIAL demonstrates how industrial sensor telemetry can be transformed into actionable maintenance intelligence.

---

## Measured Model Performance

The following results were obtained from held-out NASA C-MAPSS equipment trajectories.

| Evaluation Metric | Result |
|---|---:|
| Failure Prediction PR-AUC | 0.9554 |
| ROC-AUC | 0.9900 |
| F1 Score | 87.13% |
| Precision | 84.49% |
| Recall | 89.94% |
| False Alarm Rate | 2.91% |
| RUL Holdout MAE | 30.32 cycles |
| Official Test RUL MAE | 26.16 cycles |

**Selected models:** Ridge Regression for remaining useful life estimation and Logistic Regression for failure prediction.

Model selection is based on measured performance, not model complexity.

Deep learning experiments also compare LSTM, GRU and Autoencoder architectures.

Detailed evaluation reports are available in [docs/evaluations](docs/evaluations).

---

## Core Capabilities

| Module | Functionality |
|---|---|
| Industrial Command Center | Equipment condition and fleet monitoring |
| Predictive Maintenance | Short-horizon failure probability estimation |
| RUL Analytics | Remaining useful life prediction |
| Anomaly Detection | Isolation Forest and autoencoder experiments |
| Digital Twin | Interactive conceptual 3D turbofan visualization |
| Live Telemetry | Authenticated sensor ingestion and WebSocket updates |
| Maintenance Planner | Human-approved maintenance proposals |
| Explainable AI | Sensor contribution analysis and SHAP experiments |
| Model Evaluation | Champion-challenger comparison |
| Industrial AI Copilot | Read-only, evidence-grounded equipment assistance |
| Reports | Downloadable operational analytics |
| Drift Monitoring | Cycle-matched sensor distribution analysis |

---

## System Architecture

```mermaid
flowchart TD
    A[NASA C-MAPSS Sensor Replay] --> B{Ingestion Transport}

    B --> C[REST API]
    B --> D[MQTT Broker]

    D --> E[Apache Kafka]
    E --> F[Kafka Consumer]
    F --> C

    C --> G[Validation and Feature Engineering]
    G --> H[AI Prediction Engine]

    H --> I[RUL Estimation]
    H --> J[Failure Classification]
    H --> K[Anomaly Detection]

    I --> L[Operational Database]
    J --> L
    K --> L

    L --> M[Maintenance Intelligence]
    L --> N[Digital Twin]

    M --> O[FastAPI and WebSockets]
    N --> O

    O --> P[Next.js Industrial Dashboard]

    L -. Analytics Mirror .-> Q[TimescaleDB]

    O --> R[Prometheus]
    R --> S[Grafana]

    T[Model Training Pipeline] --> U[MLflow]
    U --> V[Evaluation and Promotion Gate]
    V --> H
```

---

## Engineering Highlights

- Equipment-group-disjoint model evaluation.
- Causal time-series feature engineering.
- Independent RUL regression and failure classification.
- Model-versioned prediction artifacts.
- Idempotent telemetry ingestion.
- JWT authentication and role-based permissions.
- Real-time telemetry and historical analytics.
- Human-controlled maintenance approval.
- Model promotion and rollback safeguards.
- Prometheus-compatible system metrics.
- Reproducible training and automated tests.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python, TypeScript, SQL |
| Machine Learning | Scikit-learn, XGBoost, NumPy, Pandas |
| Deep Learning | PyTorch, LSTM, GRU, Autoencoder |
| Backend | FastAPI, Uvicorn, Pydantic, WebSockets |
| Frontend | Next.js, React, TypeScript |
| 3D Visualization | Three.js |
| Databases | SQLite, PostgreSQL, TimescaleDB |
| Event Streaming | MQTT, Mosquitto, Apache Kafka |
| Explainable AI | SHAP, feature perturbation |
| MLOps | MLflow, champion-challenger evaluation |
| Observability | Prometheus, Grafana |
| Infrastructure | Docker, Docker Compose |
| Testing | Python unittest, FastAPI TestClient |
| CI/CD | GitHub Actions |

---

## Data Sources

### NASA C-MAPSS

Simulated turbofan engine degradation trajectories used for remaining useful life estimation, time-series analysis and failure prediction.

[Official NASA dataset](https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data)

### AI4I 2020

A separate synthetic predictive maintenance dataset used for experimental manufacturing failure-mode classification.

[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/601/ai4i)

The two datasets are evaluated separately to avoid invalid comparisons or mixing incompatible equipment domains.

---

## Getting Started

### Prerequisites

- Python 3.12
- Node.js 20 or 22
- Git
- Docker Desktop for optional infrastructure

### Clone the repository

```bash
git clone https://github.com/karthikpolasi1818-cmyk/nexus-industrial.git
cd nexus-industrial
```

### Windows setup

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

### Run the application

Backend:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-api.ps1
```

Frontend:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-ui.ps1
```

Demo telemetry:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-demo.ps1
```

For NASA C-MAPSS training, Docker deployment and optional infrastructure, follow the [complete installation guide](docs/LOCAL_SETUP.md).

---

## Application Services

| Service | Local Address |
|---|---|
| Industrial Dashboard | http://localhost:3000 |
| FastAPI | http://localhost:8000 |
| Swagger Documentation | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3001 |

Optional services require their respective Docker profiles or local processes.

---

## Project Structure

```text
nexus-industrial/
├── nexus/              # AI models, inference and backend
├── frontend/           # Next.js industrial dashboard
├── scripts/            # Automation and execution scripts
├── infra/              # Streaming and monitoring configuration
├── tests/              # Automated tests
├── docs/               # Architecture and evaluation reports
├── data/               # Local datasets and operational database
├── artifacts/          # Local trained-model artifacts
├── .github/workflows/  # CI/CD workflows
├── compose.yaml
└── README.md
```

---

## Verification and Testing

```powershell
python -m unittest discover -s tests -v
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\api-smoke.ps1
```

```powershell
python -m scripts.benchmark_cmapss
```

The core local application has been verified through model-training runs, API integration tests, telemetry ingestion, dashboard visualization and Prometheus metric collection.

Optional infrastructure and experimental models should be validated independently before deployment.

---

## Intended Applications

The architecture demonstrates predictive maintenance concepts relevant to:

- Aerospace engine monitoring
- Manufacturing equipment analytics
- Power generation systems
- Automotive production
- Industrial asset reliability
- Smart factory operations

Real-world deployment requires equipment-specific data, calibrated sensors, validated models, security hardening and independent safety systems.

NEXUS INDUSTRIAL is an engineering research and portfolio demonstration, not a certified industrial control system.

---

## Developer

**Karthik Polasi**

AI Systems Engineering | Machine Learning | MLOps | Backend Engineering

[GitHub Profile](https://github.com/karthikpolasi1818-cmyk)

---

**NEXUS INDUSTRIAL — Building intelligent systems for the future of industrial reliability.**