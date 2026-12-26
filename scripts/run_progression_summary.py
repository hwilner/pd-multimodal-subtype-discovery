#!/usr/bin/env python
"""SuStaIn progression summary (issue #15 demo-track source artifact).

Reporting only — no method changes. Re-runs the deterministic committed
pipeline on the semi-synthetic stand-in (published summary statistics;
NOT real participant data — see ``docs/DATA_ACCESS.md``), verifies the
recomputed headline metrics against the committed
``reports/subtyping_summary.json`` (refuses to write on divergence),
and commits the derived progression summary under
``reports/progression/``:

- per-subtype SuStaIn event orderings (biomarker sequence per subtype);
- per-subtype stage distributions (histogram over stages 0..12);
- planted-sequence recovery diagnostics (available because the stand-in
  generator is synthetic): fitted-vs-planted label ARI, per-subtype
  Kendall tau of event positions, and first-4 early-event overlap.

This artifact is the committed source for the Paper 1 demo Figure 1
(``reports/paper1/make_figure1.py``). The real-data progression
analysis (Figure 1 of ``docs/RESULTS.md``) remains gated on #12 <- #6
<- #2 <- #5 (AMP-PD Tier 2 DUA); this is the demo track, and every
number is labelled semi-synthetic. The simplified committed SuStaIn
model estimates a single best event sequence per subtype and no
sequence (positional) uncertainty, so none is reported here — the
positional-variance panels of the planned real-data Figure 1 are a
#12 item.

Integrity guards:

- SuStaIn log-likelihood must match the committed summary to 1e-9:
  it is a float reduction and carries the documented last-ULP BLAS
  drift across environments (root ``results.md``), so an exact
  comparison would be environment roulette.
- SuStaIn-vs-consensus ARI must match to 1e-12 (it is a combinatorial
  quantity and reproduces exactly).
- The fitted-to-planted label matching must be a clean bijection;
  otherwise the planted-recovery diagnostics cannot be named and the
  script refuses to write.
- Metrics are recorded at 12 decimal places, far above the observed
  drift (~1e-16), which keeps the committed artifacts byte-regenerable
  across BLAS environments without weakening any guard.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau
from sklearn.metrics import adjusted_rand_score

from pd_subtypes import amppd, harmonize, multiview
from pd_subtypes.sustain import SuStaInModel

SUMMARY = Path("reports/subtyping_summary.json")

#: Comparison tolerance for the BLAS-sensitive log-likelihood
#: (documented last-ULP drift; root results.md).
LL_TOLERANCE = 1e-9
#: Exact-comparison tolerance for the combinatorial ARI.
ARI_TOLERANCE = 1e-12
#: Decimal places used when recording metrics (see module docstring).
RECORD_DECIMALS = 12
#: Number of leading events treated as a subtype's early signature
#: (the generator plants its stable subtype signature on seq[:4]).
EARLY_EVENTS = 4

SCOPE = ("semi-synthetic stand-in from published summary statistics; "
         "NOT real participant data")


def _record(value: float) -> float:
    """Round a metric to the recording precision.

    Args:
        value: Measured metric.

    Returns:
        ``value`` rounded to ``RECORD_DECIMALS`` decimal places.
    """
    return round(float(value), RECORD_DECIMALS)


def run_progression(prepared_summary: Path = SUMMARY, seed: int = 0,
                    n_per_cohort: int = 80, n_subtypes: int = 2) -> dict:
    """Measure the progression summary on the stand-in.

    Args:
        prepared_summary: Committed pipeline summary to verify against.
        seed: Pipeline seed (must match the committed artifacts).
        n_per_cohort: Subjects per cohort (must match the committed
            artifacts).
        n_subtypes: Number of subtypes (must match the committed run).

    Returns:
        JSON-serializable progression summary dict.

    Raises:
        SystemExit: If the recomputed headline metrics disagree with
            the committed summary — the progression summary must derive
            from the same measured run, never from a divergent one — or
            if the fitted-to-planted label matching is not a bijection.
    """
    ds = amppd.simulate_semi_synthetic(n_per_cohort=n_per_cohort,
                                       random_state=seed)
    views = dict(ds.views)
    views["cohort"] = ds.cohort
    matrices, cohort = amppd.build_feature_matrices(views)
    harmonized = {n: harmonize.harmonize(X, cohort)
                  for n, X in matrices.items()}
    X = pd.concat(harmonized.values(), axis=1)
    feature_names = list(X.columns)

    model = SuStaInModel(n_subtypes=n_subtypes, n_init=6,
                         random_state=seed).fit(X)
    consensus = multiview.consensus_clustering(harmonized,
                                               n_clusters=n_subtypes)
    ari = multiview.multiview_agreement(model.subtype_labels_, consensus)

    with open(prepared_summary) as f:
        committed = json.load(f)
    committed_ll = committed["sustain_log_likelihood"]
    committed_ari = committed["sustain_vs_consensus_ari"]
    if abs(model.log_likelihood_ - committed_ll) > LL_TOLERANCE:
        raise SystemExit(
            f"Recomputed SuStaIn log-likelihood {model.log_likelihood_!r} "
            f"does not match the committed summary {committed_ll!r} "
            f"(tolerance {LL_TOLERANCE}); refusing to write a progression "
            "summary derived from a divergent run."
        )
    if abs(ari - committed_ari) > ARI_TOLERANCE:
        raise SystemExit(
            f"Recomputed SuStaIn-vs-consensus ARI {ari!r} does not match "
            f"the committed summary {committed_ari!r} (tolerance "
            f"{ARI_TOLERANCE}); refusing to write a progression summary "
            "derived from a divergent run."
        )

    labels = model.subtype_labels_
    planted = ds.subtype.to_numpy()
    # Match each fitted subtype to a planted subtype by maximum overlap;
    # the matching must be a bijection or the planted diagnostics cannot
    # be named honestly.
    matches: dict[int, int] = {}
    for s in range(n_subtypes):
        overlaps = [int(((labels == s) & (planted == p)).sum())
                    for p in range(n_subtypes)]
        matches[s] = int(np.argmax(overlaps))
    if sorted(matches.values()) != list(range(n_subtypes)):
        raise SystemExit(
            f"Fitted-to-planted subtype matching is not a bijection "
            f"({matches}); refusing to name planted-recovery diagnostics."
        )

    feature_views = {feature: view
                     for view, specs in amppd.FEATURE_SPECS.items()
                     for feature in specs}
    subtypes = []
    for s in range(n_subtypes):
        p = matches[s]
        fitted_pos = np.empty(len(feature_names), dtype=int)
        fitted_pos[model.sequences_[s]] = np.arange(len(feature_names))
        planted_pos = np.empty(len(feature_names), dtype=int)
        planted_pos[ds.sequences[p]] = np.arange(len(feature_names))
        tau, _ = kendalltau(fitted_pos, planted_pos)
        fitted_early = [feature_names[i] for i in model.sequences_[s][:EARLY_EVENTS]]
        planted_early = [feature_names[i] for i in ds.sequences[p][:EARLY_EVENTS]]
        stages = model.stages_[labels == s]
        subtypes.append({
            "subtype": s,
            "n_subjects": int((labels == s).sum()),
            "event_order": [feature_names[i] for i in model.sequences_[s]],
            "stage_histogram": np.bincount(
                stages, minlength=model.n_stages_ + 1).tolist(),
            "median_stage": float(np.median(stages)),
            "planted_match": {
                "planted_subtype": p,
                "position_kendall_tau": _record(tau),
                "early_event_overlap": len(set(fitted_early)
                                           & set(planted_early)),
                "recovered_early_events": fitted_early,
                "planted_early_events": planted_early,
            },
        })

    return {
        "scope": SCOPE,
        "report_purpose": (
            "issue #15 demo track: committed source artifact for the "
            "Paper 1 demo Figure 1 (reports/paper1/make_figure1.py); "
            "reporting only, no method changes"
        ),
        "generator": {"seed": seed, "n_per_cohort": n_per_cohort,
                      "n_subtypes": n_subtypes},
        "verification": {
            "committed_summary": str(prepared_summary),
            "sustain_log_likelihood": _record(model.log_likelihood_),
            "sustain_log_likelihood_tolerance": LL_TOLERANCE,
            "sustain_vs_consensus_ari": _record(ari),
            "ari_tolerance": ARI_TOLERANCE,
        },
        "n_subjects": int(X.shape[0]),
        "n_features": int(X.shape[1]),
        "n_stages": int(model.n_stages_),
        "feature_views": {f: feature_views[f] for f in feature_names},
        "fitted_vs_planted_ari": _record(
            adjusted_rand_score(planted, labels)),
        "subtypes": subtypes,
        "planted_sequences": {
            str(p): [feature_names[i] for i in ds.sequences[p]]
            for p in range(n_subtypes)
        },
        "caveats": (
            "Demo-track dress rehearsal on the stand-in: planted-structure "
            "recovery under idealized conditions is a pipeline-validation "
            "property of the synthetic generator, not a Parkinson's disease "
            "finding. The simplified committed SuStaIn model estimates a "
            "single best event sequence per subtype and no sequence "
            "(positional) uncertainty; the positional-variance panels of "
            "the planned real-data Figure 1 are an issue #12 item."
        ),
    }


def render_markdown(report: dict) -> str:
    """Render the progression summary as a captioned Markdown report.

    Args:
        report: Dict returned by :func:`run_progression`.

    Returns:
        Markdown text (captioned tables, scope labels).
    """
    lines = [
        "# Progression summary — semi-synthetic stand-in (issue #15, demo "
        "track)",
        "",
        "Per-subtype SuStaIn event orderings and stage distributions on the "
        "documented semi-synthetic stand-in (published summary statistics; "
        "**not real participant data** — see `docs/DATA_ACCESS.md`). "
        "Measured by `scripts/run_progression_summary.py`, which re-runs "
        "the deterministic committed pipeline and **refuses to write** if "
        "the recomputed headline metrics diverge from "
        "`reports/subtyping_summary.json` (SuStaIn log-likelihood at 1e-9 "
        "for the documented last-ULP BLAS drift; SuStaIn-vs-consensus ARI "
        "at 1e-12). This artifact is the committed source for the Paper 1 "
        "demo Figure 1 (`reports/paper1/make_figure1.py`). The real-data "
        "Figure 1 remains gated on #12 <- #6 <- #2 <- #5. Reporting only; "
        "no method changes.",
        "",
        "**Recovered event orderings** (event position 1 = earliest "
        "abnormality; views per `pd_subtypes.amppd.FEATURE_SPECS`):",
        "",
    ]
    for sub in report["subtypes"]:
        match = sub["planted_match"]
        lines += [
            f"**Subtype {sub['subtype']} (n = {sub['n_subjects']}, median "
            f"stage {sub['median_stage']:.1f})** — recovers the generator's "
            f"planted sequence {match['planted_subtype']} (position Kendall "
            f"tau {match['position_kendall_tau']:.2f}; first-"
            f"{len(match['recovered_early_events'])} early-event overlap "
            f"{match['early_event_overlap']}/"
            f"{len(match['recovered_early_events'])}).",
            "",
            "| Position | Feature | View |",
            "|---|---|---|",
        ]
        lines += [
            f"| {i + 1} | {feature} | {report['feature_views'][feature]} |"
            for i, feature in enumerate(sub["event_order"])
        ]
        lines.append("")
    lines += [
        "**Stage distributions** (subjects per SuStaIn stage):",
        "",
        "| Stage | "
        + " | ".join(f"Subtype {sub['subtype']}" for sub in report["subtypes"])
        + " |",
        "|---|---|" + "---|" * (len(report["subtypes"]) - 1),
    ]
    n_stages = report["n_stages"]
    for stage in range(n_stages + 1):
        lines.append(
            f"| {stage} | "
            + " | ".join(str(sub["stage_histogram"][stage])
                         for sub in report["subtypes"]) + " |"
        )
    lines += [
        "",
        "**Planted-sequence recovery** (available because the stand-in "
        "generator is synthetic):",
        "",
        "| Quantity | Value |",
        "|---|---|",
        f"| Fitted-vs-planted label ARI | "
        f"{report['fitted_vs_planted_ari']:.3f} |",
    ]
    for sub in report["subtypes"]:
        match = sub["planted_match"]
        lines.append(
            f"| Subtype {sub['subtype']} position Kendall tau vs planted "
            f"sequence {match['planted_subtype']} | "
            f"{match['position_kendall_tau']:.2f} |"
        )
    lines += [
        "",
        "Caveats: " + report["caveats"],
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
    p.add_argument("--out", type=Path, default=Path("reports/progression"))
    args = p.parse_args()

    report = run_progression(prepared_summary=args.summary, seed=args.seed,
                             n_per_cohort=args.n_per_cohort,
                             n_subtypes=args.n_subtypes)

    args.out.mkdir(parents=True, exist_ok=True)
    json_path = args.out / "progression_semisynthetic.json"
    md_path = args.out / "progression_semisynthetic.md"
    with open(json_path, "w") as f:
        json.dump(report, f, indent=2)
    md_path.write_text(render_markdown(report))
    print(json.dumps(report, indent=2))
    print(f"Wrote {json_path} and {md_path}")


if __name__ == "__main__":
    main()
