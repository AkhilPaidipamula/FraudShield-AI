# Dataset audit

The supplied file contains 284,807 transactions and 30 numerical inputs. Class is the binary target. Fraud represents 0.1727% of rows. There are no missing or infinite cells, negative amounts or negative times. Raw amount ranges from 0.00 to 25,691.16, with median 22.00.

The modeling copy drops 1,081 repeated rows. Identical feature vectors with conflicting labels would halt the pipeline. All rows sharing a timestamp stay in one partition. Absolute source times identify the two-day observation window, so model performance on future periods needs fresh labels.

| partition   |   rows |   frauds |   time_min |   time_max |
|:------------|-------:|---------:|-----------:|-----------:|
| train       | 198607 |      366 |          0 |     132905 |
| validation  |  42558 |       55 |     132906 |     151319 |
| test        |  42561 |       52 |     151320 |     172792 |

Only the training partition informs exploratory figures, scaling and resampling. Class and demonstration IDs are excluded from the input contract. Labels are used for split counts as a feasibility check. Full column types and descriptive statistics are in metrics/raw_columns.csv. SHA-256: 76274b691b16a6c49d3f159c883398e03ccd6d1ee12d9d8ee38f4b4b98551a89.
