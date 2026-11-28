# FraudShield AI architecture

The application runs as two loopback services. Next.js proxies same-origin requests to FastAPI. A single API process owns the loaded model, while SQLAlchemy persists user-scoped records. The training process is independent of both servers.

## 1. System boundary

```mermaid
flowchart TD
  B["Analyst browser"] --> N["Next.js workspace"]
  N --> A["FastAPI"]
  A --> U["Identity and permissions"]
  A --> P["Prediction and SHAP"]
  A --> R["Analytics and reports"]
  U --> D["Local database"]
  P --> D
  R --> D
  M["Frozen model bundle"] --> P
  T["Training artifacts"] --> R
```

The browser sends numerical transactions through the same origin. The API checks access on each protected route. Python loads trusted model files from disk at startup.

## 2. Learning pipeline

```mermaid
flowchart TD
  A["Source CSV"] --> B["Validate and deduplicate"]
  B --> C["Order by elapsed time"]
  C --> D["Train 70%"]
  C --> E["Validate 15%"]
  C --> F["Final test 15%"]
  D --> G["Forward CV and imbalance experiments"]
  G --> H["Fit supervised candidates"]
  E --> I["Rank and calibrate on early block"]
  H --> I
  I --> J["Set cost cutoff on late block"]
  J --> K["Freeze model and threshold"]
  F --> L["Final evaluation"]
  K --> L
  L --> M["SHAP and held-out demonstrations"]
```

The scaler and resamplers learn exclusively from training data. CV groups equal timestamps before creating expanding folds. A separate unsupervised experiment scores anomalies.

## 3. Data flow

```mermaid
flowchart TD
  A["Original dataset"] --> S["Raw audit and splits"]
  S --> T["Train and validation windows"]
  S --> H["Held-out window"]
  T --> M["Inference bundle"]
  H --> I["Demo input CSV"]
  H --> L["Separate truth CSV"]
  I --> P["Scored transaction"]
  M --> P
  P --> DB["Prediction history"]
  L --> V["Post-inference comparison"]
  P --> V
  DB --> R["CSV and PDF reports"]
```

The inference contract accepts the 30 named features. Batch identifiers travel separately and never enter the estimator.

## 4. Authentication

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as Authentication API
  participant D as Database
  B->>A: Submit local credentials
  A->>D: Look up account and recent failures
  A->>A: Verify Argon2id hash
  A->>D: Create session and hashed refresh secret
  A-->>B: Issue HTTP-only cookies
  B->>A: Request protected resource
  A->>D: Check active user and session
  alt Valid access token
    A-->>B: Return scoped result
  else Expired token
    B->>A: Request refresh
    A->>D: Atomically replace matching refresh hash
    A-->>B: Issue new access and refresh cookies
  end
```

Rotation invalidates the previous refresh credential. Logout, recovery and account changes revoke sessions.

## 5. Single review

```mermaid
flowchart TD
  M["Manual input"] --> V["Validate all 30 features"]
  D["Held-out sample"] --> V
  V --> S["Scale and classify"]
  V --> E["Compute signed SHAP values"]
  S --> C["Calibrate and threshold"]
  C --> P["Store prediction"]
  P --> L{"Verified demo row?"}
  L -->|Yes| T["Join recorded label"]
  L -->|No| U["Display review decision"]
  E --> U
  T --> U
```

A sample identifier alone cannot reveal a label for modified features. SHAP contributions describe the base classifier scale.

## 6. Batch review

```mermaid
flowchart TD
  A["CSV or laboratory fixture"] --> V{"Valid schema and limits?"}
  V -->|No| X["Return validation error"]
  V -->|Yes| B["Create batch"]
  B --> P["Score in 1,000-row chunks"]
  P --> D["Store rows under batch owner"]
  D --> C["Commit batch totals"]
  C --> H["Paginate and filter records"]
  C --> E["Evaluate matching truth"]
  H --> R["Stream results CSV"]
  E --> R
```

Database changes commit together. If scoring fails inside a batch transaction, the pending batch and rows roll back. Uploaded demo ground truth joins only on an exact matching demo file.

## 7. Database relationships

```mermaid
erDiagram
  USERS ||--o{ SESSIONS : owns
  USERS ||--o{ PREDICTIONS : scores
  USERS ||--o{ BATCH_UPLOADS : uploads
  USERS o|--o{ AUDIT_LOGS : triggers
  USERS ||--o{ DRIFT_REPORTS : requests
  BATCH_UPLOADS o|--o{ PREDICTIONS : contains
  MODEL_VERSIONS ||--o{ PREDICTIONS : generates
  MODEL_VERSIONS ||--o{ DRIFT_REPORTS : monitors
  USERS { int id PK }
  SESSIONS { string id PK }
  PREDICTIONS { int id PK }
  BATCH_UPLOADS { int id PK }
  MODEL_VERSIONS { string version PK }
  DRIFT_REPORTS { int id PK }
  AUDIT_LOGS { int id PK }
```

SQLite enforces foreign keys. Prediction indexes cover user, time, transaction identifier and batch. Alembic initializes the schema. The model version is recorded with each result.

## 8. Explanation workflow

```mermaid
flowchart TD
  X["Stored prediction"] --> O{"Owner and active version match?"}
  O -->|No| E["Return unavailable"]
  O -->|Yes| V["Reconstruct ordered feature vector"]
  V --> S["Apply saved scaler"]
  S --> H["Model-specific SHAP explainer"]
  H --> B["Base output"]
  H --> C["Signed contributions"]
  B --> W["Reconstruct base classifier output"]
  C --> W
  C --> R["Rank by absolute magnitude"]
```

The displayed feature values retain original input units. Linear explanations use a fixed training background. Global plots summarize a seeded sample of 256 training transactions.

## 9. Monitoring workflow

```mermaid
flowchart TD
  H["Recent current-version predictions"] --> M{"At least 200 rows?"}
  M -->|No| C["Collecting data"]
  M -->|Yes| Q["Compare up to 2,000 rows"]
  R["4,000-row training reference"] --> Q
  Q --> P["PSI for each feature and score"]
  P --> A{"Any PSI at least 0.20?"}
  A -->|Yes| F["Request shift review"]
  A -->|No| K["Within threshold"]
  F --> S["Persist report"]
  K --> S
```

PSI uses training quantile bins, open-ended tails and smoothed counts. A new time range can shift the Time feature by design. Labels are unavailable for ordinary user uploads.

## 10. End-to-end analyst session

```mermaid
sequenceDiagram
  participant U as Analyst
  participant W as Web workspace
  participant A as FastAPI
  participant M as ML pipeline
  participant D as Database
  U->>W: Sign in and load unseen row
  W->>A: Submit features
  A->>D: Authorize analyst
  A->>M: Score and explain
  M-->>A: Decision and contributions
  A->>D: Save user-scoped prediction
  A-->>W: Result with matching demo label
  W-->>U: Show decision and evidence
  U->>W: Download report
  W->>A: Request record by ID
  A->>D: Select by owner and ID
  A-->>U: Return PDF
```

The application can operate without the original CSV after model artifacts and demo files exist. Retraining and reproducing the full evaluation require the supplied source dataset.
