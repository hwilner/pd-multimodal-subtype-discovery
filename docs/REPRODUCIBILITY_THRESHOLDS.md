# Cross-Cohort Reproducibility Thresholds — Proposal

**Status: PROPOSAL — pending owner adoption.** This document pre-registers a
*proposed* decision rule for issue #18 (cross-cohort reproducibility metrics
and validation report). It contains **no measured results** and changes no
analysis behaviour. The thresholds below are a default proposal; the owner may
amend them freely **until issue #11 (apply the assignment model to held-out
cohorts) starts running on real data**. From that point on the thresholds are
frozen, and any later change must be recorded here as a dated amendment with
its reason — that is what makes the rule a pre-registration rather than a
post-hoc rationalization.

**Why this document exists.** METHODS.md fixes the *metrics* (assignment ARI
and subtype-signature correlation) but deliberately does not say what counts
as "replicated". If the threshold is chosen after seeing the held-out numbers,
the reproducibility claim is unfalsifiable. This proposal removes that degree
of freedom while it is still free.

## Metrics (already fixed in METHODS.md)

For each held-out cohort (PDBP, BioFIND, LCC), with the assignment model
frozen on the PPMI discovery solution:

| Metric | Definition | Question it answers |
|---|---|---|
| Assignment ARI | Adjusted Rand index between transferred assignments and an independent re-clustering of the held-out cohort | Do the transferred labels agree with what the discovery method would have said on this cohort? |
| Subtype-signature correlation | Per-subtype correlation between the PPMI centroid and the held-out cohort's centroid, after maximum-correlation label matching | Does each subtype's biomarker profile look the same in the held-out cohort? |

Both metrics are reported **per cohort, for every held-out cohort** — no
picking the best one.

## Proposed thresholds

| Symbol | Value | Meaning |
|---|---|---|
| `ari_replicated` | 0.5 | Assignment ARI at or above this supports stable transferred labels |
| `ari_partial` | 0.3 | Below this, transferred labels are treated as unstable |
| `signature_replicated` | 0.8 | Minimum per-subtype signature correlation supporting preserved biology |
| `signature_partial` | 0.6 | Below this, the subtype signature is treated as not preserved |

Boundaries are inclusive upward: exactly 0.5 counts as replicated-tier ARI,
exactly 0.3 as partial-tier. The signature condition uses the **minimum** over
subtypes (the weakest subtype decides), because a solution where one subtype
replicates and another does not is not a replicated solution.

## Proposed verdict rule (per held-out cohort)

1. **Replicated** — ARI ≥ 0.5 **and** minimum signature correlation ≥ 0.8.
2. **Not replicated** — ARI < 0.3 **and** minimum signature correlation < 0.6.
3. **Partially replicated** — everything else, including the two informative
   discordant patterns:
   - ARI < 0.3 with signatures ≥ 0.8: *labels unstable, biology preserved* —
     the subtype structure transfers but borderline subjects shuffle.
   - ARI ≥ 0.5 with signatures < 0.6: *assignments stable, signatures diverge*
     — suspicious; check for residual batch effects before any
     interpretation (see METHODS.md, "Batch vs. biology").

**Overall claim rule:** "the subtypes replicate across cohorts" may be claimed
only if **every** held-out cohort reaches *replicated*. One replicating and
one failing cohort is reported exactly as that — a mixed result — with the
per-cohort table, never as an average.

## Rationale for the proposed values

- **ARI 0.5 / 0.3.** ARI is chance-corrected (0 = chance-level agreement), so
  the question is how far above chance is convincing. The semi-synthetic
  stand-in — planted subtypes under idealized conditions — yields 0.95/1.0,
  so a real-data value near 1 is not required for the method to be working;
  conversely a real-data value below 0.3 (roughly "a third of the way from
  chance to perfect") is too weak to support a subtype claim. The 0.3–0.5
  band is deliberately a *partial* zone rather than a pass: borderline
  transfer should be reported, not resolved by fiat. These are judgment
  values, not citations; the owner may substitute literature-anchored values
  at adoption time.
- **Signature correlation 0.8 / 0.6.** The signature is the biologically
  interpretable object (which biomarkers define the subtype). On harmonized
  z-scored features, a centroid correlation of 0.8 means the held-out cohort
  preserves the *shape* of the subtype profile; below 0.6 the profile is
  materially different. Using the minimum over subtypes prevents a strong
  motor-first subtype from carrying a vanished cognitive-first one.
- **Why two tiers at all.** METHODS.md already explains that the two metrics
  dissociate ("labels unstable" vs. "biology doesn't replicate"). A single
  cutoff would force that dissociation into pass/fail and hide exactly the
  diagnostic signal triangulation is for.

## Contract for the validation report (`reports/validation/`, issue #18)

When #11 unblocks, the validation report must contain, per held-out cohort:

1. Assignment ARI with the label-matching procedure named.
2. Per-subtype signature correlations (all of them, not just the minimum).
3. The verdict from the rule above, computed by
   `pd_subtypes.reproducibility.replication_verdict` — not by hand.
4. Soft-assignment confidence summary (the `predict_proba` distribution) as a
   diagnostic, clearly labelled *diagnostic, not a gate* — it does not enter
   the verdict.
5. A statement of which thresholds version (this document, with amendment
   history) the verdicts were computed under.

## Amendment history

| Date | Change | Reason |
|---|---|---|
| 2026-11-27 | Initial proposal (automation run) | Issue #18 pre-registration gap identified in the readiness audit; proposed ahead of any real-data run |

*Semi-synthetic caveat: the committed stand-in numbers (ARI 0.950/1.000,
signatures 0.997/0.990) are a ceiling check showing the proposed tiers are
attainable when planted structure exists; they were **not** used to calibrate
the cutoffs, which are stated as round judgment values.*
