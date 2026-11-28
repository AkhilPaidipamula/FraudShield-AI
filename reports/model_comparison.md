# Validation benchmarks

The first 60% of the chronological validation window ranks models by average precision. The selected classifier is **Weighted logistic** with AP 0.8257. AP measures retrieval across thresholds. The table uses raw classifier cutoff 0.5, except Isolation Forest, which uses its training contamination cutoff. Confusion counts here precede calibration and threshold selection.

| model                      |   average_precision |   precision |   recall |      f1 |   roc_auc |    tn |   fp |   fn |   tp |   train_seconds |   ms_per_row |
|:---------------------------|--------------------:|------------:|---------:|--------:|----------:|------:|-----:|-----:|-----:|----------------:|-------------:|
| Weighted logistic          |             0.82572 |     0.04232 |  0.87097 | 0.08072 |   0.96841 | 24890 |  611 |    4 |   27 |         0.42983 |      5e-05   |
| Random forest              |             0.82415 |     0.78125 |  0.80645 | 0.79365 |   0.97507 | 25494 |    7 |    6 |   25 |         9.98612 |      0.00129 |
| XGBoost                    |             0.81877 |     1       |  0.64516 | 0.78431 |   0.96981 | 25501 |    0 |   11 |   20 |         0.95733 |      0.00022 |
| Undersampling              |             0.81757 |     0.2549  |  0.83871 | 0.39098 |   0.96948 | 25425 |   76 |    5 |   26 |         0.00652 |      3e-05   |
| XGBoost weight comparison  |             0.81383 |     0.85185 |  0.74194 | 0.7931  |   0.96743 | 25497 |    4 |    8 |   23 |         0.92497 |      0.00023 |
| Oversampling               |             0.78276 |     0.34211 |  0.83871 | 0.48598 |   0.96844 | 25451 |   50 |    5 |   26 |         0.41972 |      4e-05   |
| LightGBM                   |             0.78148 |     0.31646 |  0.80645 | 0.45455 |   0.96447 | 25447 |   54 |    6 |   25 |         1.73947 |      0.00167 |
| SMOTE                      |             0.75772 |     0.38806 |  0.83871 | 0.53061 |   0.96237 | 25460 |   41 |    5 |   26 |         0.33313 |      4e-05   |
| Logistic regression        |             0.67589 |     0.72222 |  0.41935 | 0.53061 |   0.96909 | 25496 |    5 |   18 |   13 |         0.19498 |      4e-05   |
| Top 15 feature ablation    |             0.66517 |     0.70588 |  0.3871  | 0.5     |   0.95665 | 25496 |    5 |   19 |   12 |         0.1296  |      6e-05   |
| LightGBM weight comparison |             0.42865 |     0.48485 |  0.51613 | 0.5     |   0.72859 | 25484 |   17 |   15 |   16 |         1.5827  |      0.0014  |
| Decision tree              |             0.32103 |     0.02758 |  0.74194 | 0.05318 |   0.79406 | 24690 |  811 |    8 |   23 |         5.75778 |      5e-05   |
| Isolation forest (anomaly) |             0.03288 |     0       |  0       | 0       |   0.91346 | 25425 |   76 |   31 |    0 |         0.52798 |      0.00213 |
| Dummy prior                |             0.00121 |     0       |  0       | 0       |   0.5     | 25501 |    0 |   31 |    0 |         0.0296  |      1e-05   |

Class weights preserve all genuine records while changing the margin learned for fraud. Undersampling trades training speed for less coverage of genuine activity. Random oversampling repeats observed frauds. SMOTE interpolates training vectors, whose underlying PCA meanings are unavailable. The boosting weight comparisons isolate the weight change at otherwise identical settings. The top-15 feature ablation and dummy prior are diagnostics. Isolation Forest fits genuine training rows alone. It ranks by negative score_samples and has no supervised fraud target. It is reported separately from deployable classifier candidates.

CV uses a seeded, class-stratified 40% subsample of training rows sorted back into elapsed-time order. Each tree ensemble gets three Optuna trials across two expanding windows grouped by distinct timestamp. The chosen settings are refit on the full training window. All trial settings and fold APs are in metrics/tuning.json.
