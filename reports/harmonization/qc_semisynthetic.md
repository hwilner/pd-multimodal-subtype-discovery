# Harmonization QC report — semi-synthetic stand-in (issue #17, demo track)

Pre/post-correction batch-effect diagnostics on the documented semi-synthetic stand-in (published summary statistics; **not real participant data** — see `docs/DATA_ACCESS.md`). Measured by `scripts/run_harmonization_qc.py`; QC reporting only, no method changes. The real-data QC report (Table 4 of `docs/RESULTS.md`) remains gated on #14 <- #9 <- #5.

| View | Features | eta^2 pre (mean/max) | eta^2 post (mean/max) | Shift pre (mean) | Shift post (mean) |
|---|---|---|---|---|---|
| clinical | 4 | 0.0438 / 0.0971 | 8.27e-32 / 1.53e-31 | 0.2837 | 3.66e-16 |
| imaging | 3 | 0.0319 / 0.0834 | 3.93e-32 / 6.54e-32 | 0.1935 | 2.69e-16 |
| datscan | 2 | 0.0279 / 0.0485 | 1.12e-31 / 1.96e-31 | 0.2479 | 4.03e-16 |
| csf | 3 | 0.0196 / 0.0456 | 2.83e-32 / 5.47e-32 | 0.2089 | 1.97e-16 |

Cohort-classification probe (5-fold stratified CV, seeded): accuracy 0.6667 pre -> 0.1667 post (chance 0.3333). Post-correction accuracy at or below chance is the expected signature of successful per-cohort moment equalization: each cohort's residual deviations are anti-correlated between CV train and test folds, so a probe that overfits training-fold noise is systematically wrong out-of-fold.

Planted-subtype contrast preservation (Cohen's d, 12 features): pre/post correlation 0.9975; 0 sign flips among 11 meaningful (|d| > 0.2) effects.
