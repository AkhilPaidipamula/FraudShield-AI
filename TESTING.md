# Verification

## Python suite

From the project root in the active Python 3.12 environment:

```text
python -m pytest -q tests
```

The final clean-environment run passed **23 tests**. Two dependency deprecation warnings were emitted by the FastAPI/Starlette test client. The requests and assertions completed successfully.

| Area | Checks |
|---|---|
| Partition integrity | No identical feature rows across splits, distinct time boundaries, both classes present, counts match the source audit |
| Input contract | Exact feature set, column reordering, class-label exclusion, missing fields, invalid text, nulls, infinities and negative amount |
| Frozen model | Scaler fit count, score bounds, repeatable reload, official test predictions and confusion cells, signed SHAP additivity |
| Accounts | Registration, valid and invalid login, denied role assignment, expired access and session, rotation, old refresh token rejection, logout, password change |
| Authorization | Viewer write restriction, administrator operations, owner-scoped history, explanations and reports, request-header check |
| End-to-end API | Holdout preview, real scoring, label reveal, SHAP, persistence, PDF, CSV, malformed inputs, 100-row upload, 10,000-row test, drift analysis |

Each test run uses a temporary SQLite database and programmatically generated test credentials. The delivered project contains no populated accounts or prediction history.

## Independent training repeat

A second clean Python 3.12 environment installed the supplied requirements. Starting again from the original CSV, it regenerated the splits, reran all 14 validation configurations, the nine tuning trials, calibration and threshold optimization. All final classifications matched, with matching threshold, CV trial results and test scores within numerical tolerance. Model version timestamps and runtime timings naturally differ.

## Real browser

Stop running copies of the two services before launching this check. It uses ports 3000 and 8000, starts its own API and built Next.js server, and creates a temporary account and database. Under Command Prompt from the root:

```bat
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
.venv\Scripts\python.exe -m playwright install chromium
.venv\Scripts\python.exe frontend\tests\browser_check.py
```

The final verification uses a real headless Chromium binary. CHROMIUM_PATH can select a locally installed compatible browser. For example, in PowerShell use `$env:CHROMIUM_PATH="C:\Program Files\Google\Chrome\Application\chrome.exe"` before the Python command if a Chromium browser is already installed there.

The walkthrough checks the landing page, protected-route redirection, registration mismatch feedback, registration, login, logout, dashboard, held-out single scoring, SHAP and matching recorded label, PDF download, laboratory comparison and invalid-schema feedback, CSV upload, pagination, filtered-history export, theme switching, monitoring and a 390-pixel mobile viewport. Five captures from the running application are in screenshots/. The dashboard capture reflects actions performed by the verification account, so a fresh user starts with zero transactions.

## Manual verification in two minutes

1. Start both services and sign in. Model performance should show the official 42,561-row evaluation. Overview should initially show zero analyzed transactions for a new user.
2. Run mixed_test in Testing laboratory. Confirm 100 rows, six flagged and 96 correct predictions. Record the batch ID and download the testing PDF.
3. Open history and filter by the batch or transaction ID in the results view. Export the CSV and join to the ground-truth file. The six alerts are counted before labels are joined.
4. Run invalid_schema_test and confirm missing V3 is reported. The rejected input should not increase prediction volume.
5. Run false_negative and compare the recorded label with the decision. Then upload bulk_test.csv and check drift. The official holdout metrics remain available separately.

## Verification limits

The exercised operating system was Linux with Python 3.12, Node.js 24, Chromium and SQLite. The Windows commands are supplied for the requested laptop. A native Windows process, optional PostgreSQL configuration and operational fraud decisions at a bank were outside the executed checks. Browser error messaging and core role boundaries were exercised. These are functional checks rather than an independent security audit.
