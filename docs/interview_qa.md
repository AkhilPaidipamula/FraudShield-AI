# 25 technical interview questions

1. **What does the classifier predict?** It predicts the supplied binary fraud label for one numerical transaction. It cannot identify a fraud mechanism or customer identity.
2. **What is one observation?** One transaction with elapsed Time, Amount and 28 anonymized PCA features. Class is the observed outcome.
3. **How rare is fraud?** The original CSV has 492 frauds among 284,807 rows, about 0.173%. Random guessing can achieve high accuracy simply by favoring the majority.
4. **How were duplicates handled?** The source remains intact. The modeling copy removes 1,081 exact duplicate rows and checks for conflicting labels on identical input vectors before splitting.
5. **Why use elapsed time for splitting?** The experiment asks how a model trained on earlier transactions performs on later ones. Equal timestamps remain together.
6. **How did you prevent target leakage?** A fixed list of 30 named features excludes Class and transaction_id. Unknown or missing fields fail schema validation.
7. **Why standardize PCA features?** PCA transformations need not have unit variance. Standardization also aligns Amount and Time with the other predictors for regularized logistic regression.
8. **Where is preprocessing fitted?** The final scaler sees training rows only. Each CV fold fits its own scaler. Validation, test and inference reuse the fitted transformation.
9. **Why keep outliers?** Rare fraud can produce extreme inputs, and unusual legitimate purchases also occur. Removing extremes solely by magnitude could remove both.
10. **What imbalance strategies did you compare?** Weighted losses, random under/oversampling, SMOTE, booster weighting and threshold adjustment. Sampling runs only within training data.
11. **What is the downside of SMOTE here?** Interpolated numerical vectors may lack a meaningful transaction interpretation. It also shifts the training prior, so validation on the original distribution is essential.
12. **How did hyperparameter optimization respect time?** Two expanding folds use disjoint timestamp groups from the training window. Three seeded Optuna trials per tree ensemble bound CPU cost.
13. **How did you evaluate Isolation Forest?** It learned genuine training rows and ranked validation transactions by negative score_samples. Its contamination cutoff produced diagnostic labels.
14. **Why use average precision?** It measures precision at successive recall gains and focuses on retrieving rare positives. It makes alert quality visible across cutoffs.
15. **How does PR AUC differ from average precision?** Here PR AUC uses trapezoidal integration between curve points. Average precision uses stepwise weighting by recall increments.
16. **Why did logistic regression win?** Weighted logistic achieved 0.8257 early-validation AP. Random forest reached 0.8241. The small gap and only 31 validation positives limit confidence in the ranking.
17. **How did you calibrate the score?** A sigmoid maps the fitted classifier’s raw log-odds to validation labels on the earlier validation block. The untouched test window provides the final reliability check.
18. **How was the cutoff chosen?** The later validation block minimized FP + 10 × FN. That modeled cost ratio is an explicit assumption. Different review costs require another validation study.
19. **Explain precision and recall with your own results.** Of 77 alerts, 39 were real frauds, giving 50.65% precision. Of 52 actual frauds, 39 were detected, giving 75% recall.
20. **How does SHAP relate to the displayed score?** SHAP reconstructs the underlying classifier output around a background baseline. The risk score includes a later sigmoid calibration step.
21. **Why can’t you explain what V14 means?** The source omits the original PCA variable mapping. A contribution can describe a numerical effect on output, without naming a merchant behavior.
22. **How does a batch failure affect history?** Validation checks schema and size first. Chunk results and batch totals share one database transaction, so a scoring failure rolls back the incomplete batch.
23. **How is account access restricted?** The API checks the current user, session and role. Prediction retrieval and exports filter by owner. Public signup always creates an analyst.
24. **What does drift monitoring establish?** PSI compares recent feature and score distributions against training reference bins. A shift suggests investigation. Measuring precision or recall requires actual fraud labels.
25. **How would you test on another dataset?** Obtain transactions with the same ordered feature definitions, units and PCA basis. Score without labels, match independent ground truth afterwards and report confusion counts and ranking metrics. An unrelated 30-column CSV does not establish compatibility.
