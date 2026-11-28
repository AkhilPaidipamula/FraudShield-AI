import logging, os, json, time
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import APIKeyHeader
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func
from backend.app import auth, detection, analytics
from backend.app.db import engine, migrate, users, sessions, logs, versions, audit, now
from ml.common import ROOT, ART, FIG, read
from ml.inference import load
from pydantic import BaseModel


@asynccontextmanager
async def lifespan(app):
    migrate()
    app.state.bundle = (
        load() if (ART / "fraud_detection_model.joblib").is_file() else None
    )
    if app.state.bundle:
        limits = read(ART / "decision_threshold.json")["risk_boundaries"]
        if (
            len(limits) != 3
            or not (0 < limits[0] < limits[1] < limits[2] < 1)
            or limits[1] != app.state.bundle["threshold"]
        ):
            raise RuntimeError("Invalid risk boundaries.")
        app.state.bundle["limits"] = limits
        m = read(ART / "model_metadata.json")
        with engine.begin() as c:
            if not c.scalar(
                select(versions.c.version).where(versions.c.version == m["version"])
            ):
                c.execute(
                    versions.insert().values(
                        version=m["version"],
                        name=m["name"],
                        metrics=read(ART / "model_metrics.json"),
                        threshold=app.state.bundle["threshold"],
                        trained_at=m["trained_at"],
                        artifact="ml/artifacts/fraud_detection_model.joblib",
                    )
                )
    yield


request_marker = APIKeyHeader(
    name="X-FS-Request",
    description="Enter 1 for local state-changing requests.",
    auto_error=False,
)
app = FastAPI(
    title="FraudShield AI",
    version="1.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    dependencies=[Depends(request_marker)],
)
app.mount(
    "/docs-assets",
    StaticFiles(directory=ROOT / "backend/static/swagger"),
    name="docs-assets",
)


@app.get("/docs", include_in_schema=False)
def reference():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="FraudShield API",
        swagger_js_url="/docs-assets/swagger-ui-bundle.js",
        swagger_css_url="/docs-assets/swagger-ui.css",
        swagger_favicon_url="data:,",
    )


origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000",
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-FS-Request"],
)


@app.middleware("http")
async def guard(req: Request, follow):
    if req.method not in ("GET", "OPTIONS", "HEAD"):
        if req.headers.get("x-fs-request") != "1" or (
            req.headers.get("origin") and req.headers["origin"] not in origins
        ):
            return JSONResponse(
                {"detail": "Invalid request origin or missing X-FS-Request header."},
                403,
            )
        if int(req.headers.get("content-length", "0")) > 17 * 1024 * 1024:
            return JSONResponse({"detail": "Upload exceeds 16 MiB."}, 413)
    start = time.perf_counter()
    response = await follow(req)
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            {
                "method": req.method,
                "path": req.url.path,
                "status": response.status_code,
                "ms": round((time.perf_counter() - start) * 1000, 2),
            }
        )
    )
    if req.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if response.status_code >= 400 and req.url.path.startswith(
        ("/api/predict/", "/api/testing/evaluate")
    ):
        try:
            u = auth.current(req)
            with engine.begin() as c:
                audit(c, u["id"], "inference_error", req.url.path, "error")
        except HTTPException:
            pass
    return response


app.include_router(auth.router)
app.include_router(detection.router)
app.include_router(analytics.router)
app.mount("/figures", StaticFiles(directory=FIG), name="figures")


@app.get("/health")
def health():
    return {"api": "online"}


@app.get("/ready")
def ready(req: Request):
    if req.app.state.bundle is None:
        raise HTTPException(503, "Trained artifact missing.")
    with engine.connect() as c:
        c.execute(select(1))
    return {
        "api": "online",
        "database": "online",
        "model": req.app.state.bundle["version"],
    }


@app.get("/api/admin/system-health")
def system_health(req: Request, u=Depends(auth.admin)):
    return ready(req)


@app.get("/api/admin/users")
def admin_users(u=Depends(auth.admin)):
    with engine.connect() as c:
        return [
            auth.public(r)
            for r in c.execute(select(users).order_by(users.c.id)).mappings()
        ]


class Status(BaseModel):
    active: bool


class Role(BaseModel):
    role: Literal["admin", "analyst", "viewer"]


def manage(uid, values, u):
    if uid == u["id"]:
        raise HTTPException(
            400,
            "Manage your own administrator account using the local recovery command.",
        )
    with engine.begin() as c:
        if not c.execute(
            users.update().where(users.c.id == uid).values(**values, updated=now())
        ).rowcount:
            raise HTTPException(404, "Unknown user.")
        c.execute(
            sessions.update().where(sessions.c.user_id == uid).values(revoked=True)
        )
        audit(c, u["id"], "manage_user", str(uid))
    return {"updated": True}


@app.patch("/api/admin/users/{uid}/role")
def role(uid: int, f: Role, u=Depends(auth.admin)):
    return manage(uid, {"role": f.role}, u)


@app.patch("/api/admin/users/{uid}/status")
def status(uid: int, f: Status, u=Depends(auth.admin)):
    return manage(uid, {"active": f.active}, u)


@app.get("/api/admin/audit-logs")
def audit_logs(u=Depends(auth.admin)):
    with engine.connect() as c:
        return [
            dict(r)
            for r in c.execute(
                select(logs).order_by(logs.c.id.desc()).limit(200)
            ).mappings()
        ]
