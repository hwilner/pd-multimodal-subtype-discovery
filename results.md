# Results

**Generated 2026-12-31 by executing this repository's own test suite against
the head of this change set in a fresh clone of the repository.**

## Verification run

| Metric | Value |
|---|---|
| Tests passed | **103** |
| Tests failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Wall clock | 6.52 s (pytest-reported) |
| Environment | Python 3.12.12, Linux x86_64, CPU-only, no GPU; numpy 2.2.5, pandas 2.3.2, scipy 1.16.2, scikit-learn 1.7.2, pytest 9.2.0 |

Reproduce with:

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```

## What this establishes

- The code imports cleanly and **103 tests pass with 0 failures**.
- That is real evidence, and it is the kind of evidence this project previously
  lacked.
- The 14 tests added on 2026-11-27 were checked to be able to **fail**: run
  against the pre-fix source, 9 of them failed. The 10 tests added on
  2026-12-07 (issue #18 demo track) were checked the same way: flipping one
  verdict in the committed validation JSON fails 4 of them, disabling the
  script's refuse-to-write guard fails the divergence test, and mutating a
  per-subtype value in `docs/RESULTS.md` Table 3c fails the doc-consistency
  test. The 12 tests added on 2026-12-26 (issue #15 demo track, progression
  figure) were checked the same way: a one-byte edit of the committed SVG
  fails the byte-parity test, perturbing the committed summary's
  log-likelihood or ARI triggers the script's refuse-to-write guard, and
  changing one stage-histogram count (11 to 12) in a scratch copy of the
  source JSON fails 5 of the new tests (figure values, count consistency,
  byte parity, markdown quotation, recomputation equality). The 9 tests
  added on 2026-12-31 (`tests/test_preregistered_placeholders.py`,
  guarding the pre-registered real-data scaffolding) were checked the
  same way: a `_Placeholder._` marker removed from Table 5, rendered
  rows injected into the Table 6 placeholder block, a
  participant-data mention stripped of its negation, a demo figure renamed without its `demo`
  infix, an image link injected into a planned-figure block, and the
  README no-real-data status line flipped — each fails the suite as
  designed. A check that cannot fail is not coverage.
- The committed semi-synthetic artifacts in `reports/` and `results/` were
  regenerated from the current source in this environment and are
  **byte-identical** to the committed files, all fourteen of them:
  `reports/qc_report_semisynthetic.csv`,
  `reports/subtyping_summary.json`,
  `reports/subtype_counts_by_cohort.csv` (re-derived from the regenerated
  assignments),
  `reports/harmonization/qc_semisynthetic.json`,
  `reports/harmonization/qc_semisynthetic.md`,
  `results/agreement/agreement_semisynthetic.json`,
  `results/agreement/contingency_semisynthetic.csv`,
  `reports/validation/validation_semisynthetic.json`,
  `reports/validation/validation_semisynthetic.md`,
  `reports/paper1/tables_1_to_3_semisynthetic.md`,
  `reports/paper1/figure2_cross_cohort_demo.svg`,
  `reports/progression/progression_semisynthetic.json`,
  `reports/progression/progression_semisynthetic.md` and
  `reports/paper1/figure1_progression_demo.svg`.

## What this does NOT establish

- **No scientific claim is verified by a passing unit test.** These tests check
  that functions behave as specified -- not that a biological or computational
  hypothesis holds.
- **No benchmark, metric, or comparative result was reproduced.** The unit tests
  are not experiments.
- **Coverage was not measured.** A passing suite can still leave large areas
  untested.
- **Statistical significance was not assessed.** No experiment was run, so there
  is nothing to test.
- **The input-contract checks are not a correctness proof of the method.** They
  show that the public entry points reject inputs they cannot handle; they say
  nothing about whether the harmonization, subtyping or agreement procedures
  are the right ones for Parkinson's disease.
- **The validation report's "replicated" verdicts are not a finding.** They are
  the documented ceiling check of the proposed decision rule on a stand-in
  with planted structure; the real-data report remains gated on #11 <- #5.
- **The progression figure's planted-sequence recovery is not a finding.** The
  demo Figure 1's event orderings, stage distributions, and planted-recovery
  diagnostics are measured properties of the synthetic stand-in generator
  under idealized conditions; the real-data Figure 1 remains gated on
  #12 <- #6 <- #2 <- #5.

## Negative and unverified results

Recorded explicitly, so they are not mistaken for successes:

- **No empirical result was reproduced for this repository.** Any finding
  described in the README or `docs/` was not re-derived here.
- **The test suite passing is not evidence the research is correct.** It is
  evidence the code is internally consistent.
- **One committed artifact does not reproduce bit-for-bit across all
  environments.** `reports/subtyping_summary.json` carries the two
  `signature_correlation` values at a last-ULP difference from the committed
  values (e.g. `0.9973692883582175` vs `0.9973692883582177`) on numpy 2.4.6 /
  scikit-learn 1.9.1 (measured 2026-11-27); in this environment
  (numpy 2.2.5) it matches byte-for-byte. The drift is attributable to the
  BLAS/linear-algebra version, not to the committed numbers being wrong, and
  the values are stable to the three decimal places the tables quote. The
  2026-12-07 validation artifacts record metrics at 12 decimal places
  precisely so this drift can neither break their byte-parity nor flip a
  verdict (every verdict input is also required to sit at least 1e-6 from
  its decision boundary); the 2026-12-26 progression artifact records its
  metrics at the same 12 decimal places and applies the documented
  tolerances (1e-9 log-likelihood, 1e-12 ARI) for the same reason.

## Reproducing

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```
