# Architecture

## System flow

```mermaid
flowchart LR
  A[Seeded simulator or NASA FD001 replay] --> B{Transport}
  B --> C[Authenticated REST]
  B --> D[MQTT QoS1]
  D --> E[Kafka gateway]
  E --> F[Kafka topic]
  F --> G[Consumer]
  G --> C
  G --> DLQ[Dead letter topic]
  C --> V[Schema validation]
  V --> H[(SQLite telemetry)]
  H --> I[Causal feature pipeline]
  I --> M[Selected RUL and failure models]
  I --> N[Isolation Forest]
  M --> P[(Versioned predictions)]
  N --> P
  P --> T[Digital twin and maintenance rules]
  T --> Q[FastAPI and authenticated WebSocket]
  Q --> UI[Next.js command center]
  H -. Optional mirror .-> TS[(TimescaleDB)]
  Q --> PR[Prometheus]
  PR --> GR[Grafana]
```

## ER diagram (operational store)

```mermaid
erDiagram
  EQUIPMENT ||--o{ TELEMETRY : emits
  TELEMETRY ||--|| PREDICTIONS : produces
  EQUIPMENT ||--o{ MAINTENANCE : proposes
  EQUIPMENT {
    string id PK
    string source
    string label
    int criticality
  }
  TELEMETRY {
    string event_id PK
    string equipment_id FK
    int cycle
    string observed_at
    json signals
  }
  PREDICTIONS {
    string event_id PK,FK
    string model_version
    json result
  }
  MAINTENANCE {
    int id PK
    string equipment_id FK
    string state
    string priority
    json recommendation
    string reviewer
  }
  AUDIT {
    int id PK
    string actor
    string action
    string created_at
  }
```

## ML training

```mermaid
flowchart TD
  D[NASA FD001 train or reproducible demo] --> V[Validate source schema]
  V --> S[Split by unit identity]
  S --> TR[Training units]
  S --> VA[Validation units]
  S --> TE[Holdout units]
  TR --> F[Fit causal feature models]
  F --> SEL[Select by validation MAE and PR-AUC]
  VA --> SEL
  VA --> BAND[Empirical prediction band]
  SEL --> E[Evaluate holdout]
  TE --> E
  BAND --> E
  E --> A[Trusted local model artifact and evaluation JSON]
  A --> INFER[API loads at startup]
```

## Event sequence

```mermaid
sequenceDiagram
  participant S as Simulator
  participant API as FastAPI
  participant DB as SQLite
  participant ML as Models
  participant U as Browser
  S->>API: JWT + event payload
  API->>API: Validate and check domain
  API->>DB: Begin transaction, check unique ID
  API->>DB: Insert telemetry and load past history
  API->>ML: Transform and infer
  ML-->>API: RUL, risk, anomaly, explanations
  API->>DB: Store model-versioned prediction
  API-->>S: Accepted
  U->>API: JWT in initial WebSocket message
  API-->>U: Latest persisted fleet state
  U->>API: Human proposal and approval
  API->>DB: Write proposal or audit decision
```

## Security boundaries
Browser logs in against local API. A short-lived signed JWT carries viewer/admin role. Admin-only ingestion and proposals; viewers can read and simulate. WebSocket first frame contains JWT rather than URL query. Local processes use loopback. MQTT/Kafka development profile is unauthenticated and must never be exposed to untrusted networks. Passwords are generated and kept in environment variables; this is a local two-role demonstration, not multi-tenant identity management. Use TLS, proper identity provider, hashed user accounts, CSRF strategy where cookies are adopted, network ACLs, secret manager, artifact signing and OWASP review before production.

## Deployment
Local Windows host: Python process + Next.js browser service + simulator; SQLite persisted on disk. Optional Docker API/frontend, MQTT/Kafka and Prometheus/Grafana profiles. Optional Timescale warehouse duplicates telemetry through a replayable batch, not a primary database. Local MLflow tracking if installed; no hosted cloud required. Use one API worker for the local architecture.
