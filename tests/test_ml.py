import numpy as np
import pandas as pd
import pytest
from ml.common import ROOT, ART, MET, FEATURES, validate, read
from ml.inference import load, scores, explain, categories


def test_split_integrity():
    hashes = set()
    last = -1
    rows = 0
    for name in ("train", "validation", "test"):
        d = pd.read_csv(ROOT / f"data/splits/{name}.csv")
        ids = set(pd.util.hash_pandas_object(d[FEATURES], index=False).tolist())
        assert len(ids) == len(d) and not ids.intersection(hashes)
        assert d.Time.min() > last and d.Class.nunique() == 2
        hashes.update(ids)
        rows += len(d)
        last = d.Time.max()
    q = read(MET / "data_quality.json")
    assert rows == q["rows"] - q["duplicate_rows"]


def sample():
    return pd.read_csv(ROOT / "data/demo/inputs/mixed_test.csv")[FEATURES]


def test_schema_order():
    d = sample()
    b = load()
    np.testing.assert_allclose(scores(b, d), scores(b, d[d.columns[::-1]]))
    assert list(validate(d)) == FEATURES


@pytest.mark.parametrize("bad", ["Class", "missing", "nan", "inf", "text", "negative"])
def test_reject_bad(bad):
    d = sample()
    if bad == "Class":
        d["Class"] = 0
    elif bad == "missing":
        d = d.drop(columns="Time")
    elif bad == "negative":
        d["Amount"] = -1
    else:
        d["V4"] = {"nan": np.nan, "inf": np.inf, "text": "invalid"}[bad]
    with pytest.raises(ValueError):
        validate(d)


def test_reload_and_bounds():
    d = sample()
    b = load()
    p = scores(b, d)
    np.testing.assert_allclose(p, scores(load(), d))
    assert ((p >= 0) & (p <= 1)).all()
    assert set(categories(p, b["limits"])) <= set(["Low", "Medium", "High", "Critical"])
    assert (
        b["pipeline"].named_steps["scale"].n_samples_seen_
        == read(MET / "data_quality.json")["splits"][0]["rows"]
    )


def test_official_counts():
    d = pd.read_csv(ROOT / "data/splits/test.csv")
    b = load()
    p = scores(b, d[FEATURES])
    pred = p >= b["threshold"]
    m = read(ART / "model_metrics.json")
    assert int((pred & (d.Class == 1)).sum()) == m["tp"]
    assert int((pred & (d.Class == 0)).sum()) == m["fp"]
    assert m["n"] == len(p)
    np.testing.assert_allclose(
        p, pd.read_csv(MET / "test_predictions.csv").score, atol=1e-12
    )


def test_shap_additivity():
    d = sample().iloc[:7]
    b = load()
    ex = explain(b, d)
    pipe = b["pipeline"]
    if hasattr(pipe, "decision_function"):
        expected = pipe.decision_function(d)
    elif pipe[-1].__class__.__name__.startswith("XGB"):
        expected = pipe[-1].predict(pipe[0].transform(d), output_margin=True)
    elif pipe[-1].__class__.__name__.startswith("LGB"):
        expected = pipe[-1].predict(pipe[0].transform(d), raw_score=True)
    else:
        expected = pipe.predict_proba(d)[:, 1]
    np.testing.assert_allclose(
        ex.base_values + ex.values.sum(axis=1), expected, atol=3e-5
    )
