# Family-held-out routing check

Reusing the 192 development decisions, hold out each of the 16 templates once and fit on the other 15. No labels from the target family enter that fold's fitting. The earlier audit has been seen, so this is an exploratory robustness check, not a fresh test set. Shared comparative language also limits independence. Run python routing_cv.py to reproduce all folds.

| Estimator | Brier score, lower is better |
|---|---:|
| Fixed half | 0.2500 |
| Smoothed training error prevalence | 0.2036 |
| Smoothed error by first answer | 0.2004 |
| Balanced logistic model without intercept recalibration | 0.2568 |

The answer-based estimate adds 24 pseudo-observations distributed according to the training prevalence to each answer group. The improvement over the prevalence baseline is small. The logistic comparator differs from the original calibrated split model.

| Policy | Correct /192 | Total tokens |
|---|---:|---:|
| Never | 141 | 10,193 |
| Always | 143 | 20,770 |
| Uniform draw | 144 | 12,839 |
| Review highest predicted risk | 140 | 12,840 |
| Review highest predicted gain | 139 | 12,842 |
| One-step policy gradient | 139 | 12,828 |

The four selective policies review three cases per held-out template. This assumes access to batches, not a streaming controller. The one-step full-information policy uses paired rewards, subtracting 0.05 for reassessment, and ranks actions by policy logit. It is a short-horizon baseline only. The random comparator uses one draw per fold. No evidence here warrants deploying learned routing. New domains, multiple draws and evaluation on live sequences are needed.
