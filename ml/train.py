"""Run from the root with python -m ml.train after prepare and eda."""

import os

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ["MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR"] = "false"
os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
import time
from datetime import datetime, timezone
from importlib.metadata import version
import joblib, mlflow, optuna
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.model_selection import TimeSeriesSplit
from sklearn import metrics as m
from sklearn.calibration import calibration_curve
from imblearn.under_sampling import RandomUnderSampler
from imblearn.over_sampling import RandomOverSampler, SMOTE
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from ml.common import *
from ml.inference import logits, scores, load, explain


def metrics(y, p, t):
    pred = p >= t
    tn, fp, fn, tp = map(int, m.confusion_matrix(y, pred, labels=[0, 1]).ravel())
    precision, recall, _ = m.precision_recall_curve(y, p)
    return dict(
        n=len(y),
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
        accuracy=m.accuracy_score(y, pred),
        precision=m.precision_score(y, pred, zero_division=0),
        recall=m.recall_score(y, pred),
        f1=m.f1_score(y, pred),
        roc_auc=m.roc_auc_score(y, p),
        average_precision=m.average_precision_score(y, p),
        pr_auc=m.auc(recall, precision),
        fpr=fp / (fp + tn),
        fnr=fn / (fn + tp),
        balanced_accuracy=m.balanced_accuracy_score(y, pred),
        mcc=m.matthews_corrcoef(y, pred),
        illustrative_cost=fp + 10 * fn,
    )


def estimator(kind, params):
    base = dict(random_state=SEED, n_jobs=2)
    if kind == "Random forest":
        return RandomForestClassifier(**base, **params, max_samples=0.5)
    if kind == "XGBoost":
        return XGBClassifier(
            **base, **params, tree_method="hist", eval_metric="logloss"
        )
    return LGBMClassifier(
        **base,
        **params,
        verbosity=-1,
        subsample_freq=1,
        deterministic=True,
        force_col_wise=True,
    )


def search_params(trial, kind):
    common = dict(
        n_estimators=trial.suggest_categorical("n_estimators", [50, 90]),
        max_depth=trial.suggest_categorical("max_depth", [3, 6, 10]),
    )
    if kind == "Random forest":
        return dict(
            **common,
            min_samples_leaf=trial.suggest_categorical("min_samples_leaf", [1, 3]),
            min_samples_split=trial.suggest_categorical("min_samples_split", [2, 6]),
            class_weight=trial.suggest_categorical(
                "class_weight", [None, "balanced_subsample"]
            ),
        )
    common["learning_rate"] = trial.suggest_categorical("learning_rate", [0.05, 0.12])
    if kind == "XGBoost":
        return dict(
            **common,
            subsample=trial.suggest_categorical("subsample", [0.8, 1.0]),
            colsample_bytree=trial.suggest_categorical("colsample_bytree", [0.7, 1.0]),
            reg_lambda=trial.suggest_categorical("reg_lambda", [1.0, 4.0]),
            scale_pos_weight=trial.suggest_categorical("scale_pos_weight", [1, 12, 50]),
        )
    return dict(
        **common,
        num_leaves=trial.suggest_categorical("num_leaves", [12, 30]),
        min_child_samples=trial.suggest_categorical("min_child_samples", [20, 65]),
        class_weight=trial.suggest_categorical("class_weight", [None, "balanced"]),
    )


def main():
    train = pd.read_csv(ROOT / "data/splits/train.csv")
    val = pd.read_csv(ROOT / "data/splits/validation.csv")
    cut = val.Time.iloc[int(0.6 * len(val))]
    v = val[val.Time < cut]
    policy = val[val.Time >= cut]
    x, y = train[FEATURES], train.Class
    scaler = StandardScaler().fit(x)
    xs = scaler.transform(x)
    vs = scaler.transform(v[FEATURES])
    rows = []
    candidates = {}
    curves = {}
    cv_rows = []
    mlflow.set_tracking_uri((ROOT / "reports/mlruns").as_uri())
    mlflow.set_experiment("FraudShield chronological benchmark")

    def record(name, model, tx=xs, ty=y, eligible=True, selector=None):
        start = time.perf_counter()
        model.fit(tx, ty)
        seconds = time.perf_counter() - start
        start = time.perf_counter()
        p = model.predict_proba(vs if selector is None else selector.transform(vs))[
            :, 1
        ]
        ms = (time.perf_counter() - start) * 1000 / len(v)
        report(name, p, seconds, ms, 0.5)
        if eligible:
            candidates[name] = model

    def report(name, p, seconds, ms, t):
        row = dict(
            model=name,
            train_seconds=seconds,
            ms_per_row=ms,
            threshold=t,
            **metrics(v.Class, p, t),
        )
        rows.append(row)
        curves[name] = p
        with mlflow.start_run(run_name=name):
            mlflow.log_params(dict(seed=SEED, partition="early_validation", model=name))
            mlflow.log_metrics({k: float(v) for k, v in row.items() if k != "model"})
        print(name, "AP", round(row["average_precision"], 4), flush=True)

    lr = lambda **kw: LogisticRegression(max_iter=350, random_state=SEED, **kw)
    record("Dummy prior", DummyClassifier(strategy="prior"), eligible=False)
    record("Logistic regression", lr())
    record("Weighted logistic", lr(class_weight="balanced"))
    for name, sampler in [
        ("Undersampling", RandomUnderSampler(sampling_strategy=0.1, random_state=SEED)),
        ("Oversampling", RandomOverSampler(sampling_strategy=0.1, random_state=SEED)),
        ("SMOTE", SMOTE(sampling_strategy=0.1, random_state=SEED)),
    ]:
        a, b = sampler.fit_resample(xs, y)
        record(name, lr(), a, b)
    sel = SelectKBest(f_classif, k=15).fit(xs, y)
    record(
        "Top 15 feature ablation", lr(), sel.transform(xs), eligible=False, selector=sel
    )
    record(
        "Decision tree",
        DecisionTreeClassifier(
            max_depth=6, min_samples_leaf=12, class_weight="balanced", random_state=SEED
        ),
    )
    # Bound compute using a deterministic, chronological training subsample for CV.
    subset = (
        train.groupby("Class", group_keys=False)
        .sample(frac=0.4, random_state=SEED)
        .sort_values("Time", kind="stable")
    )
    for kind in ["Random forest", "XGBoost", "LightGBM"]:

        def objective(trial):
            params = search_params(trial, kind)
            aps = []
            times = np.sort(subset.Time.unique())
            for ti, vi in TimeSeriesSplit(n_splits=2).split(times):
                a = subset[subset.Time.isin(times[ti])]
                b = subset[subset.Time.isin(times[vi])]
                local = Pipeline(
                    [
                        ("scale", StandardScaler()),
                        ("classifier", estimator(kind, params)),
                    ]
                )
                local.fit(a[FEATURES], a.Class)
                aps.append(
                    m.average_precision_score(
                        b.Class, local.predict_proba(b[FEATURES])[:, 1]
                    )
                )
            cv_rows.append(
                dict(
                    model=kind,
                    trial=trial.number,
                    fold_ap=aps,
                    mean_ap=np.mean(aps),
                    parameters=params,
                )
            )
            return np.mean(aps)

        study = optuna.create_study(
            direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED)
        )
        study.optimize(objective, n_trials=3)
        record(kind, estimator(kind, study.best_params))
        if kind in ["XGBoost", "LightGBM"]:
            par = study.best_params.copy()
            if kind == "LightGBM":
                par["class_weight"] = None if par["class_weight"] else "balanced"
            else:
                par["scale_pos_weight"] = 1 if par["scale_pos_weight"] != 1 else 12
            record(kind + " weight comparison", estimator(kind, par))
    save(MET / "tuning.json", cv_rows)
    start = time.perf_counter()
    iso = IsolationForest(
        n_estimators=60,
        max_samples=512,
        n_jobs=2,
        random_state=SEED,
        contamination=0.002,
    ).fit(xs[y == 0])
    duration = time.perf_counter() - start
    start = time.perf_counter()
    p = -iso.score_samples(vs)
    report(
        "Isolation forest (anomaly)",
        p,
        duration,
        (time.perf_counter() - start) * 1000 / len(v),
        -iso.offset_,
    )
    table = pd.DataFrame(rows).sort_values("average_precision", ascending=False)
    table.to_csv(MET / "comparison.csv", index=False)
    winner = next(n for n in table.model if n in candidates)
    pipe = Pipeline([("scale", scaler), ("classifier", candidates[winner])])
    cal = LogisticRegression(C=10, random_state=SEED).fit(
        logits(curves[winner]), v.Class
    )
    bundle = dict(
        pipeline=pipe, calibration=cal, background=xs[:: max(1, len(xs) // 100)][:100]
    )
    ps = scores(bundle, policy[FEATURES])
    prec, rec, ts = m.precision_recall_curve(policy.Class, ps)
    tp = np.rint(rec[:-1] * policy.Class.sum())
    fp = (
        np.rint(np.divide(tp, prec[:-1], out=np.zeros_like(tp), where=prec[:-1] > 0))
        - tp
    )
    cost = fp + 10 * (policy.Class.sum() - tp)
    idx = int(np.flatnonzero(cost == cost.min())[-1])
    threshold = float(ts[idx])
    limits = [threshold / 2, threshold, (1 + threshold) / 2]
    bundle.update(threshold=threshold, limits=limits)
    stamp = datetime.now(timezone.utc).isoformat()
    meta = dict(
        name=winner,
        version="fs-" + stamp[:19].replace(":", "").replace("-", ""),
        trained_at=stamp,
        required_features=FEATURES,
        sha256=read(MET / "data_quality.json")["sha256"],
        seed=SEED,
        validation_cut_seconds=int(cut),
        dependencies={
            k: version(k)
            for k in [
                "scikit-learn",
                "numpy",
                "pandas",
                "joblib",
                "shap",
                "lightgbm",
                "xgboost-cpu",
            ]
        },
    )
    bundle["version"] = meta["version"]
    joblib.dump(bundle, ART / "fraud_detection_model.joblib", compress=3)
    joblib.dump(scaler, ART / "preprocessing.joblib")
    joblib.dump(cal, ART / "calibration.joblib")
    np.testing.assert_allclose(
        scores(load(), policy[FEATURES].iloc[:50]),
        scores(bundle, policy[FEATURES].iloc[:50]),
        rtol=1e-12,
        atol=1e-15,
    )
    save(ART / "model_metadata.json", meta)
    save(
        ART / "feature_schema.json",
        dict(features=FEATURES, type="finite number", nonnegative=["Time", "Amount"]),
    )
    save(
        ART / "decision_threshold.json",
        dict(threshold=threshold, risk_boundaries=limits, cost_fn=10, cost_fp=1),
    )
    save(
        ROOT / "ml/configs/training.json",
        dict(
            seed=SEED,
            cv_folds=2,
            cv_trials=3,
            cv_training_fraction=0.4,
            train=0.70,
            validation=0.15,
            test=0.15,
            validation_selection_fraction=0.6,
        ),
    )
    # Open the final partition only after selection, calibration and policy freeze.
    test = pd.read_csv(ROOT / "data/splits/test.csv")
    start = time.perf_counter()
    p = scores(load(), test[FEATURES])
    elapsed = time.perf_counter() - start
    result = dict(
        **metrics(test.Class, p, threshold),
        threshold=threshold,
        brier=m.brier_score_loss(test.Class, p),
        test_ms_per_row=1000 * elapsed / len(test),
    )
    save(ART / "model_metrics.json", result)
    pd.DataFrame(dict(score=p, predicted=(p >= threshold).astype(int))).to_csv(
        MET / "test_predictions.csv", index=False
    )
    print("LOCKED TEST", winner, result, flush=True)
    charts(v, curves, table, test, p, ps, policy, ts, cost)
    train_ref = train[FEATURES].sample(n=4000, random_state=SEED).copy()
    train_ref["risk_score"] = scores(bundle, train_ref) * 100
    train_ref.to_csv(ART / "drift_reference.csv", index=False)
    import shap

    sample = train[FEATURES].sample(n=256, random_state=SEED)
    ex = explain(bundle, sample)
    importance = pd.Series(np.abs(ex.values).mean(axis=0), index=FEATURES).sort_values(
        ascending=False
    )
    importance.rename("mean_abs_shap").to_csv(
        ART / "feature_importance.csv", index_label="feature"
    )
    shap.plots.beeswarm(ex, show=False, max_display=12)
    plt.savefig(FIG / "shap_beeswarm.png", bbox_inches="tight", dpi=165)
    plt.close()
    shap.plots.bar(ex, show=False, max_display=12)
    plt.savefig(FIG / "shap_importance.png", bbox_inches="tight", dpi=160)
    plt.close()
    ex1 = explain(bundle, test.loc[test.Class == 1, FEATURES].iloc[:1])
    shap.plots.waterfall(ex1[0], show=False, max_display=10)
    plt.savefig(FIG / "shap_waterfall.png", bbox_inches="tight", dpi=165)
    plt.close()
    print("Verified serialization and SHAP", flush=True)


def charts(v, curves, table, test, p, ps, policy, ts, cost):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for name, q in curves.items():
        f, r, _ = m.roc_curve(v.Class, q)
        axes[0].plot(f, r, label=name)
        pp, rr, _ = m.precision_recall_curve(v.Class, q)
        axes[1].plot(rr, pp, label=name)
    axes[0].set(
        xlabel="False positive rate", ylabel="Recall", title="Early validation • ROC"
    )
    axes[1].set(
        xlabel="Recall",
        ylabel="Precision",
        title="Early validation • precision vs recall",
    )
    axes[1].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(FIG / "validation_curves.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 6))
    table.sort_values("average_precision").plot.barh(
        x="model", y="average_precision", ax=ax, legend=False
    )
    ax.set(xlabel="Average precision", ylabel="", title="Validation ranking")
    fig.tight_layout()
    fig.savefig(FIG / "comparison.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    axes = axes.ravel()
    t = read(ART / "decision_threshold.json")["threshold"]
    m.ConfusionMatrixDisplay.from_predictions(
        test.Class, p >= t, ax=axes[0], colorbar=False
    )
    axes[0].set_title("Final test • counts")
    m.RocCurveDisplay.from_predictions(test.Class, p, ax=axes[1])
    m.PrecisionRecallDisplay.from_predictions(test.Class, p, ax=axes[2])
    axes[3].plot(ts, cost)
    axes[3].axvline(t, color="red")
    axes[3].set(
        xlabel="Decision threshold",
        ylabel="FP + 10 × FN",
        title="Late validation • review cost",
        yscale="log",
    )
    obs, pred = calibration_curve(test.Class, p, n_bins=10, strategy="uniform")
    axes[4].plot(pred, obs, "o-")
    axes[4].plot([0, 1], [0, 1], "--")
    axes[4].set(
        xlabel="Mean calibrated score",
        ylabel="Observed fraud fraction",
        title="Final test • reliability",
    )
    axes[5].axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "test_performance.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
