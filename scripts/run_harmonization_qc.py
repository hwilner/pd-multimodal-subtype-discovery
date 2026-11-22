#!/usr/bin/env python
"""Pre/post-harmonization batch-effect QC report (issue #17 machinery).

QC reporting only — no method changes. Runs the deterministic
semi-synthetic stand-in (published summary statistics; NOT real
participant data — see docs/DATA_ACCESS.md) through the committed
harmonization pipeline and measures, per view and overall:

- cohort variance share (eta^2) before vs after correction;
- cross-validated cohort-classification probe accuracy before vs after;
- cohort mean-shift magnitude before vs after;
- preservation of the planted subtype contrast (Cohen's d correlation
  and sign flips among meaningful effects).

Writes ``reports/harmonization/qc_semisynthetic.json`` and a captioned
Markdown table. The real-data QC report is gated on #14 <- #9 <- #5
(AMP-PD Tier 2 DUA); this is the demo track, and every number is
labelled semi-synthetic.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from pd_subtypes import amppd, harmonize, harmonization_qc


def run_qc(seed: int = 0, n_per_cohort: int = 80) -> dict:
    """Measure pre/post-harmonization diagnostics on the stand-in.

    Args:
        seed: Generator seed (must match the committed artifacts).
        n_per_cohort: Subjects per cohort (must match the committed
            artifacts).

    Returns:
        Nested dict of measured diagnostics (JSON-serializable).
    """
    ds = amppd.simulate_semi_synthetic(n_per_cohort=n_per_cohort,
                                       random_state=seed)
    views = dict(ds.views)
    views["cohort"] = ds.cohort
    matrices, cohort = amppd.build_feature_matrices(views)
    harmonized = {n: harmonize.harmonize(X, cohort)
                  for n, X in matrices.items()}

    per_view = {}
    for name in matrices:
        pre, post = matrices[name], harmonized[name]
        per_view[name] = {
            "n_features": int(pre.shape[1]),
            "eta2_pre_mean": float(
                harmonization_qc.cohort_eta_squared(pre, cohort).mean()),
            "eta2_pre_max": float(
                harmonization_qc.cohort_eta_squared(pre, cohort).max()),
            "eta2_post_mean": float(
                harmonization_qc.cohort_eta_squared(post, cohort).mean()),
            "eta2_post_max": float(
                harmonization_qc.cohort_eta_squared(post, cohort).max()),
            "shift_pre_mean": float(
                harmonize.cohort_shift_magnitude(pre, cohort).mean()),
            "shift_post_mean": float(
                harmonize.cohort_shift_magnitude(post, cohort).mean()),
        }

    pre_all = pd.concat(matrices.values(), axis=1)
    post_all = pd.concat(harmonized.values(), axis=1)
    preservation = harmonization_qc.subtype_signal_preservation(
        pre_all, post_all, ds.subtype)

    return {
        "scope": "semi-synthetic stand-in from published summary "
                 "statistics; NOT real participant data",
        "generator": {"seed": seed, "n_per_cohort": n_per_cohort},
        "n_subjects": int(pre_all.shape[0]),
        "n_features": int(pre_all.shape[1]),
        "per_view": per_view,
        "cohort_probe_accuracy_pre": float(
            harmonization_qc.cohort_classification_probe(pre_all, cohort)),
        "cohort_probe_accuracy_post": float(
            harmonization_qc.cohort_classification_probe(post_all, cohort)),
        "cohort_probe_chance": 1.0 / cohort.nunique(),
        "subtype_contrast_preservation": {
            "contrast_correlation": preservation["contrast_correlation"],
            "n_meaningful": preservation["n_meaningful"],
            "n_sign_flips": preservation["n_sign_flips"],
        },
    }


def render_markdown(report: dict) -> str:
    """Render the captioned Markdown QC table from a measured report.

    Args:
        report: Dict returned by :func:`run_qc`.

    Returns:
        Markdown string (deterministic).
    """
    lines = [
        "# Harmonization QC report — semi-synthetic stand-in (issue #17, "
        "demo track)",
        "",
        "Pre/post-correction batch-effect diagnostics on the documented "
        "semi-synthetic stand-in (published summary statistics; **not "
        "real participant data** — see `docs/DATA_ACCESS.md`). Measured "
        "by `scripts/run_harmonization_qc.py`; QC reporting only, no "
        "method changes. The real-data QC report (Table 4 of "
        "`docs/RESULTS.md`) remains gated on #14 <- #9 <- #5.",
        "",
        "| View | Features | eta^2 pre (mean/max) | eta^2 post "
        "(mean/max) | Shift pre (mean) | Shift post (mean) |",
        "|---|---|---|---|---|---|",
    ]
    for name, d in report["per_view"].items():
        lines.append(
            f"| {name} | {d['n_features']} | "
            f"{d['eta2_pre_mean']:.4f} / {d['eta2_pre_max']:.4f} | "
            f"{d['eta2_post_mean']:.2e} / {d['eta2_post_max']:.2e} | "
            f"{d['shift_pre_mean']:.4f} | {d['shift_post_mean']:.2e} |"
        )
    pres = report["subtype_contrast_preservation"]
    lines += [
        "",
        f"Cohort-classification probe (5-fold stratified CV, seeded): "
        f"accuracy {report['cohort_probe_accuracy_pre']:.4f} pre -> "
        f"{report['cohort_probe_accuracy_post']:.4f} post (chance "
        f"{report['cohort_probe_chance']:.4f}). Post-correction accuracy "
        "at or below chance is the expected signature of successful "
        "per-cohort moment equalization: each cohort's residual "
        "deviations are anti-correlated between CV train and test "
        "folds, so a probe that overfits training-fold noise is "
        "systematically wrong out-of-fold.",
        "",
        f"Planted-subtype contrast preservation (Cohen's d, "
        f"{report['n_features']} features): pre/post correlation "
        f"{pres['contrast_correlation']:.4f}; "
        f"{pres['n_sign_flips']} sign flips among "
        f"{pres['n_meaningful']} meaningful (|d| > 0.2) effects.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Main."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-per-cohort", type=int, default=80)
    p.add_argument("--out", type=Path, default=Path("reports/harmonization"))
    args = p.parse_args()

    report = run_qc(seed=args.seed, n_per_cohort=args.n_per_cohort)
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "qc_semisynthetic.json", "w") as f:
        json.dump(report, f, indent=2)
    with open(args.out / "qc_semisynthetic.md", "w") as f:
        f.write(render_markdown(report))
    print(json.dumps(report, indent=2))
    print(f"Wrote {args.out}/qc_semisynthetic.json and .md")


if __name__ == "__main__":
    main()
