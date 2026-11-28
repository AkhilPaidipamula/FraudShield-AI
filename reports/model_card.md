# Model card | Weighted logistic

**Intended use.** Prioritize transactions for analyst review on this anonymized feature schema. Binary labels describe recorded outcomes. Customer identity, merchant, geography and specific fraud mechanisms are unavailable.

**Inputs.** Time in elapsed seconds, V1–V28 and Amount in original dataset units. A training-only StandardScaler transforms all 30 variables. Deterministic seed 41. Model version fs-20261127T125434. The raw SHA-256 and run-specific dependency versions are in ml/artifacts/model_metadata.json.

**Operating point.** Fit sigmoid calibration on raw log-odds from the earlier validation block after ranking models there. Choose the threshold on the later validation block that minimizes one review unit per false alert plus ten per missed fraud, an illustrative assumption. Break ties in favor of the higher cutoff. Fixed threshold **0.01473351**. The 0–100 score is 100 times the calibrated output. Medium begins halfway to the decision cutoff, high begins at the cutoff, and critical begins halfway from it to one. The three display boundaries are configurable in decision_threshold.json. Calibration and ranking share validation observations, and the validation blocks have few frauds. Check reliability on new labeled data before assigning operational probabilities.

**Interpretability.** Mean absolute SHAP values are computed on 256 seeded training examples. Individual explanations show signed contributions to the base classifier output (log-odds for logistic/boosted models, probability for sklearn classification trees). The sigmoid calibration is applied afterwards. Correlated variables can share influence. No causal interpretation is available.

**Limitations.** This is a two-day historical dataset with 52 retained frauds in the final window. Different transaction environments, PCA mappings or currencies need independent validation. Predictions cannot recover real customer information. Live application records have no ground truth unless a verified demo label is explicitly joined.
