import os, secrets, tempfile, time
from pathlib import Path

os.environ["FRAUDSHIELD_STATE"] = tempfile.mkdtemp(prefix="fraudshield-test-")
os.environ.pop("DATABASE_URL", None)
import pandas as pd
import pytest, jwt
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.app.main import app
from backend.app.db import engine, users, sessions
from backend.app.auth import KEY
from ml.common import ROOT, FEATURES

H = {"X-FS-Request": "1"}


@pytest.fixture
def appclient():
    with TestClient(app) as c:
        c.headers.update(H)
        yield c


def account(c):
    f = dict(
        name="Test analyst",
        email=secrets.token_hex(6) + "@example.org",
        password="T9" + secrets.token_urlsafe(14),
    )
    assert c.post("/api/auth/register", json=f).status_code == 201
    login = {k: f[k] for k in ("email", "password")}
    r = c.post("/api/auth/login", json=login)
    assert r.status_code == 200, r.text
    return r.json()["id"], login


def sample():
    d = pd.read_csv(ROOT / "data/demo/inputs/single_transaction.csv")
    return dict(
        features=d[FEATURES].iloc[0].to_dict(),
        transaction_id=d.transaction_id.iloc[0],
        sample="single_transaction",
    )


def test_auth(appclient):
    c = appclient
    assert c.get("/api/auth/me").status_code == 401
    uid, login = account(c)
    assert (
        c.post("/api/auth/login", json=login | {"password": "wrong"}).status_code == 401
    )
    assert (
        c.post(
            "/api/auth/register", json=login | {"name": "Someone", "role": "admin"}
        ).status_code
        == 422
    )
    assert c.get("/api/admin/users").status_code == 403
    old = c.cookies.get("fs_refresh")
    assert c.post("/api/auth/refresh").status_code == 200
    new = c.cookies.get("fs_refresh")
    assert old != new
    assert (
        c.post("/api/auth/refresh", headers={"cookie": "fs_refresh=" + old}).status_code
        == 401
    )
    assert c.post("/api/auth/logout").status_code == 200
    assert c.get("/api/auth/me").status_code == 401


def test_expired(appclient):
    c = appclient
    uid, _ = account(c)
    t = jwt.decode(c.cookies.get("fs_access"), KEY, algorithms=["HS256"])
    t["exp"] = int(time.time()) - 10
    assert (
        c.get(
            "/api/auth/me",
            headers={"cookie": "fs_access=" + jwt.encode(t, KEY, algorithm="HS256")},
        ).status_code
        == 401
    )
    with engine.begin() as x:
        x.execute(sessions.update().where(sessions.c.user_id == uid).values(expires=0))
    assert c.get("/api/auth/me").status_code == 401
    assert c.post("/api/auth/refresh").status_code == 401


def test_permissions_and_origin(appclient):
    c = appclient
    uid, _ = account(c)
    assert (
        c.post(
            "/api/predict/single", headers={"X-FS-Request": ""}, json=sample()
        ).status_code
        == 403
    )
    with engine.begin() as x:
        x.execute(users.update().where(users.c.id == uid).values(role="viewer"))
    assert (
        c.get("/api/models/metrics").status_code == 200
        and c.post("/api/predict/single", json=sample()).status_code == 403
    )


def test_end_to_end(appclient):
    c = appclient
    account(c)
    f = sample()
    assert (
        "Class"
        not in c.get("/api/testing/samples/single_transaction").json()["preview"][0]
    )
    r = c.post("/api/predict/single", json=f)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "actual" in d and len(d["explanation"]["contributions"]) == 30
    assert 0 <= d["score"] <= 100 and d["threshold"] > 0 and d["version"]
    pid = d["id"]
    assert c.get(f"/api/predictions/{pid}/explanation").status_code == 200
    assert c.get("/api/reports/transaction.pdf", params={"id": pid}).content.startswith(
        b"%PDF"
    )
    assert c.get("/api/predictions/history").json()["total"] == 1
    c.post("/api/auth/logout")
    account(c)
    assert c.get(f"/api/predictions/{pid}").status_code == 404
    assert c.get("/api/reports/history.csv").text.count("\n") == 1


@pytest.mark.parametrize(
    "name",
    [
        "invalid_schema_test",
        "missing_values_test",
        "incorrect_type_test",
        "invalid_format_test",
    ],
)
def test_bad_uploads(appclient, name):
    c = appclient
    account(c)
    r = c.post("/api/testing/evaluate", json={"sample": name})
    assert r.status_code == 422
    assert c.get("/api/analytics/overview").json()["total"] == 0


def test_batch(appclient):
    c = appclient
    account(c)
    path = ROOT / "data/demo/inputs/mixed_test.csv"
    r = c.post(
        "/api/predict/batch", files={"file": (path.name, path.read_bytes(), "text/csv")}
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert (
        d["total"] == 100
        and d["evaluation"]["correct"] + d["evaluation"]["incorrect"] == 100
    )
    get = c.get("/api/reports/history.csv", params={"batch_id": d["batch_id"]})
    assert get.text.count("\n") == 101
    assert c.get("/api/models/drift").json()["status"] == "Collecting data"


def test_bulk_and_drift(appclient):
    c = appclient
    account(c)
    r = c.post("/api/testing/evaluate", json={"sample": "bulk_test"})
    assert r.status_code == 200, r.text
    assert r.json()["total"] == 10000
    d = c.get("/api/models/drift").json()
    assert len(d["features"]) == 31 and d["rows"] == 2000
    assert c.get(
        "/api/reports/testing.pdf", params={"id": r.json()["batch_id"]}
    ).content.startswith(b"%PDF")


def test_admin_status(appclient):
    c = appclient
    uid, _ = account(c)
    c.post("/api/auth/logout")
    aid, _ = account(c)
    with engine.begin() as x:
        x.execute(users.update().where(users.c.id == aid).values(role="admin"))
    assert (
        c.patch(f"/api/admin/users/{uid}/role", json={"role": "viewer"}).status_code
        == 200
    )
    assert (
        c.patch(f"/api/admin/users/{uid}/status", json={"active": False}).status_code
        == 200
    )
    assert c.get("/api/admin/system-health").json()["database"] == "online"
    assert c.get("/api/admin/audit-logs").json()


def test_change_password(appclient):
    c = appclient
    uid, login = account(c)
    assert (
        c.post(
            "/api/auth/change-password",
            json={
                "current": login["password"],
                "password": "New9" + secrets.token_urlsafe(14),
            },
        ).status_code
        == 200
    )
    assert c.get("/api/auth/me").status_code == 401
