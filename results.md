# Results

**Generated 2026-11-27 by executing this repository's own test suite against
the head of this change set in a fresh clone of the repository.**

## Verification run

| Metric | Value |
|---|---|
| Tests passed | **51** |
| Tests failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Wall clock | 16.4 s (pytest-reported) |
| Environment | Python 3.11.2, Linux x86_64, CPU-only, no GPU; numpy 2.4.6, pandas 3.1.1, scipy 1.17.1, scikit-learn 1.9.1, pytest 9.2.0 |

Reproduce with:

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```

## What this establishes

- The code imports cleanly and **51 tests pass with 0 failures**.
- That is real evidence, and it is the kind of evidence this project previously
  lacked.
- The 14 tests added on 2026-11-27 were checked to be able to **fail**: run
  against the pre-fix source, 9 of them failed. A check that cannot fail is
  not coverage.
- The committed semi-synthetic artifacts in `reports/` and `results/` were
  regenerated from the current source and are **byte-identical** to the
  committed files, with one exception noted below:
  `reports/qc_report_semisynthetic.csv`,
  `results/agreement/agreement_semisynthetic.json`,
  `results/agreement/contingency_semisynthetic.csv`,
  `reports/harmonization/qc_semisynthetic.json`,
  `reports/harmonization/qc_semisynthetic.md`,
  `reports/paper1/tables_1_to_3_semisynthetic.md` and
  `reports/paper1/figure2_cross_cohort_demo.svg` all match exactly;
  `reports/subtyping_summary.json` does not, for the reason given under
  "Negative and unverified results".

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

## Negative and unverified results

Recorded explicitly, so they are not mistaken for successes:

- **No empirical result was reproduced for this repository.** Any finding
  described in the README or `docs/` was not re-derived here.
- **The test suite passing is not evidence the research is correct.** It is
  evidence the code is internally consistent.
- **One committed artifact does not reproduce bit-for-bit across environments.**
  `reports/subtyping_summary.json` carries the two `signature_correlation`
  values at a last-ULP difference from the committed values
  (e.g. `0.9973692883582175` vs `0.9973692883582177`) on this machine's
  numpy 2.4.6 / scikit-learn 1.9.1. The drift is present with and without the
  2026-11-27 changes and is attributable to the BLAS/linear-algebra version,
  not to the committed numbers being wrong. The values are stable to the three
  decimal places the tables quote.

## Reproducing

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```
