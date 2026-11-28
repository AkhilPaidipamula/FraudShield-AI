import pandas as pd
from ml.common import *


def main():
    m = read(ART / "model_metrics.json")
    meta = read(ART / "model_metadata.json")
    q = read(MET / "data_quality.json")
    c = pd.read_csv(MET / "comparison.csv")
    dest = ROOT / "reports"

    def write(name, txt):
        (dest / name).write_text(txt, encoding="utf8")

    write(
        "model_comparison.md",
        f"""# Validation benchmarks

The first 60% of the chronological validation window ranks models by average precision. The selected classifier is **{meta["name"]}** with AP {c.loc[c.model == meta["name"], "average_precision"].iloc[0]:.4f}. AP measures retrieval across thresholds. The table uses raw classifier cutoff 0.5, except Isolation Forest, which uses its training contamination cutoff. Confusion counts here precede calibration and threshold selection.

{c[["model", "average_precision", "precision", "recall", "f1", "roc_auc", "tn", "fp", "fn", "tp", "train_seconds", "ms_per_row"]].round(5).to_markdown(index=False)}

Class weights preserve all genuine records while changing the margin learned for fraud. Undersampling trades training speed for less coverage of genuine activity. Random oversampling repeats observed frauds. SMOTE interpolates training vectors, whose underlying PCA meanings are unavailable. The boosting weight comparisons isolate the weight change at otherwise identical settings. The top-15 feature ablation and dummy prior are diagnostics. Isolation Forest fits genuine training rows alone. It ranks by negative score_samples and has no supervised fraud target. It is reported separately from deployable classifier candidates.

CV uses a seeded, class-stratified 40% subsample of training rows sorted back into elapsed-time order. Each tree ensemble gets three Optuna trials across two expanding windows grouped by distinct timestamp. The chosen settings are refit on the full training window. All trial settings and fold APs are in metrics/tuning.json.
""",
    )
    write(
        "model_card.md",
        f"""# Model card | {meta["name"]}

**Intended use.** Prioritize transactions for analyst review on this anonymized feature schema. Binary labels describe recorded outcomes. Customer identity, merchant, geography and specific fraud mechanisms are unavailable.

**Inputs.** Time in elapsed seconds, V1–V28 and Amount in original dataset units. A training-only StandardScaler transforms all 30 variables. Deterministic seed {meta["seed"]}. Model version {meta["version"]}. The raw SHA-256 and run-specific dependency versions are in ml/artifacts/model_metadata.json.

**Operating point.** Fit sigmoid calibration on raw log-odds from the earlier validation block after ranking models there. Choose the threshold on the later validation block that minimizes one review unit per false alert plus ten per missed fraud, an illustrative assumption. Break ties in favor of the higher cutoff. Fixed threshold **{m["threshold"]:.8f}**. The 0–100 score is 100 times the calibrated output. Medium begins halfway to the decision cutoff, high begins at the cutoff, and critical begins halfway from it to one. The three display boundaries are configurable in decision_threshold.json. Calibration and ranking share validation observations, and the validation blocks have few frauds. Check reliability on new labeled data before assigning operational probabilities.

**Interpretability.** Mean absolute SHAP values are computed on 256 seeded training examples. Individual explanations show signed contributions to the base classifier output (log-odds for logistic/boosted models, probability for sklearn classification trees). The sigmoid calibration is applied afterwards. Correlated variables can share influence. No causal interpretation is available.

**Limitations.** This is a two-day historical dataset with {m["tp"] + m["fn"]} retained frauds in the final window. Different transaction environments, PCA mappings or currencies need independent validation. Predictions cannot recover real customer information. Live application records have no ground truth unless a verified demo label is explicitly joined.
""",
    )
    write(
        "model_evaluation.md",
        f"""# Final test evaluation

After freezing model, calibration and cutoff, scored all {m["n"]:,} held-out transactions. Of {m["tp"] + m["fn"]} known frauds, {m["tp"]} were flagged and {m["fn"]} were missed. Of {m["tn"] + m["fp"]:,} legitimate transactions, {m["tn"]:,} were cleared and {m["fp"]} were flagged.

{pd.Series(m, name="value").to_frame().to_markdown()}

Always predicting legitimate would achieve {(m["tn"] + m["fp"]) / m["n"]:.2%} accuracy on this split while detecting zero fraud. Average precision weights precision by each recall increment. PR AUC uses trapezoidal integration. The Brier score measures squared probability error. Test latency is amortized bulk time including artifact loading and validation on the execution machine, not interactive response time. See figures/test_performance.png and figures/validation_curves.png.
""",
    )


if __name__ == "__main__":
    main()
