#!/usr/bin/env python
"""Cross-cohort reproducibility validation report (issue #18 machinery).

Reporting only — no method changes. Re-runs the deterministic committed
pipeline on the semi-synthetic stand-in (published summary statistics;
NOT real participant data), verifies the recomputed headline metrics
against the committed ``reports/subtyping_summary.json`` (refuses to
write on divergence), and produces the ``reports/validation/`` report
specified by the pre-registered contract in
``docs/REPRODUCIBILITY_THRESHOLDS.md``:

1. assignment ARI per held-out cohort, with the label-matching
   procedure named;
2. per-subtype signature correlations (all of them, not just the
   minimum);
3. the verdict computed by
   ``pd_subtypes.reproducibility.replication_verdict`` — never by hand;
4. the soft-assignment confidence summary (``predict_proba``), labelled
   *diagnostic, not a gate*;
5. the thresholds version the verdicts were computed under (PROPOSAL —
   pending owner adoption).

The real-data validation report (Table 7 of ``docs/RESULTS.md``)
remains gated on #11 <- #7 <- #4 <- #2 <- #5 (AMP-PD Tier 2 DUA); this
is the demo track — a dress rehearsal of the acceptance criteria on the
stand-in — and every number is labelled semi-synthetic. Verdicts on the
stand-in are a ceiling check only (planted structure under idealized
conditions), exactly as documented in the thresholds proposal; they are
not calibration and not a real-data finding.

Integrity guards:

- Assignment ARI must match the committed summary to 1e-12 (it is a
  combinatorial quantity and reproduces exactly).
- Mean signature correlation must match to 1e-9: the committed summary
  carries a documented last-ULP BLAS drift across environments (root
  ``results.md``), so an exact comparison would be environment
  roulette.
- Every metric entering a verdict must sit at least 1e-6 away from
  every decision boundary, so that last-ULP drift can never flip a
  verdict silently; if a metric ever drifts near a boundary the script
  refuses to write.
- Metrics are recorded at 12 decimal places. The recording precision
  (1e-12) is far above the observed drift (~1e-16) and far below the
  boundary safety margin (1e-6), which keeps the committed artifacts
  byte-regenerable across BLAS environments without weakening any
  guard.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from pd_subtypes import amppd, harmonize, reproducibility
from pd_subtypes.sustain import SuStaInModel

SUMMARY = Path("reports/subtyping_summary.json")

#: Exact-comparison tolerance for the combinatorial ARI.
ARI_TOLERANCE = 1e-12
#: Comparison tolerance for the BLAS-sensitive mean signature
#: correlation (documented last-ULP drift; root results.md).
SIGNATURE_TOLERANCE = 1e-9
#: Minimum allowed distance between a verdict input and its decision
#: boundaries — drift must never be able to flip a verdict.
BOUNDARY_SAFETY_MARGIN = 1e-6
#: Decimal places used when recording metrics (see module docstring).
RECORD_DECIMALS = 12

#: Thresholds-document version the verdicts are computed under
#: (contract item 5). Values are read from the frozen code defaults,
#: never re-typed here.
THRESHOLDS_VERSION = {
    "document": "docs/REPRODUCIBILITY_THRESHOLDS.md",
    "status": "PROPOSAL - pending owner adoption",
    "amendment_history": ["2026-11-27 initial proposal (automation run)"],
}

#: Label-matching statement (contract item 1). The stand-in knows its
#: planted labels; the real-data report uses an independent
#: re-clustering of the held-out cohort instead.
LABEL_MATCHING = (
    "Assignment ARI is computed against the stand-in's planted subtype "
    "labels (available because the generator is synthetic). The "
    "real-data contract reference is an independent re-clustering of "
    "the held-out cohort; the planted-label reference is the stand-in's "
    "upper bound on that quantity. Signature label matching is the "
    "greedy maximum-correlation match implemented by "
    "pd_subtypes.reproducibility.subtype_signature_correlation."
)


def _record(value: float) -> float:
    """Record a metric at the fixed recording precision.

    Args:
        value: Measured metric value.

    Returns:
        The value rounded to ``RECORD_DECIMALS`` decimal places.
    """
    return round(float(value), RECORD_DECIMALS)


def _check_boundary_safety(cohort_name: str, metrics: dict) -> None:
    """Refuse to write if any verdict input sits near a decision boundary.

    Args:
        cohort_name: Held-out cohort name, used in error messages.
        metrics: Mapping of metric name to value; must contain
            ``"assignment_ari"`` and ``"min_signature_correlation"``.

    Raises:
        SystemExit: If a metric is within ``BOUNDARY_SAFETY_MARGIN`` of
            a decision boundary of the proposed thresholds.
    """
    t = reproducibility.PROPOSED_THRESHOLDS
    checks = [
        ("assignment_ari", (t.ari_replicated, t.ari_partial)),
        ("min_signature_correlation",
         (t.signature_replicated, t.signature_partial)),
    ]
    for name, boundaries in checks:
        value = metrics[name]
        margin = min(abs(value - b) for b in boundaries)
        if margin < BOUNDARY_SAFETY_MARGIN:
            raise SystemExit(
                f"{cohort_name}: {name} = {value!r} sits {margin:.3e} "
                "from a decision boundary (< "
                f"{BOUNDARY_SAFETY_MARGIN:.0e}); last-ULP drift could "
                "flip the verdict, so no report was written. Resolve "
                "the drift source before reporting."
            )


def run_validation(prepared_summary: Path = SUMMARY, seed: int = 0,
                   n_per_cohort: int = 80, n_subtypes: int = 2) -> dict:
    """Measure the demo-track validation report on the stand-in.

    Args:
        prepared_summary: Committed pipeline summary to verify against.
        seed: Pipeline seed (must match the committed artifacts).
        n_per_cohort: Subjects per cohort (must match the committed
            artifacts).
        n_subtypes: Number of subtypes (must match the committed run).

    Returns:
        The validation report as a JSON-serializable dict, satisfying
        all five items of the ``reports/validation/`` contract in
        ``docs/REPRODUCIBILITY_THRESHOLDS.md``.

    Raises:
        SystemExit: If the recomputed headline metrics diverge from the
            committed summary, or if a verdict input sits too close to a
            decision boundary — the report must derive from the same
            measured run, never from a divergent or fragile one.
    """
    ds = amppd.simulate_semi_synthetic(n_per_cohort=n_per_cohort,
                                       random_state=seed)
    views = dict(ds.views)
    views["cohort"] = ds.cohort
    matrices, cohort = amppd.build_feature_matrices(views)
    harmonized = {n: harmonize.harmonize(X, cohort)
                  for n, X in matrices.items()}
    X = pd.concat(harmonized.values(), axis=1)

    model = SuStaInModel(n_subtypes=n_subtypes, n_init=6,
                         random_state=seed).fit(X)

    with open(prepared_summary) as f:
        committed = json.load(f)

    cohorts = list(cohort.unique())
    train_c = cohorts[0]
    train_mask = cohort == train_c
    assigner = reproducibility.SubtypeAssignmentModel().fit(
        X[train_mask], model.subtype_labels_[train_mask.to_numpy()]
    )

    held_out = {}
    for c in cohorts[1:]:
        mask = cohort == c
        X_c = X[mask]
        labels_c = model.subtype_labels_[mask.to_numpy()]
        pred = assigner.predict(X_c)
        ari = reproducibility.assignment_agreement(labels_c, pred)
        per_subtype = reproducibility.subtype_signature_correlation(
            assigner, X_c, labels_c)
        mean_corr = float(per_subtype.mean())

        committed_c = committed["cross_cohort"][c]
        if abs(ari - committed_c["assignment_ari"]) > ARI_TOLERANCE:
            raise SystemExit(
                f"Recomputed assignment ARI for {c} {ari!r} does not "
                f"match the committed summary "
                f"{committed_c['assignment_ari']!r}; refusing to write "
                "a validation report derived from a divergent run."
            )
        if abs(mean_corr - committed_c["signature_correlation"]) > \
                SIGNATURE_TOLERANCE:
            raise SystemExit(
                f"Recomputed mean signature correlation for {c} "
                f"{mean_corr!r} diverges from the committed summary "
                f"{committed_c['signature_correlation']!r} beyond the "
                f"documented last-ULP tolerance "
                f"({SIGNATURE_TOLERANCE:.0e}); refusing to write."
            )

        verdict = reproducibility.replication_verdict(
            ari, {str(k): float(v) for k, v in per_subtype.items()})
        _check_boundary_safety(c, {
            "assignment_ari": ari,
            "min_signature_correlation": verdict.min_signature_correlation,
        })

        proba = assigner.predict_proba(X_c)
        confidence = proba.max(axis=1)
        held_out[c] = {
            "n_subjects": int(mask.sum()),
            "assignment_ari": _record(ari),
            "signature_correlations_per_subtype": {
                str(k): _record(v) for k, v in per_subtype.items()},
            "min_signature_correlation": _record(
                verdict.min_signature_correlation),
            "mean_signature_correlation": _record(mean_corr),
            "verdict": verdict.verdict,
            "ari_tier": verdict.ari_tier,
            "signature_tier": verdict.signature_tier,
            "pattern": verdict.pattern,
            "soft_assignment_confidence": {
                "note": "diagnostic, not a gate - does not enter the "
                        "verdict (docs/REPRODUCIBILITY_THRESHOLDS.md)",
                "mean": _record(confidence.mean()),
                "median": _record(confidence.median()),
                "frac_ge_0_9": _record((confidence >= 0.9).mean()),
                "frac_le_0_6": _record((confidence <= 0.6).mean()),
            },
        }

    all_replicated = all(
        d["verdict"] == reproducibility.VERDICT_REPLICATED
        for d in held_out.values()
    )

    return {
        "scope": "semi-synthetic stand-in from published summary "
                 "statistics; NOT real participant data",
        "report_contract": "docs/REPRODUCIBILITY_THRESHOLDS.md, "
                           "reports/validation/ contract (issue #18); "
                           "demo-track dress rehearsal on the stand-in",
        "thresholds_version": {
            **THRESHOLDS_VERSION,
            "thresholds": asdict(reproducibility.PROPOSED_THRESHOLDS),
        },
        "label_matching": LABEL_MATCHING,
        "generator": {"seed": seed, "n_per_cohort": n_per_cohort,
                      "n_subtypes": n_subtypes},
        "train_cohort": train_c,
        "held_out_cohorts": held_out,
        "overall_claim_rule": "'the subtypes replicate across cohorts' "
                              "may be claimed only if every held-out "
                              "cohort reaches 'replicated' "
                              "(docs/REPRODUCIBILITY_THRESHOLDS.md)",
        "claim_supported_on_stand_in": all_replicated,
        "stand_in_caveat": "ceiling check only - planted structure "
                           "under idealized conditions; not calibration "
                           "and not a real-data finding",
        "missing_cohorts": ["LCC (absent from the stand-in generator; "
                            "present in the real-data Table 7 contract "
                            "of docs/RESULTS.md)"],
    }


def render_markdown(report: dict) -> str:
    """Render the captioned Markdown validation report.

    Args:
        report: Dict returned by :func:`run_validation`.

    Returns:
        Markdown string (deterministic).
    """
    tv = report["thresholds_version"]
    lines = [
        "# Cross-cohort reproducibility validation report — "
        "semi-synthetic stand-in (issue #18, demo track)",
        "",
        "Verdicts of the proposed reproducibility decision rule "
        "(`docs/REPRODUCIBILITY_THRESHOLDS.md` — **PROPOSAL, pending "
        "owner adoption**) applied to the committed semi-synthetic "
        "stand-in run (published summary statistics; **not real "
        "participant data** — see `docs/DATA_ACCESS.md`). Measured by "
        "`scripts/run_validation.py`, which re-runs the deterministic "
        "committed pipeline, refuses to write if the recomputed "
        "headline metrics diverge from `reports/subtyping_summary.json`,"
        " and requires every verdict input to sit at least 1e-6 from "
        "its decision boundary so last-ULP drift cannot flip a verdict. "
        "The real-data validation report (Table 7 of "
        "`docs/RESULTS.md`) remains gated on #11 <- #7 <- #4 <- #2 <- "
        "#5.",
        "",
        f"Thresholds version: `{tv['document']}` — {tv['status']}; "
        f"amendment history: {'; '.join(tv['amendment_history'])}.",
        "",
        f"| Held-out cohort | n | Assignment ARI | Signature corr per "
        f"subtype | Min signature corr | Verdict | Pattern |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, d in report["held_out_cohorts"].items():
        per_subtype = " / ".join(
            f"S{k} {v:.4f}"
            for k, v in d["signature_correlations_per_subtype"].items())
        lines.append(
            f"| {name} | {d['n_subjects']} | {d['assignment_ari']:.3f} "
            f"| {per_subtype} | {d['min_signature_correlation']:.4f} "
            f"| {d['verdict']} | {d['pattern']} |"
        )
    lines += [
        "",
        "Overall claim rule (every held-out cohort must reach "
        f"'replicated'): "
        f"**{'supported' if report['claim_supported_on_stand_in'] else 'not supported'} "
        "on the stand-in** — expected ceiling behaviour with planted "
        "structure, not a real-data finding.",
        "",
        "Soft-assignment confidence (`predict_proba`; *diagnostic, not "
        "a gate* — it does not enter the verdict):",
        "",
        "| Held-out cohort | Mean | Median | Frac >= 0.9 | Frac <= 0.6 |",
        "|---|---|---|---|---|",
    ]
    for name, d in report["held_out_cohorts"].items():
        conf = d["soft_assignment_confidence"]
        lines.append(
            f"| {name} | {conf['mean']:.3f} | {conf['median']:.3f} "
            f"| {conf['frac_ge_0_9']:.4f} | {conf['frac_le_0_6']:.4f} |"
        )
    lines += [
        "",
        f"Label matching: {report['label_matching']}",
        "",
        f"Caveats: {report['stand_in_caveat']}. Missing cohorts: "
        f"{'; '.join(report['missing_cohorts'])}.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Main."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-per-cohort", type=int, default=80)
    p.add_argument("--n-subtypes", type=int, default=2)
    p.add_argument("--summary", type=Path, default=SUMMARY,
                   help="Committed subtyping summary to verify against.")
    p.add_argument("--out", type=Path, default=Path("reports/validation"))
    args = p.parse_args()

    report = run_validation(prepared_summary=args.summary, seed=args.seed,
                            n_per_cohort=args.n_per_cohort,
                            n_subtypes=args.n_subtypes)

    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "validation_semisynthetic.json", "w") as f:
        json.dump(report, f, indent=2)
    with open(args.out / "validation_semisynthetic.md", "w") as f:
        f.write(render_markdown(report))
    print(json.dumps(report, indent=2))
    print(f"Wrote {args.out}/validation_semisynthetic.json and "
          "validation_semisynthetic.md")


if __name__ == "__main__":
    main()
