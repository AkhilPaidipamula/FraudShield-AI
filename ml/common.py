from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "ml/artifacts"
FIG = ROOT / "reports/figures"
MET = ROOT / "reports/metrics"
FEATURES = ["Time", *[f"V{i}" for i in range(1, 29)], "Amount"]
SEED = 41


def save(path, value):
    path.write_text(
        json.dumps(value, indent=2, allow_nan=False, default=lambda x: x.item()),
        encoding="utf8",
    )


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def validate(frame):
    missing = sorted(set(FEATURES) - set(frame))
    extra = sorted(set(frame) - set(FEATURES))
    if missing or extra or frame.columns.duplicated().any():
        raise ValueError(f"Feature mismatch. Missing {missing}, unexpected {extra}.")
    try:
        x = frame[FEATURES].apply(pd.to_numeric, errors="raise").astype("float64")
    except (ValueError, TypeError) as e:
        raise ValueError("Each feature needs a numeric value.") from e
    if not len(x) or not np.isfinite(x.to_numpy()).all():
        raise ValueError("Each transaction needs 30 finite feature values.")
    if (x[["Amount", "Time"]] < 0).any().any():
        raise ValueError("Time and Amount must be nonnegative.")
    if (x.abs() > 1e30).any().any():
        raise ValueError("Feature exceeds supported numerical range.")
    return x
