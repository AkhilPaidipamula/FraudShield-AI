# FraudShield AI | Development and verification

The attached creditcard.csv supplies all training, evaluation and demo transactions. The trained application identifies rows whose numerical patterns warrant fraud review. It cannot identify a cardholder or infer how a fraud was committed.

## Phase-by-phase execution

| Phase | Work completed | Inspect the result |
|---|---|---|
| 1. Understand the dataset | Validated 284,807 rows, 31 columns, no missing cells, 492 frauds and 1,081 exact duplicate rows | reports/data_quality_report.md |
| 2. Split chronologically | Retained distinct feature vectors, kept equal timestamps together and isolated the final time block | data/splits/ and reports/metrics/data_quality.json |
| 3. Explore training rows | Compared amount, time, class balance, correlations, feature distributions and outliers | reports/eda_report.md and notebook 02 |
| 4. Preprocess | Fit standardization on 198,607 training rows and compared a top-15 feature ablation | ml/artifacts/preprocessing.joblib and notebook 03 |
| 5. Address imbalance | Compared class weighting, under/oversampling, SMOTE, booster weights and threshold adjustment | reports/model_comparison.md |
| 6. Train | Evaluated dummy, logistic regression, decision tree, random forest, XGBoost, LightGBM and Isolation Forest | reports/metrics/comparison.csv and local MLflow records |
| 7. Tune | Executed nine Optuna trials with two forward folds per trial across three tree ensembles | reports/metrics/tuning.json |
| 8. Select and evaluate | Ranked candidates on early validation AP. Locked the cutoff before opening the final evaluation partition | reports/model_evaluation.md |
| 9. Score risk | Calibrated weighted logistic output on early validation. Minimized an illustrative 10:1 miss-to-false-alert cost on later validation | ml/artifacts/decision_threshold.json |
| 10. Explain | Computed global and individual SHAP values, summary, beeswarm and waterfall plots | reports/figures/ and notebook 07 |
| 11. Serialize | Saved the complete inference bundle and compared reloaded outputs against in-memory outputs | ml/artifacts/ and tests/test_ml.py |
| 12. Generate test cases | Created separate inference and ground-truth CSVs from the final test partition | data/demo/ |
| 13. Build database | Added seven related tables, foreign keys, indexes and an initial Alembic migration | backend/app/db.py and backend/migrations/ |
| 14. Authenticate | Implemented three roles, Argon2id, JWT access tokens, refresh rotation, session revocation and local admin recovery | SECURITY.md |
| 15. Serve predictions | Connected live inference, testing, analytics, history, reports, monitoring and account management to FastAPI | docs/API.md |
| 16. Build analyst workspace | Connected Next.js pages to the running API. Tested the primary workflow in Chromium and captured the actual views | frontend/, screenshots/ and TESTING.md |

## Model selection and final decision

The 25,532-row early validation block contained 31 frauds. Weighted logistic regression earned average precision **0.8257**, narrowly ahead of random forest **0.8241** and XGBoost **0.8188**. The 17,026-row later validation block contained 24 frauds and set the decision threshold at **0.01473351**, or **1.473351 on the 0–100 score scale**. With so few positive examples, the narrow ranking gap should not be interpreted as a general advantage of logistic regression.

| Recorded class in the final 42,561 transactions | Predicted legitimate | Flagged for review |
|---|---:|---:|
| Legitimate | 42,471 | 38 |
| Fraud | 13 | 39 |

At this operating point, analysts would review 77 alerts, 39 of which were genuine frauds. Recall was **75.00%**, precision **50.65%**, F1 **0.6047**, ROC AUC **0.9773** and average precision **0.7367**. Test accuracy was 99.88%. An always-legitimate policy would already score about 99.88% accuracy and miss every fraud. The count of missed frauds and the workload created by false alerts are better ways to interpret this result.

## Practical test cases

| Fixture | Source rows and intended use | Observed result |
|---|---|---|
| legitimate_test.csv | 50 known legitimate test transactions | All 50 classified as legitimate |
| fraud_test.csv | 20 known fraudulent test transactions | 13 flagged and seven missed |
| mixed_test.csv | Ten fraudulent and 90 legitimate transactions | Six flagged, 96 correct predictions |
| bulk_test.csv | Seeded 10,000-row sample with 12 known frauds | 18 flagged, 9,992 correct predictions |
| false_positive.csv | HOLD-002600, legitimate, amount 3,758.25 | Flagged at 39.21 / 100 |
| false_negative.csv | HOLD-003273, fraud, amount 2.47 | Missed at 0.0298 / 100 |
| low_value_fraud.csv | HOLD-006217, fraud, amount 0 | Flagged |
| high_value_legitimate.csv | HOLD-032581, legitimate, amount 25,691.16 | Flagged in error |

The high-value legitimate case demonstrates a genuine failure. Predictions in the small files can be compared by transaction_id. The same held-out row may appear in multiple demonstration files. Invalid fixtures are copies with a missing feature, a null, a nonnumeric value, or deliberately malformed CSV syntax. They exercise validation only.

## Interpretation and limitations

Flagged transaction value is the sum of the Amount field for flagged predictions. It does not estimate money saved. The amount unit is preserved. Risk scores are calibrated on a small historical window. The bands are review aids derived from the validation-selected cutoff. A high score alone cannot establish fraud. The historical Time feature measures elapsed seconds, which shifts across chronological windows and can dominate a drift alert. Repeated tests add repeated scoring events to local history.

Testing covered SQLite, the API, the built Next.js application and a real Chromium browser on Linux. Windows setup and optional PostgreSQL instructions are included. A native Windows run and a live PostgreSQL run remain unverified. No additional external transaction dataset was evaluated. New raw bank records would need the same PCA representation and independent labels to support a meaningful external evaluation.

## Next experiments

Evaluate several independent future windows, estimate uncertainty in recall and precision using more fraud cases, and obtain a documented review cost before choosing a business threshold. Compare calibration methods on a larger calibration sample. Add analyst-confirmed outcomes and monitor delayed precision and recall when such labels become available.
