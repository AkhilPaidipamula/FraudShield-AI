# Executed test results

| Verification | Observed result |
|---|---|
| Python suite from a fresh installation | 23 passed, two test-client dependency deprecation warnings |
| Next.js build with TypeScript checks | Passed |
| Chromium registration and protected routes | Passed |
| Real single-row inference, SHAP, ground-truth reveal and PDF download | Passed |
| Curated test laboratory and invalid schema feedback | Passed |
| Batch CSV upload, results pagination, history export | Passed |
| Dashboard, model performance, monitoring, individual waterfall | Passed |
| Theme switching, mobile navigation, logout and subsequent login | Passed |
| Independent full training repeat | Same threshold, validation search results and held-out decisions |
| Seven saved notebooks | All validated as notebook format 4, with execution counts, real outputs and no error cells |

The standalone prediction CLI produced 90 true negatives, six true positives, four false negatives and zero false positives on the curated mixed demonstration. These are separate from the 42,561-row official final test results.

See TESTING.md for commands, coverage and environment limits. Windows-native execution and PostgreSQL integration remain unverified.
