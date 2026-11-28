# Executive summary

FraudShield AI turns 30 anonymized numerical features into a review decision and an explanation. Using the last portion of a two-day historical dataset as a time-ordered holdout, the selected model caught **39 of 52 recorded frauds**. It also flagged **38 legitimate transactions**. An analyst reviewing all 77 flags in that window would find fraud in about half the alerts. Thirteen known frauds would remain outside the queue.

The decision rule gives missed fraud ten times the cost of an unnecessary review. That is an illustrative operating assumption. Its usefulness depends on the organization’s investigation capacity and actual loss profile. The project reports the total value of flagged transactions without converting that value into claimed savings.

A local analyst can score one row, upload a batch or run labeled holdout examples in a testing laboratory. Each saved result includes its model version, risk band, cutoff context and numerical explanation. Role-scoped access and audit events support a repeatable demonstration. The data covers only two historical days, and future performance requires additional labeled transactions with compatible features.
