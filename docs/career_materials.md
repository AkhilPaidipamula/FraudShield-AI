# Resume project

**FraudShield AI — Explainable Credit Card Fraud Detection**  
Python, scikit-learn, XGBoost, LightGBM, Optuna, SHAP, MLflow, FastAPI, SQLite, Next.js and TypeScript.

Developed a local fraud analyst application that combines time-ordered model evaluation with single and batch inference, signed feature contributions, user-scoped prediction history and reproducible test cases.

## Five ATS-friendly bullets

- Audited 284,807 credit card transactions, removed 1,081 duplicate rows from the modeling copy, and built chronological training, validation and test partitions.
- Compared seven model families and multiple imbalance strategies, including weighted logistic regression, SMOTE, random forest, XGBoost, LightGBM and an Isolation Forest anomaly experiment.
- Tuned tree ensembles with two-fold forward validation and Optuna, then selected weighted logistic regression by average precision and calibrated its review threshold using held-out validation scores.
- Detected 39 of 52 frauds on a 42,561-transaction chronological test set, achieving 75.0% recall, 50.65% precision and 0.7367 average precision with 38 false alerts.
- Integrated SHAP explanations and 10,000-row batch verification into a FastAPI and Next.js application with SQLite history, role-based access, local drift monitoring and CSV/PDF reporting.

## LinkedIn project announcement

I built FraudShield AI to answer two questions about a credit card fraud model: how many frauds does it catch, and what workload does it create for the analyst reviewing its alerts?

I worked with 284,807 anonymized transactions and evaluated the model on a later time window. Weighted logistic regression ranked just ahead of random forest on validation average precision. On the final 42,561 transactions, it flagged 39 real frauds and 38 legitimate transactions, while missing 13 frauds. Those four counts taught me more about the operating trade-off than the accuracy figure did.

The local application lets me score transactions, inspect SHAP explanations, reproduce false-positive and false-negative examples, and compare batch results with ground truth. I also added role-based access, audit history and drift monitoring. My next experiment would be validation on additional time periods with newly confirmed labels.

#MachineLearning #DataScience #FraudDetection #ExplainableAI #Python
