# Results — PD Multimodal Subtype Discovery (Paper 1)

Results are reported as captioned, paper-style tables and figures. Tables 1–3
are **completed from the committed semi-synthetic validation run** in
`reports/` (a documented stand-in built from published summary statistics —
**not real participant data**; see `docs/DATA_ACCESS.md`). Tables 4–8 and
Figures 1–2 are **pre-registered placeholders**: their structure and the
metrics they will report are fixed here in advance, each linked to the issue
that authorizes filling it in. Table 9 records code-level validation.

## Completed results (semi-synthetic validation run)

**Table 1. Semi-synthetic cohort × view inventory and QC.** Per-view feature
matrices staged by `scripts/prepare_amppd.py --semi-synthetic` and validated
by the test suite (issue #2 acceptance-criteria rehearsal on the stand-in).
Source: `reports/qc_report_semisynthetic.csv`. No missing values and no
constant features in any cohort × view block.

| Cohort | View | Subjects | Features | Frac. missing | Constant features |
|---|---|---|---|---|---|
| PPMI | clinical | 80 | 4 | 0.0 | 0 |
| PPMI | imaging | 80 | 3 | 0.0 | 0 |
| PPMI | datscan | 80 | 2 | 0.0 | 0 |
| PPMI | csf | 80 | 3 | 0.0 | 0 |
| PDBP | clinical | 80 | 4 | 0.0 | 0 |
| PDBP | imaging | 80 | 3 | 0.0 | 0 |
| PDBP | datscan | 80 | 2 | 0.0 | 0 |
| PDBP | csf | 80 | 3 | 0.0 | 0 |
| BioFIND | clinical | 80 | 4 | 0.0 | 0 |
| BioFIND | imaging | 80 | 3 | 0.0 | 0 |
| BioFIND | datscan | 80 | 2 | 0.0 | 0 |
| BioFIND | csf | 80 | 3 | 0.0 | 0 |
| **Total** | **4 views** | **240** | **12** | **0.0** | **0** |

**Table 2. Recovered subtype counts by cohort (semi-synthetic).** SuStaIn
recovered k = 2 subtypes on the harmonized stand-in; per-cohort counts are
balanced and median assigned stage is identical across cohorts, as expected
for a stand-in with no cohort-specific prevalence. Source:
`reports/subtype_counts_by_cohort.csv`.

| Cohort | Subtype 0 | Subtype 1 | Median stage |
|---|---|---|---|
| PPMI | 36 | 44 | 5.0 |
| PDBP | 46 | 34 | 5.0 |
| BioFIND | 44 | 36 | 5.0 |

**Table 3. Subtyping run summary and cross-cohort transfer (semi-synthetic).**
Pipeline: harmonize → SuStaIn (train cohort PPMI) → multi-view consensus
comparator → nearest-centroid assignment to held-out cohorts. Source:
`reports/subtyping_summary.json`. Assignment ARI is against planted subtype
labels (available because the stand-in is synthetic). The modest
SuStaIn-vs-consensus ARI (0.41) is recorded honestly: the two methods recover
related but non-identical partitions on the stand-in — agreement
quantification on real data is pre-registered in Table 6 (issue #16), and the
divergence is itself a triangulation finding to revisit once #12/#10 land.

| Metric | Value |
|---|---|
| Subjects / features | 240 / 12 |
| Subtypes recovered (k) | 2 |
| SuStaIn log-likelihood | −4097.82 |
| SuStaIn vs. multi-view consensus ARI | 0.409 |
| PPMI → PDBP assignment ARI | 0.950 |
| PPMI → PDBP subtype-signature correlation | 0.997 |
| PPMI → BioFIND assignment ARI | 1.000 |
| PPMI → BioFIND subtype-signature correlation | 0.990 |

**Figure 1 (demo, semi-synthetic stand-in).** Subtype progression patterns:
per-subtype SuStaIn event orderings (ladders, coloured by view) and stage
distributions (histograms). Source:
[`reports/progression/progression_semisynthetic.json`](../reports/progression/progression_semisynthetic.json),
measured by `scripts/run_progression_summary.py` — the recomputed pipeline is
verified against `reports/subtyping_summary.json` and the script refuses to
write on divergence — and rendered deterministically by
`reports/paper1/make_figure1.py` →
[`reports/paper1/figure1_progression_demo.svg`](../reports/paper1/figure1_progression_demo.svg).
Semi-synthetic stand-in — **not real participant data**; the real-data
Figure 1 below remains an issue-gated placeholder. On the stand-in the two
recovered orderings reproduce the generator's planted axes (subtype 0,
n = 126, DaTscan/motor-first; subtype 1, n = 114, CSF/cognitive-first;
fitted-vs-planted label ARI 0.918; position Kendall tau 0.85 / 0.73;
first-4 early events 4/4 in both) — a pipeline-validation property of the
synthetic generator, not a PD finding. No positional-variance panels are
drawn: the simplified committed SuStaIn model estimates no sequence
uncertainty, so drawing them would be fabrication (they are an issue #12
item for the real-data model).

**Figure 2 (demo, semi-synthetic stand-in).** Cross-cohort subtype transfer:
assignment ARI against in-cohort labels and subtype-signature correlation for
each held-out cohort (train: PPMI), the two pre-registered reproducibility
metrics (`docs/METHODS.md`). Source:
[`reports/paper1/figure2_cross_cohort_demo.svg`](../reports/paper1/figure2_cross_cohort_demo.svg),
rendered deterministically from `reports/subtyping_summary.json` by
`reports/paper1/make_figures.py`. Semi-synthetic stand-in — **not real
participant data**; the real-data Figure 2 below remains an issue-gated
placeholder. No numeric pass/fail thresholds are drawn because none have been
pre-registered yet (they are fixed in issue #18).

Tables 1–3 and the demo figures are regenerated from the committed artifacts
with one command (`python reports/paper1/make_tables.py && python
reports/paper1/make_figures.py && python reports/paper1/make_figure1.py`;
see `reports/paper1/README.md`); byte-parity and artifact-consistency are
enforced by `tests/test_paper1_package.py` and
`tests/test_paper1_figure1.py` (issue #15, demo track). The Figure 1 source
artifact (`reports/progression/`) is regenerated by `python
scripts/run_progression_summary.py`, which re-runs the deterministic
committed pipeline and refuses to write on divergence from
`reports/subtyping_summary.json`.

**Table 3a. Harmonization QC on the semi-synthetic stand-in (issue #17,
demo track).** Pre/post-correction batch-effect diagnostics per view,
measured by `scripts/run_harmonization_qc.py` on the documented stand-in
(**not real participant data**). Sources:
`reports/harmonization/qc_semisynthetic.json` / `.md`; QC reporting only,
no method changes. The real-data QC report remains the pre-registered
Table 4 (issue-gated). Post-correction probe accuracy at/below chance is
the expected signature of successful per-cohort moment equalization
(train/test residual deviations are anti-correlated under CV).

| View | Features | Cohort eta^2 pre (mean/max) | Cohort eta^2 post (mean/max) | Mean cohort shift pre | post |
|---|---|---|---|---|---|
| clinical | 4 | 0.0438 / 0.0971 | 8.27e-32 / 1.53e-31 | 0.2837 | 3.66e-16 |
| imaging | 3 | 0.0319 / 0.0834 | 3.93e-32 / 6.54e-32 | 0.1935 | 2.69e-16 |
| datscan | 2 | 0.0279 / 0.0485 | 1.12e-31 / 1.96e-31 | 0.2479 | 4.03e-16 |
| csf | 3 | 0.0196 / 0.0456 | 2.83e-32 / 5.47e-32 | 0.2089 | 1.97e-16 |
| **Pooled probe** | 12 | cohort-classification accuracy **0.6667 pre -> 0.1667 post** (chance 0.3333) | | | |

Planted-subtype contrast preservation: Cohen's d pre/post correlation
**0.9975** across the 12 features, **0 sign flips** among the 11
meaningful (|d| > 0.2) effects — batch effects removed, biological
contrast retained.

**Table 3b. SuStaIn vs. multi-view consensus agreement on the
semi-synthetic stand-in (issue #16, demo track).** Measured by
`scripts/run_agreement.py`, which recomputes the deterministic pipeline
and **refuses to write** if the recomputed headline ARI diverges from
the committed `reports/subtyping_summary.json`. Sources:
`results/agreement/agreement_semisynthetic.json` and
`contingency_semisynthetic.csv` (**not real participant data**). The
real-data agreement analysis remains the pre-registered Table 6
(issue-gated). Discordant = labels disagree after optimal
maximum-overlap matching of the two solutions.

| Quantity | Value |
|---|---|
| SuStaIn vs. consensus ARI (overall) | 0.409 |
| ARI within PPMI / PDBP / BioFIND | 0.294 / 0.448 / 0.484 |
| Contingency (SuStaIn rows x consensus cols) | [[126, 0], [43, 71]] |
| Discordant subjects | 43 / 240 (17.9%) |
| Mean SuStaIn stage, concordant vs. discordant | 4.44 vs. 5.67 |
| Mean abs(z) profile, concordant vs. discordant | 0.879 vs. 0.641 |

The discordant minority is later-stage with weaker feature profiles —
the two methods diverge exactly where the stand-in's subtype signal is
least distinct, an interpretable triangulation pattern to revisit
against the real-data Table 6.

**Table 3c. Cross-cohort reproducibility verdicts on the semi-synthetic
stand-in (issue #18, demo track).** The proposed decision rule of
`docs/REPRODUCIBILITY_THRESHOLDS.md` (**PROPOSAL — pending owner
adoption**; amendment history: 2026-11-27 initial proposal) applied to
the committed stand-in run. Measured by `scripts/run_validation.py`,
which re-runs the deterministic committed pipeline, refuses to write if
the recomputed headline metrics diverge from
`reports/subtyping_summary.json` (ARI at 1e-12; mean signature
correlation at 1e-9 because of the documented last-ULP BLAS drift), and
requires every verdict input to sit at least 1e-6 from its decision
boundary so drift cannot flip a verdict. Sources:
`reports/validation/validation_semisynthetic.json` / `.md`
(**not real participant data**). On the stand-in the ARI reference is
the planted labels — the upper bound of the real-data contract's
independent re-clustering reference; LCC is absent from the stand-in
generator. Verdicts here are the documented **ceiling check**: planted
structure under idealized conditions must reach *replicated*; this is
not calibration and not a real-data finding. The real-data validation
report remains the pre-registered Table 7 (issue-gated).

| Held-out cohort | n | Assignment ARI | Signature corr per subtype | Min signature corr | Verdict (proposed rule) | Pattern |
|---|---|---|---|---|---|---|
| PDBP | 80 | 0.950 | S0 0.9974 / S1 0.9974 | 0.9974 | replicated | concordant |
| BioFIND | 80 | 1.000 | S0 0.9897 / S1 0.9897 | 0.9897 | replicated | concordant |

Overall claim rule (every held-out cohort must reach *replicated*):
**supported on the stand-in** — expected ceiling behaviour with planted
structure, not a real-data finding. Soft-assignment confidence
(`predict_proba`; *diagnostic, not a gate* — it does not enter the
verdict): mean / median 0.773 / 0.803 (PDBP) and 0.785 / 0.805
(BioFIND); fraction ≥ 0.9 is 0.0000 in both cohorts; fraction ≤ 0.6 is
0.0375 in both cohorts — confident-but-not-degenerate soft assignments,
consistent with a stand-in whose subtypes are separable but whose
borderline subjects carry real uncertainty.

## Pre-registered results (real-data, issue-gated)

**Table 4. Harmonization QC report (real AMP-PD data).** _Placeholder._ Rows:
cohort × view blocks (PPMI, PDBP, BioFIND, LCC); columns: n subjects,
n features, fraction missing, constant features, pre-/post-correction batch
diagnostics. Authorized by issues #9 → #14 → #17 (feature table → batch-effect
correction → QC report), gated on #5 (Tier 2 DUA) → #2.

**Table 5. SuStaIn subtype/stage solutions with cross-validated likelihood.**
_Placeholder._ Rows: candidate k; columns: CV log-likelihood, held-out
log-likelihood, selected k per the decision rule in `docs/METHODS.md`.
Authorized by issue #12 (under umbrella #4), after feature freeze #6.

**Table 6. SuStaIn vs. multi-view clustering agreement.** _Placeholder._
Columns: ARI, per-subtype confusion summary, interpretation per the
triangulation rule in `docs/METHODS.md`. Authorized by issue #16, after
#12 (SuStaIn) and #10 (multi-view comparator).

**Table 7. Cross-cohort reproducibility metrics.** _Placeholder._ Columns per
held-out cohort (PDBP, BioFIND, LCC): assignment ARI, subtype-signature
correlation, pass/fail against the pre-registered reproducibility thresholds.
Authorized by issue #18, via #7 → #11 (assignment model → held-out
application), feeding umbrella #3.

**Table 8. Paper 1 results package.** _Placeholder._ Released subtype
assignments CSV + assignment code (#8), figure panels (#15), manuscript
tables (#13), handoff summary for Papers 2–3 (#20), umbrella release and
writeup (#1).

**Figure 1 (planned).** Subtype progression patterns: per-subtype biomarker
event orderings with positional-variance diagrams from the selected SuStaIn
solution. Authorized by issues #12 → #15.

**Figure 2 (planned).** Cross-cohort reproducibility: assignment agreement and
signature correlations across held-out cohorts, with pre-registered
thresholds marked. Authorized by issues #18 → #15.

## Validation record

**Table 9. Test-suite validation record.** Cheap suite run per branch on every
programme visit. The 2026-11-02 row reproduces the record in the root
`results.md` (committed by a CI-hardening pass outside this programme).

| Date | Branch @ commit | Result | Wall clock | Environment |
|---|---|---|---|---|
| 2026-11-02 | main (CI-hardening pass) | 13 passed / 0 failed / 0 skipped | 6.6 s | Python 3.11, CPU |
| 2026-11-03 | main @ 1f92412 | **13 passed / 0 failed / 0 skipped** | 2.6 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-11-18 | main @ 14f212e + this change set | **23 passed / 0 failed / 0 skipped** | 2.0 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-11-22 | main @ 319e05f + this change set | **37 passed / 0 failed / 0 skipped** | 3.9 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-11-27 | main @ 9739d50 + this change set | **51 passed / 0 failed / 0 skipped** | 16.4 s | Python 3.11.2, CPU, numpy 2.4.6, pandas 3.1.1, scipy 1.17.1, scikit-learn 1.9.1, pytest 9.2.0 |
| 2026-11-27 (2nd) | main @ 1e7f7a2 + this change set | **72 passed / 0 failed / 0 skipped** | 4.4 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-12-03 | main @ 7c83203 | **72 passed / 0 failed / 0 skipped** | 3.85 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-12-07 | main @ ba451ba + this change set | **82 passed / 0 failed / 0 skipped** | 5.21 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-12-26 | main @ dfbe068 + this change set | **94 passed / 0 failed / 0 skipped** | 6.88 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |
| 2026-12-31 | main @ 35358bd + this change set | **103 passed / 0 failed / 0 skipped** | 6.52 s | Python 3.12.12, CPU, numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |

The 2026-11-27 run was executed in a fresh clone of the repository, and the
14 tests it added were verified to be able to fail (9 of them fail against the
pre-fix source). The committed semi-synthetic artifacts regenerated
byte-identically under this change set.

The second 2026-11-27 run (automation visit; reproducibility-thresholds
change set) was also executed in a fresh clone at `1e7f7a2`. The 21 tests it
added were verified able to fail (mutating the proposed ARI cutoff 0.5 → 0.6
fails the boundary test), and all committed semi-synthetic artifacts —
including `reports/subtyping_summary.json`, whose last-ULP drift is
environment-specific (see the root `results.md`) — regenerated
byte-identically in this environment (numpy 2.2.5).

The 2026-12-03 run (automation visit; verification-only — head and open
issue set unchanged since 2026-11-27, no change set) was executed on a
fresh codeload tarball of `7c83203` itself. All nine committed
semi-synthetic artifacts — `reports/subtyping_summary.json`,
`reports/subtype_counts_by_cohort.csv`, `reports/qc_report_semisynthetic.csv`,
`reports/harmonization/qc_semisynthetic.json` / `.md`,
`results/agreement/agreement_semisynthetic.json` / `contingency_semisynthetic.csv`,
`reports/paper1/tables_1_to_3_semisynthetic.md` and
`reports/paper1/figure2_cross_cohort_demo.svg` — regenerated byte-identically
in this environment (numpy 2.2.5). No scientific number was measured,
simulated, or estimated; this row is a code-level verdict only.

The 2026-12-07 run (automation visit; issue #18 demo-track
validation-report change set) was executed in a fresh clone at `ba451ba`
plus the change set. The 10 tests it added were verified able to fail
(flipping one verdict in the committed validation JSON fails 4 of them;
disabling the script's refuse-to-write guard fails the divergence test;
mutating a per-subtype value in Table 3c fails the doc-consistency test),
and all eleven committed semi-synthetic artifacts — the nine listed above
plus `reports/validation/validation_semisynthetic.json` / `.md` —
regenerated byte-identically in this environment (numpy 2.2.5). The new
report's verdicts are deterministic transforms of already-committed
metrics under the pre-registered proposed rule, labelled as a ceiling
check; no real-data number was measured, simulated, or estimated.
Post-push, a fresh codeload tarball of the pushed head `351db80` was
verified byte-identical to the working copy and re-ran the suite
(**82 passed / 0 failed / 0 skipped**, 5.86 s) with all eleven committed
artifacts regenerating byte-identically. The first push of the
machinery commit had omitted the test module and added a trailing
newline to the validation JSON — both caught by the mandatory post-push
tree diff and repaired immediately (`351db80`) before any verification
claim was recorded.

The 2026-12-26 run (automation visit; issue #15 demo-track progression
figure change set) was executed in a fresh clone at `dfbe068` plus the
change set. The 12 tests it added were verified able to fail (a one-byte
edit of the committed SVG fails the byte-parity test; perturbing the
committed summary's log-likelihood or ARI triggers the script's
refuse-to-write guard; changing one stage-histogram count (11 → 12) in a
scratch copy of the source JSON fails 5 of the new tests), and all fourteen
committed semi-synthetic artifacts — the eleven listed above plus
`reports/progression/progression_semisynthetic.json`,
`reports/progression/progression_semisynthetic.md` and
`reports/paper1/figure1_progression_demo.svg` — regenerated
byte-identically in this environment (numpy 2.2.5). Every new number is
a measured recomputation of the committed stand-in run (event orderings,
stage distributions, planted-recovery diagnostics), labelled
semi-synthetic; no real-data number was measured, simulated, or
estimated.

The 2026-12-31 run (automation visit; pre-registered-scaffolding
integrity guards, `tests/test_preregistered_placeholders.py`) was
executed in a fresh clone at `35358bd` plus the change set. The 9 tests
it added were verified able to fail — six mutations each failed the
suite as designed: a `_Placeholder._` marker removed from Table 5;
rendered result rows injected into the Table 6 placeholder block; a
participant-data mention stripped of its negation; a demo figure renamed without
its `demo` infix; an image link injected into a planned-figure block;
and the README no-real-data status line flipped to a completion claim.
The guards pin the pre-registered real-data scaffolding (Tables 4-8 and
planned Figures 1-2: marked, issue-authorized, unfilled) and the
demo-track scope language until the gating chain (#5 <- #2/#9 -> ...)
lands. All fourteen committed semi-synthetic artifacts regenerated
byte-identically in this environment (numpy 2.2.5). No result was
measured, simulated, or estimated; the guards protect documentation
integrity only.

Heavy compute (real AMP-PD harmonization #2/#14, SuStaIn grid #12, cross-cohort
validation #3/#18, reproducibility re-run #19): **deferred (needs
environment/data — AMP-PD Tier 2 DUA, issue #5)**.

## What this does NOT establish

- The semi-synthetic run validates the **pipeline**, not any scientific claim
  about Parkinson's disease subtypes; it is a stand-in from published summary
  statistics, not participant data.
- A passing unit suite is evidence of internal code consistency only (see
  root `results.md` for the full caveat list this table extends).
