import csv, io
import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select, func, case
from backend.app.auth import current
from backend.app.db import engine, preds, logs, drifts
from backend.app.detection import filtered, selected, explain_one, model
from ml.common import ART, MET, FEATURES, read

router = APIRouter(prefix="/api")


@router.get("/analytics/overview")
def overview(
    u=Depends(current), since: str = "", until: str = "", risk: str = "", q: str = ""
):
    terms = filtered(u["id"], q, risk, since, until)
    with engine.connect() as c:
        count, flagged, value, score, latency = c.execute(
            select(
                func.count(),
                func.sum(preds.c.predicted),
                func.sum(case((preds.c.predicted == 1, preds.c.amount), else_=0)),
                func.avg(preds.c.score),
                func.avg(preds.c.duration_ms),
            ).where(*terms)
        ).one()
        risks = dict(
            c.execute(
                select(preds.c.risk, func.count()).where(*terms).group_by(preds.c.risk)
            ).all()
        )
        day = func.substr(preds.c.created, 1, 10)
        trend = [
            dict(date=r[0], total=r[1], flagged=r[2], value=r[3])
            for r in c.execute(
                select(
                    day,
                    func.count(),
                    func.sum(preds.c.predicted),
                    func.sum(case((preds.c.predicted == 1, preds.c.amount), else_=0)),
                )
                .where(*terms)
                .group_by(day)
                .order_by(day)
            )
        ]
        band = case(
            (preds.c.amount < 10, "Under 10"),
            (preds.c.amount < 100, "10–99"),
            (preds.c.amount < 1000, "100–999"),
            else_="1,000+",
        )
        amounts = dict(
            c.execute(select(band, func.count()).where(*terms).group_by(band)).all()
        )
        recent = [
            dict(r)
            for r in c.execute(
                select(
                    preds.c.transaction_id,
                    preds.c.risk,
                    preds.c.score,
                    preds.c.amount,
                    preds.c.created,
                    preds.c.id,
                )
                .where(*terms, preds.c.predicted == 1)
                .order_by(preds.c.id.desc())
                .limit(5)
            ).mappings()
        ]
    return dict(
        total=count,
        flagged=flagged or 0,
        legitimate=count - (flagged or 0),
        flagged_value=value or 0,
        mean_score=score,
        latency=latency,
        risk=risks,
        trend=trend,
        amounts=amounts,
        recent=recent,
    )


@router.get("/analytics/fraud-trends")
def trends(u=Depends(current)):
    return overview(u)["trend"]


@router.get("/analytics/risk-distribution")
def distribution(u=Depends(current)):
    return overview(u)["risk"]


@router.get("/analytics/transaction-amounts")
def amounts(u=Depends(current)):
    return overview(u)["amounts"]


@router.get("/models/metrics")
def metrics(u=Depends(current)):
    return read(ART / "model_metrics.json")


@router.get("/models/comparison")
def comparison(u=Depends(current)):
    return pd.read_csv(MET / "comparison.csv").to_dict("records")


@router.get("/models/feature-importance")
def importance(u=Depends(current)):
    return pd.read_csv(ART / "feature_importance.csv").to_dict("records")


@router.get("/models/version")
def version(u=Depends(current)):
    return read(ART / "model_metadata.json")


def psi(ref, current):
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, 11)))
    edges[0] = -np.inf
    edges[-1] = np.inf
    if len(edges) < 2:
        return 0.0
    a = np.histogram(ref, edges)[0] + 0.5
    b = np.histogram(current, edges)[0] + 0.5
    a = a / a.sum()
    b = b / b.sum()
    return float(np.sum((b - a) * np.log(b / a)))


@router.get("/models/drift")
def drift(req: Request, u=Depends(current)):
    b = model(req)
    with engine.begin() as c:
        data = c.execute(
            select(preds.c.features, preds.c.score, preds.c.id)
            .where(preds.c.user_id == u["id"], preds.c.version == b["version"])
            .order_by(preds.c.id.desc())
            .limit(2000)
        ).all()
        events = c.execute(
            select(logs.c.status, func.count())
            .where(
                logs.c.user_id == u["id"],
                logs.c.action.in_(["single", "batch", "inference_error"]),
            )
            .group_by(logs.c.status)
        ).all()
        ops = dict(events)
        base = dict(
            rows=len(data),
            minimum=200,
            window=2000,
            error_rate=ops.get("error", 0) / max(1, sum(ops.values())),
            requests=sum(ops.values()),
        )
        if len(data) < 200:
            return base | dict(status="Collecting data", features=[])
        last = c.execute(
            select(drifts.c.statistics)
            .where(drifts.c.user_id == u["id"], drifts.c.version == b["version"])
            .order_by(drifts.c.id.desc())
            .limit(1)
        ).scalar()
        if last and last["last_id"] == data[0].id:
            return last | base
        ref = pd.read_csv(ART / "drift_reference.csv")
        incoming = pd.DataFrame([r.features for r in data])
        incoming["risk_score"] = [r.score for r in data]
        stats = sorted(
            [
                dict(feature=k, psi=psi(ref[k], incoming[k]))
                for k in [*FEATURES, "risk_score"]
            ],
            key=lambda a: -a["psi"],
        )
        from backend.app.db import now

        report = base | dict(
            status="Review shifts" if stats[0]["psi"] >= 0.2 else "Within threshold",
            features=stats,
            last_id=data[0].id,
            generated=now(),
        )
        c.execute(
            drifts.insert().values(
                user_id=u["id"],
                version=b["version"],
                statistics=report,
                alert=stats[0]["psi"] >= 0.2,
            )
        )
        return report


@router.get("/reports/history.csv")
def export(
    u=Depends(current),
    q: str = "",
    risk: str = "",
    since: str = "",
    until: str = "",
    batch_id: int | None = None,
):
    cols = [
        "transaction_id",
        "amount",
        "predicted",
        "actual",
        "score",
        "risk",
        "version",
        "created",
        "duration_ms",
        "batch_id",
    ]
    terms = filtered(u["id"], q, risk, since, until, batch_id)

    def stream():
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(cols)
        yield buf.getvalue()
        with engine.connect() as c:
            for part in c.execute(
                select(*[preds.c[k] for k in cols]).where(*terms).order_by(preds.c.id)
            ).partitions(1000):
                buf.seek(0)
                buf.truncate(0)
                w.writerows(part)
                yield buf.getvalue()

    return StreamingResponse(
        stream(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=predictions.csv"},
    )


@router.get("/reports/{kind}.pdf")
def pdf(kind: str, req: Request, id: int | None = None, u=Depends(current)):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.colors import HexColor
    import textwrap

    lines = []
    if kind in ("transaction", "explanation") and id:
        with engine.connect() as c:
            r = selected(c, id, u)
        lines = [
            f"{k.replace('_', ' ').title()}: {v}"
            for k, v in r.items()
            if k not in ("features", "user_id")
        ]
        if kind == "explanation":
            ex = explain_one(id, req, u)
            lines += ["Signed SHAP contributions to the base classifier output"] + [
                f"{v['feature']}: {v['shap']:+.5f}" for v in ex["contributions"]
            ]
    elif kind == "model":
        lines = [version(u)["name"], "Final chronological test partition"] + [
            f"{k}: {v:.6g}" for k, v in metrics(u).items()
        ]
    elif kind == "risk":
        lines = ["Signed-in user prediction history"] + [
            f"{k}: {v}" for k, v in distribution(u).items()
        ]
    elif kind in ("batch", "testing") and id:
        with engine.connect() as c:
            records = c.execute(
                select(preds.c.predicted, preds.c.actual, preds.c.amount).where(
                    preds.c.user_id == u["id"], preds.c.batch_id == id
                )
            ).all()
        if not records:
            raise HTTPException(404, "Batch unavailable.")
        lines = [
            f"Batch {id}",
            f"Transactions: {len(records)}",
            f"Flagged: {sum(x.predicted for x in records)}",
            f"Flagged value: {sum(x.amount for x in records if x.predicted):,.2f}",
        ]
        if all(x.actual is not None for x in records):
            lines += ["Curated demonstration results"] + [
                f"{label}: {sum(x.actual == a and x.predicted == p for x in records)}"
                for label, a, p in [
                    ("True negatives", 0, 0),
                    ("False positives", 0, 1),
                    ("False negatives", 1, 0),
                    ("True positives", 1, 1),
                ]
            ]
    else:
        raise HTTPException(404, "Choose a report and a valid record.")
    stream = io.BytesIO()
    doc = Canvas(stream)
    doc.setTitle("FraudShield AI | " + kind)
    y = 785
    doc.setFillColor(HexColor("#123445"))
    doc.setFont("Helvetica-Bold", 20)
    doc.drawString(48, y, "FraudShield AI")
    y -= 36
    doc.setFont("Helvetica-Bold", 15)
    doc.drawString(48, y, kind.title() + " report")
    y -= 32
    for line in lines:
        for part in textwrap.wrap(line, 92):
            if y < 52:
                doc.showPage()
                y = 780
            doc.setFont("Helvetica", 10)
            doc.drawString(48, y, part)
            y -= 17
    doc.save()
    return Response(
        stream.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={kind}-report.pdf"},
    )
