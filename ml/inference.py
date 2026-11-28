import numpy as np
import joblib
import pandas as pd
from ml.common import ART, FEATURES, validate, read


def logits(p):
    p = np.clip(p, 1e-8, 1 - 1e-8)
    return np.log(p / (1 - p)).reshape(-1, 1)


def scores(bundle, frame):
    x = validate(frame)
    raw = bundle["pipeline"].predict_proba(x)[:, 1]
    return bundle["calibration"].predict_proba(logits(raw))[:, 1]


def categories(p, limits):
    return np.array(["Low", "Medium", "High", "Critical"])[
        np.searchsorted(limits, p, side="right")
    ]


def explain(bundle, frame):
    import shap

    pipe = bundle["pipeline"]
    model = pipe.named_steps["classifier"]
    x = pipe.named_steps["scale"].transform(validate(frame))
    if hasattr(model, "coef_"):
        explainer = shap.LinearExplainer(model, bundle["background"])
    else:
        explainer = shap.TreeExplainer(model)
    ex = (
        explainer(x, check_additivity=False)
        if not hasattr(model, "coef_")
        else explainer(x)
    )
    if ex.values.ndim == 3:
        ex = ex[:, :, 1]
    ex.feature_names = FEATURES
    ex.data = frame[FEATURES].to_numpy()
    return ex


def load():
    return joblib.load(ART / "fraud_detection_model.joblib")
