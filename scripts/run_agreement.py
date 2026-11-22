#!/usr/bin/env python
"""SuStaIn vs multi-view agreement quantification (issue #16 machinery).

Agreement quantification only — no method changes. Re-runs the
deterministic committed pipeline on the semi-synthetic stand-in
(published summary statistics; NOT real participant data), verifies the
recomputed SuStaIn-vs-consensus ARI against the committed
``reports/subtyping_summary.json`` (refuses to write on mismatch), and
commits the full agreement breakdown under ``results/agreement/``:

- overall and per-cohort ARI;
- the SuStaIn x consensus contingency table (CSV);
- discordant-subject characterization (rate, stage and |z| profile).

The real-data agreement analysis (Table 6 of ``docs/RESULTS.md``)
remains gated on #12 and #10 (and upstream on #5); this is the demo
track, and every number is labelled semi-synthetic.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from pd_subtypes import agreement, amppd, harmonize, multiview
from pd_subtypes.sustain import SuStaInModel

SUMMARY = Path("reports/subtyping_summary.json")


def run_agreement(prepared_summary: Path = SUMMARY, seed: int = 0,
                  n_per_cohort: int = 80, n_subtypes: int = 2) -> dict:
    """Measure the SuStaIn vs consensus agreement on the stand-in.

    Args:
        prepared_summary: Committed pipeline summary to verify against.
        seed: Pipeline seed (must match the committed artifacts).
        n_per_cohort: Subjects per cohort (must match the committed
            artifacts).
        n_subtypes: Number of subtypes (must match the committed run).

    Returns:
        Dict of measured agreement quantities plus the contingency
        table as a DataFrame under key ``"contingency"``.

    Raises:
        SystemExit: If the recomputed headline ARI disagrees with the
            committed summary — the agreement report must derive from
            the same measured run, never from a divergent one.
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
    consensus = multiview.consensus_clustering(harmonized,
                                               n_clusters=n_subtypes)
    ari = multiview.multiview_agreement(model.subtype_labels_, consensus)

    with open(prepared_summary) as f:
        committed = json.load(f)
    committed_ari = committed["sustain_vs_consensus_ari"]
    if abs(ari - committed_ari) > 1e-12:
        raise SystemExit(
            f"Recomputed SuStaIn-vs-consensus ARI {ari!r} does not match "
            f"the committed summary {committed_ari!r}; refusing to write "
            "an agreement report derived from a divergent run."
        )

    table = agreement.contingency_table(model.subtype_labels_, consensus)
    mapping = agreement.optimal_label_mapping(table)
    disc = agreement.discordant_mask(model.subtype_labels_, consensus,
                                     mapping)
    per_cohort = {}
    for c in sorted(cohort.unique()):
        mask = (cohort == c).to_numpy()
        per_cohort[c] = float(multiview.multiview_agreement(
            model.subtype_labels_[mask], consensus[mask]))
    character = agreement.characterize_discordance(X, disc,
                                                   stages=model.stages_)

    return {
        "scope": "semi-synthetic stand-in from published summary "
                 "statistics; NOT real participant data",
        "generator": {"seed": seed, "n_per_cohort": n_per_cohort,
                      "n_subtypes": n_subtypes},
        "ari_overall": float(ari),
        "ari_per_cohort": per_cohort,
        "label_mapping_sustain_to_consensus": {str(k): int(v)
                                               for k, v in mapping.items()},
        "discordance": character,
        "contingency": table,
    }


def main() -> None:
    """Main."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--n-per-cohort", type=int, default=80)
    p.add_argument("--n-subtypes", type=int, default=2)
    p.add_argument("--summary", type=Path, default=SUMMARY,
                   help="Committed subtyping summary to verify against.")
    p.add_argument("--out", type=Path, default=Path("results/agreement"))
    args = p.parse_args()

    report = run_agreement(prepared_summary=args.summary, seed=args.seed,
                           n_per_cohort=args.n_per_cohort,
                           n_subtypes=args.n_subtypes)
    table = report.pop("contingency")

    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "agreement_semisynthetic.json", "w") as f:
        json.dump(report, f, indent=2)
    table.to_csv(args.out / "contingency_semisynthetic.csv")
    print(json.dumps(report, indent=2))
    print(table.to_string())
    print(f"Wrote {args.out}/agreement_semisynthetic.json and "
          "contingency_semisynthetic.csv")


if __name__ == "__main__":
    main()
