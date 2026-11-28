from datetime import datetime, timezone
from pathlib import Path
import os
from dotenv import load_dotenv
from sqlalchemy import *
from alembic import command
from alembic.config import Config
from ml.common import ROOT

load_dotenv(ROOT / ".env")
STATE = Path(os.environ.get("FRAUDSHIELD_STATE", ROOT / "local")).resolve()
STATE.mkdir(parents=True, exist_ok=True)
URL = os.environ.get(
    "DATABASE_URL", f"sqlite:///{STATE.as_posix()}/fraudshield.sqlite3"
)
engine = create_engine(
    URL,
    connect_args={"check_same_thread": False, "timeout": 30}
    if URL.startswith("sqlite")
    else {},
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def fk(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")


md = MetaData()


def pk():
    return Column("id", Integer, primary_key=True)


def uid():
    return Column("user_id", ForeignKey("users.id"), nullable=False, index=True)


def now():
    return datetime.now(timezone.utc).isoformat()


def stamp(name="created"):
    return Column(name, String(40), nullable=False, default=now)


users = Table(
    "users",
    md,
    pk(),
    Column("name", String(100), nullable=False),
    Column("email", String(254), unique=True, nullable=False),
    Column("password_hash", Text, nullable=False),
    Column("role", String(15), nullable=False),
    Column("active", Boolean, nullable=False, default=True),
    stamp(),
    stamp("updated"),
    CheckConstraint("role IN ('admin','analyst','viewer')"),
)
sessions = Table(
    "sessions",
    md,
    Column("id", String(64), primary_key=True),
    uid(),
    Column("refresh_hash", String(64), nullable=False),
    Column("expires", Integer, nullable=False),
    Column("revoked", Boolean, default=False, nullable=False),
    stamp(),
)
batches = Table(
    "batch_uploads",
    md,
    pk(),
    uid(),
    Column("filename", String(150)),
    Column("total", Integer),
    Column("flagged", Integer),
    Column("legitimate", Integer),
    Column("status", String(20)),
    stamp(),
)
versions = Table(
    "model_versions",
    md,
    Column("version", String(60), primary_key=True),
    Column("name", String(80)),
    Column("metrics", JSON),
    Column("threshold", Float),
    Column("trained_at", String(40)),
    Column("artifact", String(160)),
)
preds = Table(
    "predictions",
    md,
    pk(),
    uid(),
    Column("batch_id", ForeignKey("batch_uploads.id"), index=True),
    Column("transaction_id", String(80), index=True, nullable=False),
    Column("amount", Float),
    Column("features", JSON),
    Column("actual", Integer),
    Column("predicted", Integer),
    Column("score", Float),
    Column("risk", String(15)),
    Column("version", ForeignKey("model_versions.version")),
    Column("duration_ms", Float),
    stamp(),
)
Index("ix_user_time", preds.c.user_id, preds.c.created)
logs = Table(
    "audit_logs",
    md,
    pk(),
    Column("user_id", ForeignKey("users.id")),
    Column("action", String(40)),
    Column("resource", String(150)),
    Column("status", String(20)),
    stamp(),
)
drifts = Table(
    "drift_reports",
    md,
    pk(),
    uid(),
    Column("version", ForeignKey("model_versions.version")),
    Column("statistics", JSON),
    Column("alert", Boolean),
    stamp(),
)


def migrate():
    cfg = Config()
    cfg.set_main_option("script_location", str(ROOT / "backend/migrations"))
    command.upgrade(cfg, "head")


def audit(conn, user_id, action, resource="", status="ok"):
    conn.execute(
        logs.insert().values(
            user_id=user_id, action=action, resource=resource, status=status
        )
    )
