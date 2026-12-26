# Progression summary — semi-synthetic stand-in (issue #15, demo track)

Per-subtype SuStaIn event orderings and stage distributions on the documented semi-synthetic stand-in (published summary statistics; **not real participant data** — see `docs/DATA_ACCESS.md`). Measured by `scripts/run_progression_summary.py`, which re-runs the deterministic committed pipeline and **refuses to write** if the recomputed headline metrics diverge from `reports/subtyping_summary.json` (SuStaIn log-likelihood at 1e-9 for the documented last-ULP BLAS drift; SuStaIn-vs-consensus ARI at 1e-12). This artifact is the committed source for the Paper 1 demo Figure 1 (`reports/paper1/make_figure1.py`). The real-data Figure 1 remains gated on #12 <- #6 <- #2 <- #5. Reporting only; no method changes.

**Recovered event orderings** (event position 1 = earliest abnormality; views per `pd_subtypes.amppd.FEATURE_SPECS`):

**Subtype 0 (n = 126, median stage 4.0)** — recovers the generator's planted sequence 0 (position Kendall tau 0.85; first-4 early-event overlap 4/4).

| Position | Feature | View |
|---|---|---|
| 1 | neg_caudate_sbr | datscan |
| 2 | mds_updrs3 | clinical |
| 3 | neg_putamen_sbr | datscan |
| 4 | rbd_screen | clinical |
| 5 | neg_putamen_vol | imaging |
| 6 | gds | clinical |
| 7 | neg_caudate_vol | imaging |
| 8 | neg_cortical_thick | imaging |
| 9 | neg_moca | clinical |
| 10 | p_tau | csf |
| 11 | alpha_syn_total | csf |
| 12 | neg_abeta | csf |

**Subtype 1 (n = 114, median stage 5.0)** — recovers the generator's planted sequence 1 (position Kendall tau 0.73; first-4 early-event overlap 4/4).

| Position | Feature | View |
|---|---|---|
| 1 | neg_abeta | csf |
| 2 | alpha_syn_total | csf |
| 3 | p_tau | csf |
| 4 | neg_moca | clinical |
| 5 | neg_cortical_thick | imaging |
| 6 | neg_caudate_vol | imaging |
| 7 | gds | clinical |
| 8 | neg_putamen_vol | imaging |
| 9 | rbd_screen | clinical |
| 10 | neg_putamen_sbr | datscan |
| 11 | mds_updrs3 | clinical |
| 12 | neg_caudate_sbr | datscan |

**Stage distributions** (subjects per SuStaIn stage):

| Stage | Subtype 0 | Subtype 1 |
|---|---|---|---|
| 0 | 11 | 1 |
| 1 | 11 | 4 |
| 2 | 7 | 9 |
| 3 | 15 | 20 |
| 4 | 21 | 16 |
| 5 | 12 | 23 |
| 6 | 13 | 21 |
| 7 | 17 | 10 |
| 8 | 11 | 6 |
| 9 | 5 | 3 |
| 10 | 1 | 1 |
| 11 | 2 | 0 |
| 12 | 0 | 0 |

**Planted-sequence recovery** (available because the stand-in generator is synthetic):

| Quantity | Value |
|---|---|
| Fitted-vs-planted label ARI | 0.918 |
| Subtype 0 position Kendall tau vs planted sequence 0 | 0.85 |
| Subtype 1 position Kendall tau vs planted sequence 1 | 0.73 |

Caveats: Demo-track dress rehearsal on the stand-in: planted-structure recovery under idealized conditions is a pipeline-validation property of the synthetic generator, not a Parkinson's disease finding. The simplified committed SuStaIn model estimates a single best event sequence per subtype and no sequence (positional) uncertainty; the positional-variance panels of the planned real-data Figure 1 are an issue #12 item.
