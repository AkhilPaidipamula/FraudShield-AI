# Local API

The generated schema is at http://localhost:8000/openapi.json and the interactive reference at http://localhost:8000/docs. In the normal application the browser handles cookies and refresh automatically. A programmatic client must preserve cookies across calls and include X-FS-Request: 1 on every state-changing request. Start FastAPI before running this example from the project root.

```python
from getpass import getpass
import httpx
import pandas as pd

with httpx.Client(base_url="http://localhost:8000/api/", headers={"X-FS-Request":"1"}) as client:
    login = client.post("auth/login", json={"email":input("Registered email: "), "password":getpass()})
    login.raise_for_status()
    row = pd.read_csv("data/demo/inputs/single_transaction.csv").iloc[0].to_dict()
    tx = row.pop("transaction_id")
    result = client.post("predict/single", json={"features":row, "transaction_id":tx, "sample":"single_transaction"})
    result.raise_for_status()
    print(result.json())
    client.post("auth/logout").raise_for_status()
```

| Path under /api | Method and use |
|---|---|
| /auth/register, /auth/login, /auth/logout, /auth/refresh | POST to create an analyst, sign in, revoke or rotate a session |
| /auth/me, /auth/sessions | GET current profile and active sessions |
| /auth/profile, /auth/change-password, /auth/sessions/{sid} | PATCH profile, POST password change, DELETE session |
| /predict/single, /predict/batch | POST numerical JSON or a multipart file named file |
| /testing/samples, /testing/samples/{name}, /testing/evaluate | GET available fixtures and preview, POST a sample name to evaluate |
| /predictions/history | GET with q, risk, since, until, batch_id, page, size, sort, ascending |
| /predictions/{id}, /predictions/{id}/explanation | GET owned prediction and version-matched SHAP explanation |
| /analytics/overview, /analytics/fraud-trends, /analytics/risk-distribution, /analytics/transaction-amounts | GET live user-scoped aggregates |
| /models/metrics, /models/comparison, /models/feature-importance, /models/version, /models/drift | GET offline model facts and local drift analysis |
| /reports/history.csv | GET scoped CSV, optionally filtered or limited to a batch |
| /reports/{kind}.pdf | GET model or risk summary, or transaction, explanation, batch and testing with id |
| /admin/users, /admin/audit-logs, /admin/system-health | GET administrator-only information |
| /admin/users/{id}/role, /admin/users/{id}/status | PATCH role or active status |
| /health, /ready (outside /api) | GET process liveness or model and database readiness |

A score of 0–100 is compared with 100 times the decision threshold. The JSON threshold itself is on a 0–1 scale. Positive predictions are flagged for review. PDF and CSV endpoints return downloadable attachments. Authentication failures return 401, forbidden actions 403, missing owned resources 404, oversized uploads 413 and invalid inference inputs 422.

The Swagger UI assets ship locally. For interactive write requests, click **Authorize**, enter **1** for X-FS-Request, then use the login endpoint in that browser tab. Credentials remain in HTTP-only cookies.
