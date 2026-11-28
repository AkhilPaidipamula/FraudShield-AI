# Final test evaluation

After freezing model, calibration and cutoff, scored all 42,561 held-out transactions. Of 52 known frauds, 39 were flagged and 13 were missed. Of 42,509 legitimate transactions, 42,471 were cleared and 38 were flagged.

|                   |           value |
|:------------------|----------------:|
| n                 | 42561           |
| tn                | 42471           |
| fp                |    38           |
| fn                |    13           |
| tp                |    39           |
| accuracy          |     0.998802    |
| precision         |     0.506494    |
| recall            |     0.75        |
| f1                |     0.604651    |
| roc_auc           |     0.977343    |
| average_precision |     0.736741    |
| pr_auc            |     0.745496    |
| fpr               |     0.000893928 |
| fnr               |     0.25        |
| balanced_accuracy |     0.874553    |
| mcc               |     0.615783    |
| illustrative_cost |   168           |
| threshold         |     0.0147335   |
| brier             |     0.000434105 |
| test_ms_per_row   |     0.000334222 |

Always predicting legitimate would achieve 99.88% accuracy on this split while detecting zero fraud. Average precision weights precision by each recall increment. PR AUC uses trapezoidal integration. The Brier score measures squared probability error. Test latency is amortized bulk time including artifact loading and validation on the execution machine, not interactive response time. See figures/test_performance.png and figures/validation_curves.png.
