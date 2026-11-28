# FraudShield AI

**Detect. Explain. Protect.** A local credit card fraud review application for Windows. Score one transaction or a CSV, inspect signed SHAP contributions, and reveal recorded outcomes on unseen demonstration rows. All application counts come from the signed-in user’s own prediction history.

## First run on Windows

Extract the ZIP before opening a terminal. Open the extracted **FraudShield-AI** folder in VS Code. You should see README.md, frontend, backend and ml in the same directory. The original data, splits, test samples and trained pipeline are included. You can use the app immediately after installing its dependencies.

Use 64-bit Python 3.12 and Node.js 22.13+ or 24 LTS. If needed, install from Windows Terminal using `winget install -e --id Python.Python.3.12` and `winget install -e --id OpenJS.NodeJS.LTS`, then open a new terminal. Installing dependencies needs internet access. The running app uses only localhost.

### Quick launch

After installing Python and Node.js, double-click **START_WINDOWS.cmd** inside the extracted project. It installs the app dependencies, starts both local services and opens the browser. Leave both server windows open. To stop, press Ctrl+C in each. For training, notebooks and the full test suite, use the complete setup below.

### Command Prompt

In the first terminal, from the project root:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
cd frontend
npm.cmd ci
cd ..
python -c "from backend.app.db import migrate; migrate()"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the project root:

```bat
cd frontend
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

### PowerShell

From the project root, run the following in the first terminal. These scripts invoke the virtual environment directly.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
Copy-Item .env.example .env -ErrorAction SilentlyContinue
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_backend.ps1
```

In a second PowerShell terminal, from the same folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start_frontend.ps1
```

For an interactive PowerShell environment use `.\.venv\Scripts\Activate.ps1`. If your policy blocks activation, use `.\.venv\Scripts\python.exe` wherever a command specifies python. The per-process script policy above does not change your machine policy.

| Open | Local address |
|---|---|
| Application | http://localhost:3000 |
| API readiness | http://localhost:8000/ready |
| API documentation | http://localhost:8000/docs |

Choose **Get started**, register a local analyst and open **Single detection**. Load a fraud or legitimate sample and click **Analyze transaction**. Compare the score with the displayed cutoff and the recorded result in the decision panel. Registration creates an analyst. Viewers and administrators have separate permissions.

### Create or recover a local administrator

Run from the root. Enter a private password at the prompts. No default credentials ship with the project.

```bat
.venv\Scripts\python.exe -m scripts.create_admin --email your-email@example.org
```

For a trusted local recovery, repeat the command with `--recover`. This resets the selected account, grants administrator status and revokes existing sessions. Profile and Settings allows users to change their own passwords. The app reads root .env automatically. SQLite and the signing key are created under local/ on first run. Treat access to this folder and the recovery command as administrator access.

### Alternative ports

For example, use backend 8010 and frontend 3010. Update root .env FRONTEND_ORIGINS to include http://localhost:3010 and http://127.0.0.1:3010. Copy frontend/.env.example to frontend/.env.local and set FRAUDSHIELD_API=http://127.0.0.1:8010. Restart both processes. Append `--port 8010` to the backend command in place of 8000 and use `--port 3010` for Next. PowerShell start scripts accept `-Port 8010` or `-Port 3010`. Open localhost:3010. Use one hostname consistently in the browser.

## Verify the model without the web app

```bat
.venv\Scripts\python.exe -m ml.predict data\demo\inputs\mixed_test.csv scored.csv
.venv\Scripts\python.exe -m pytest -q tests
```

Compare scored.csv to data/demo/ground_truth/mixed_test.csv using transaction_id. Never include Class in an inference upload. Use data/demo/inputs/bulk_test.csv for a 10,000-row batch, or run Mixed test in the Testing laboratory. The curated 100-row demo includes ten known frauds; the official test has 52 among 42,561 transactions. They answer different questions.

## Reproduce development phase by phase

The complete Kaggle upload is in data/raw/creditcard.csv. If moved, restore your original file at that path. To reproduce the full pipeline from Windows PowerShell, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\train.ps1`. Stop the local API first, then restart it to load the new version. These commands regenerate derived outputs and model files. Keep a copy of the extracted folder if you want to compare runs. In an activated Command Prompt or PowerShell:

```text
python -m ml.prepare
python -m ml.eda
python -m ml.train
python -m scripts.generate_test_data
python -m scripts.ml_reports
python -m scripts.notebooks
```

The training script executes the model experiments, bounded forward CV, calibration, threshold selection, final evaluation, artifact round-trip and SHAP analysis. The seven executed notebooks are companion analyses of those files. To inspect notebooks interactively, use VS Code’s Jupyter extension and select the project virtual environment. The experiment snapshots under reports/mlruns are from MLflow’s local file store. For optional local inspection use `python -c "from mlflow import MlflowClient; from pathlib import Path; c=MlflowClient(Path('reports/mlruns').resolve().as_uri()); print(c.search_experiments())"`. No tracking server is needed.

## What's in this folder

| Path | Contents |
|---|---|
| frontend/ | Next.js App Router, responsive React/TypeScript workspace, reusable UI, Three.js shield, interactive Recharts |
| backend/app/, backend/migrations/ | FastAPI, scoped transaction review, authentication, reports, SQLAlchemy schema, Alembic migration |
| ml/, ml/artifacts/, ml/configs/ | Reproducible pipeline, inference CLI, calibrated model, threshold, schema, reference data |
| data/raw/, data/splits/, data/demo/ | Source CSV, chronological partitions, inference-only test cases and separate truth |
| notebooks/ | Seven executed analyses, from raw data inspection to individual explanations |
| reports/ | Data quality, EDA, comparison, model card, evaluation, figures, metrics, MLflow experiment records |
| tests/, frontend/tests/ | Automated ML/API and real-browser checks |
| scripts/ | Windows setup and launch, model reproduction, administrator recovery |
| screenshots/ | Captures of the running application |
| docs/ | API guide, executive summary, recruiter demo, interview questions and career materials |

Read **PROJECT_REPORT.md** for the phase-by-phase results, **ARCHITECTURE.md** for the ten system diagrams, **SECURITY.md** for the access model and **TESTING.md** for verification commands and results.

Optional local PostgreSQL: create an empty local database, install `python -m pip install "psycopg[binary]>=3.2,<4"`, set DATABASE_URL to its SQLAlchemy URL and run the migration command above. The exercised default is SQLite. No hosting configuration is included.
