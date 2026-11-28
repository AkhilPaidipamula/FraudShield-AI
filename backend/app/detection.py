import csv, io, re, time, uuid
from pathlib import Path
from typing import Literal
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, Query
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, func, bindparam
from backend.app.auth import current, analyst
from backend.app.db import engine, preds, batches, audit, now
from backend.app.schemas import SingleResult, BatchResult, Explanation
from ml.common import ROOT, FEATURES, validate
from ml.inference import scores, categories, explain

router = APIRouter(prefix="/api")
DEMO = ROOT / "data/demo"


def sample_file(name, folder="inputs"):
    if (
        not re.fullmatch(r"[a-z_]+", name)
        or not (DEMO / folder / f"{name}.csv").is_file()
    ):
        raise HTTPException(404, "Unknown sample.")
    return DEMO / folder / f"{name}.csv"


def model(req):
    if req.app.state.bundle is None:
        raise HTTPException(
            503, "Model unavailable. Restore the artifact or run training."
        )
    return req.app.state.bundle


def rows_and_ids(d):
    if "transaction_id" in d:
        ids = d.pop("transaction_id")
        if ids.isna().any():
            raise ValueError("Missing transaction ID.")
        ids = ids.astype(str)
        if (
            not ids.str.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}").all()
            or ids.duplicated().any()
        ):
            raise ValueError(
                "Use unique alphanumeric transaction IDs (up to 80 characters)."
            )
    else:
        prefix = uuid.uuid4().hex[:10]
        ids = [f"TX-{prefix}-{i + 1}" for i in range(len(d))]
    return validate(d), list(ids)


def parse(content):
    try:
        txt = content.decode("utf-8-sig")
        header = next(csv.reader(io.StringIO(txt), strict=True))
        if len(header) != len(set(header)):
            raise ValueError("Duplicate column header.")
        d = pd.read_csv(io.StringIO(txt), nrows=20001, dtype={"transaction_id": str})
        if len(d) > 20000:
            raise ValueError("Limit each batch to 20,000 transactions.")
        return rows_and_ids(d)
    except (UnicodeError, ValueError, csv.Error, StopIteration) as e:
        raise HTTPException(422, str(e) or "Invalid CSV.")


def execute(c, b, u, x, ids, batch_id=None):
    result = []
    for start in range(0, len(x), 1000):
        chunk = x.iloc[start : start + 1000]
        tic = time.perf_counter()
        p = scores(b, chunk)
        duration = (time.perf_counter() - tic) * 1000 / len(chunk)
        stamp = now()
        risk = categories(p, b["limits"])
        records = []
        for i, features in enumerate(chunk.to_dict("records")):
            records.append(
                dict(
                    user_id=u["id"],
                    transaction_id=ids[start + i],
                    features=features,
                    amount=features["Amount"],
                    predicted=int(p[i] >= b["threshold"]),
                    score=float(100 * p[i]),
                    risk=str(risk[i]),
                    version=b["version"],
                    duration_ms=duration,
                    created=stamp,
                    batch_id=batch_id,
                )
            )
        keys = (
            c.execute(
                preds.insert().returning(preds.c.id, sort_by_parameter_order=True),
                records,
            )
            .scalars()
            .all()
        )
        result.extend(
            [
                {k: v for k, v in row.items() if k not in ("features", "user_id")}
                | {"id": key, "threshold": b["threshold"]}
                for row, key in zip(records, keys)
            ]
        )
    return result


def explanation(b, x):
    ex = explain(b, x)
    v = ex.values[0]
    return dict(
        base=float(ex.base_values[0]),
        output=float(ex.base_values[0] + v.sum()),
        contributions=sorted(
            [
                dict(feature=n, value=float(x.iloc[0][n]), shap=float(val))
                for n, val in zip(FEATURES, v)
            ],
            key=lambda q: -abs(q["shap"]),
        ),
    )


class Single(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: dict[str, float]
    transaction_id: str | None = Field(
        default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$"
    )
    sample: str | None = None


class Lab(BaseModel):
    sample: str


@router.get("/testing/samples")
def samples(u=Depends(current)):
    return sorted(p.stem for p in (DEMO / "inputs").glob("*.csv"))


@router.get("/testing/samples/{name}")
def preview(name: str, u=Depends(current)):
    path = sample_file(name)
    try:
        d = pd.read_csv(path)
        return dict(
            rows=len(d),
            preview=d.head(6)
            .astype(object)
            .where(pd.notnull(d.head(6)), None)
            .to_dict("records"),
        )
    except Exception:
        return dict(
            rows=None,
            preview=[],
            error="Malformed CSV. Run the test to inspect validation.",
        )


@router.post(
    "/predict/single", response_model=SingleResult, response_model_exclude_none=True
)
def single(form: Single, req: Request, u=Depends(analyst)):
    b = model(req)
    try:
        x = validate(pd.DataFrame([form.features]))
    except ValueError as e:
        raise HTTPException(422, str(e))
    if form.sample:
        sample_file(form.sample)
        sample_file(form.sample, "ground_truth")
    exp = explanation(b, x)
    tid = form.transaction_id or "TX-" + uuid.uuid4().hex[:12]
    with engine.begin() as c:
        row = execute(c, b, u, x, [tid])[0]
        audit(c, u["id"], "single", str(row["id"]))
    row["explanation"] = exp
    if form.sample:
        d = pd.read_csv(sample_file(form.sample))
        found = d[d.transaction_id == tid] if "transaction_id" in d else d.iloc[:0]
        if len(found) == 1 and np.allclose(found[FEATURES], x, rtol=1e-12, atol=1e-14):
            truth = pd.read_csv(sample_file(form.sample, "ground_truth")).set_index(
                "transaction_id"
            )
            row["actual"] = int(truth.loc[tid, "Class"])
            with engine.begin() as c:
                c.execute(
                    preds.update()
                    .where(preds.c.id == row["id"])
                    .values(actual=row["actual"])
                )
    return row


def run_batch(b, u, name, x, ids, truth=None):
    start = time.perf_counter()
    with engine.begin() as c:
        bid = c.execute(
            batches.insert().values(
                user_id=u["id"], filename=name[:150], status="processing"
            )
        ).inserted_primary_key[0]
        rows = execute(c, b, u, x, ids, bid)
        flagged = sum(r["predicted"] for r in rows)
        c.execute(
            batches.update()
            .where(batches.c.id == bid)
            .values(
                total=len(rows),
                flagged=flagged,
                legitimate=len(rows) - flagged,
                status="complete",
            )
        )
        if truth is not None:
            labels = truth.set_index("transaction_id").Class
            c.execute(
                preds.update()
                .where(preds.c.id == bindparam("pk"))
                .values(actual=bindparam("label")),
                [
                    dict(pk=r["id"], label=int(labels.loc[r["transaction_id"]]))
                    for r in rows
                ],
            )
        audit(c, u["id"], "batch", str(bid))
    out = dict(
        batch_id=bid,
        total=len(rows),
        flagged=flagged,
        legitimate=len(rows) - flagged,
        flagged_value=sum(r["amount"] for r in rows if r["predicted"]),
        duration_s=time.perf_counter() - start,
        distribution=pd.Series([r["risk"] for r in rows]).value_counts().to_dict(),
        preview=rows[:25],
    )
    if truth is not None:
        from sklearn.metrics import confusion_matrix

        actual = truth.set_index("transaction_id").loc[ids, "Class"]
        tn, fp, fn, tp = map(
            int,
            confusion_matrix(
                actual, [r["predicted"] for r in rows], labels=[0, 1]
            ).ravel(),
        )
        out["evaluation"] = dict(
            tn=tn, fp=fp, fn=fn, tp=tp, correct=tn + tp, incorrect=fp + fn
        )
        for row in out["preview"]:
            row["actual"] = int(actual.loc[row["transaction_id"]])
    return out


@router.post(
    "/predict/batch", response_model=BatchResult, response_model_exclude_none=True
)
def batch(file: UploadFile, req: Request, u=Depends(analyst)):
    raw = file.file.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise HTTPException(413, "CSV exceeds 16 MiB.")
    x, ids = parse(raw)
    name = Path(file.filename or "batch.csv").name
    truth = None
    ref = DEMO / "inputs" / name
    if (
        re.fullmatch(r"[a-z_]+\.csv", name)
        and ref.is_file()
        and ref.read_bytes() == raw
        and (DEMO / "ground_truth" / name).is_file()
    ):
        truth = pd.read_csv(DEMO / "ground_truth" / name)
    return run_batch(model(req), u, name, x, ids, truth)


@router.post(
    "/testing/evaluate", response_model=BatchResult, response_model_exclude_none=True
)
def evaluate(form: Lab, req: Request, u=Depends(analyst)):
    x, ids = parse(sample_file(form.sample).read_bytes())
    return run_batch(
        model(req),
        u,
        form.sample + ".csv",
        x,
        ids,
        pd.read_csv(sample_file(form.sample, "ground_truth")),
    )


def selected(c, pid, u):
    r = (
        c.execute(select(preds).where(preds.c.id == pid, preds.c.user_id == u["id"]))
        .mappings()
        .first()
    )
    if not r:
        raise HTTPException(404, "Prediction unavailable.")
    return dict(r)


def filtered(uid, q="", risk="", since="", until="", batch_id=None):
    terms = [preds.c.user_id == uid]
    if q:
        terms.append(preds.c.transaction_id.contains(q, autoescape=True))
    if risk:
        terms.append(preds.c.risk == risk)
    if since:
        terms.append(preds.c.created >= since)
    if until:
        terms.append(
            preds.c.created
            <= (until + "T23:59:59.999999" if len(until) == 10 else until)
        )
    if batch_id:
        terms.append(preds.c.batch_id == batch_id)
    return terms


@router.get("/predictions/history")
def history(
    u=Depends(current),
    q: str = "",
    risk: str = "",
    since: str = "",
    until: str = "",
    batch_id: int | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=100),
    sort: Literal["id", "score", "amount", "transaction_id"] = "id",
    ascending: bool = False,
):
    terms = filtered(u["id"], q, risk, since, until, batch_id)
    col = preds.c[sort]
    cols = [k for k in preds.c if k.name not in ("features", "user_id")]
    with engine.connect() as c:
        total = c.scalar(select(func.count()).select_from(preds).where(*terms))
        rows = (
            c.execute(
                select(*cols)
                .where(*terms)
                .order_by(col.asc() if ascending else col.desc(), preds.c.id.desc())
                .offset((page - 1) * size)
                .limit(size)
            )
            .mappings()
            .all()
        )
    return dict(total=total, rows=[dict(r) for r in rows], page=page)


@router.get("/predictions/{pid}")
def detail(pid: int, u=Depends(current)):
    with engine.connect() as c:
        return selected(c, pid, u)


@router.get("/predictions/{pid}/explanation", response_model=Explanation)
def explain_one(pid: int, req: Request, u=Depends(current)):
    with engine.connect() as c:
        r = selected(c, pid, u)
    b = model(req)
    if b["version"] != r["version"]:
        raise HTTPException(409, "This prediction uses an older model version.")
    return explanation(b, pd.DataFrame([r["features"]]))
