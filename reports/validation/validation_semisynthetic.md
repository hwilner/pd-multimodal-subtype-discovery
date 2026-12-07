# Cross-cohort reproducibility validation report — semi-synthetic stand-in (issue #18, demo track)

Verdicts of the proposed reproducibility decision rule (`docs/REPRODUCIBILITY_THRESHOLDS.md` — **PROPOSAL, pending owner adoption**) applied to the committed semi-synthetic stand-in run (published summary statistics; **not real participant data** — see `docs/DATA_ACCESS.md`). Measured by `scripts/run_validation.py`, which re-runs the deterministic committed pipeline, refuses to write if the recomputed headline metrics diverge from `reports/subtyping_summary.json`, and requires every verdict input to sit at least 1e-6 from its decision boundary so last-ULP drift cannot flip a verdict. The real-data validation report (Table 7 of `docs/RESULTS.md`) remains gated on #11 <- #7 <- #4 <- #2 <- #5.

Thresholds version: `docs/REPRODUCIBILITY_THRESHOLDS.md` — PROPOSAL - pending owner adoption; amendment history: 2026-11-27 initial proposal (automation run).

| Held-out cohort | n | Assignment ARI | Signature corr per subtype | Min signature corr | Verdict | Pattern |
|---|---|---|---|---|---|---|
| PDBP | 80 | 0.950 | S0 0.9974 / S1 0.9974 | 0.9974 | replicated | concordant |
| BioFIND | 80 | 1.000 | S0 0.9897 / S1 0.9897 | 0.9897 | replicated | concordant |

Overall claim rule (every held-out cohort must reach 'replicated'): **supported on the stand-in** — expected ceiling behaviour with planted structure, not a real-data finding.

Soft-assignment confidence (`predict_proba`; *diagnostic, not a gate* — it does not enter the verdict):

| Held-out cohort | Mean | Median | Frac >= 0.9 | Frac <= 0.6 |
|---|---|---|---|---|
| PDBP | 0.773 | 0.803 | 0.0000 | 0.0375 |
| BioFIND | 0.785 | 0.805 | 0.0000 | 0.0375 |

Label matching: Assignment ARI is computed against the stand-in's planted subtype labels (available because the generator is synthetic). The real-data contract reference is an independent re-clustering of the held-out cohort; the planted-label reference is the stand-in's upper bound on that quantity. Signature label matching is the greedy maximum-correlation match implemented by pd_subtypes.reproducibility.subtype_signature_correlation.

Caveats: ceiling check only - planted structure under idealized conditions; not calibration and not a real-data finding. Missing cohorts: LCC (absent from the stand-in generator; present in the real-data Table 7 contract of docs/RESULTS.md).
