"""Cross-cohort reproducibility of subtype assignments.

Trains a subtype assignment model in one cohort (nearest subtype
centroid classifier) and assigns subjects in another cohort, with
agreement metrics for reproducibility audits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score


class SubtypeAssignmentModel:
    """Nearest-centroid subtype assignment model.

    Fit on one cohort's subtype assignments; applied to held-out cohorts
    to test cross-cohort reproducibility.

    Attributes:
        centroids_: Per-subtype mean feature signatures (subtypes x
            features), set by :meth:`fit`.
    """

    def __init__(self) -> None:
        """Initialize the instance."""
        self.centroids_: pd.DataFrame | None = None

    def fit(self, features: pd.DataFrame, labels: np.ndarray) -> "SubtypeAssignmentModel":
        """Estimate subtype centroids (mean signature) in the training cohort.

        Args:
            features: Training-cohort feature matrix (subjects x
                features).
            labels: Subtype label per training subject, aligned with the
                rows of ``features``.

        Returns:
            The fitted model (``self``), with ``centroids_`` set.
        """
        df = features.copy()
        df["_label"] = np.asarray(labels)
        self.centroids_ = df.groupby("_label").mean()
        return self

    def predict(self, features: pd.DataFrame) -> np.ndarray:
        """Assign each subject to the nearest subtype centroid (correlation distance on subtype signatures).

        Args:
            features: Feature matrix for the subjects to assign.

        Returns:
            Subtype label per subject (the nearest centroid's label).

        Raises:
            RuntimeError: If the model has not been fitted.
        """
        if self.centroids_ is None:
            raise RuntimeError("Model not fitted.")
        X = features[self.centroids_.columns].to_numpy(dtype=float)
        C = self.centroids_.to_numpy(dtype=float)
        d = _correlation_distance(X, C)
        return self.centroids_.index.to_numpy()[d.argmin(axis=1)]

    def predict_proba(self, features: pd.DataFrame) -> pd.DataFrame:
        """Soft assignments: softmax over negative correlation distances.

        Args:
            features: Feature matrix for the subjects to assign.

        Returns:
            Per-subject assignment probabilities (subjects x subtypes),
            indexed like ``features`` and columned by subtype label.

        Raises:
            RuntimeError: If the model has not been fitted.
        """
        if self.centroids_ is None:
            raise RuntimeError("Model not fitted.")
        X = features[self.centroids_.columns].to_numpy(dtype=float)
        C = self.centroids_.to_numpy(dtype=float)
        logits = -_correlation_distance(X, C)
        logits -= logits.max(axis=1, keepdims=True)
        p = np.exp(logits)
        p /= p.sum(axis=1, keepdims=True)
        return pd.DataFrame(p, index=features.index, columns=self.centroids_.index)


def _correlation_distance(X: np.ndarray, C: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(axis=1, keepdims=True)
    Cc = C - C.mean(axis=1, keepdims=True)
    num = Xc @ Cc.T
    denom = np.linalg.norm(Xc, axis=1)[:, None] * np.linalg.norm(Cc, axis=1)[None, :]
    return 1.0 - num / (denom + 1e-12)


def assignment_agreement(labels_true: np.ndarray, labels_pred: np.ndarray) -> float:
    """Adjusted Rand index between reference and transferred assignments.

    Args:
        labels_true: Reference subtype labels (one per subject).
        labels_pred: Transferred/predicted labels over the same subjects.

    Returns:
        Adjusted Rand index in [-1, 1]; 1.0 is perfect agreement.
    """
    return float(adjusted_rand_score(labels_true, labels_pred))


def subtype_signature_correlation(
    model: SubtypeAssignmentModel, features: pd.DataFrame, labels: np.ndarray
) -> pd.Series:
    """Correlation between training-cohort subtype signatures and the signatures estimated in a held-out cohort (replication metric).

    Labels are matched by maximum signature correlation.

    Args:
        model: Fitted SubtypeAssignmentModel providing the reference
            (training-cohort) centroids.
        features: Held-out cohort feature matrix.
        labels: Subtype labels estimated in the held-out cohort.

    Returns:
        Signature correlation per reference subtype (greedy maximum-
        correlation label match); Series name is
        ``"signature_correlation"``.
    """
    ref = model.centroids_
    df = features.copy()
    df["_label"] = np.asarray(labels)
    held = df.groupby("_label").mean()[ref.columns]
    out = {}
    used = set()
    for s in ref.index:
        best, best_lab = -np.inf, None
        for h in held.index:
            if h in used:
                continue
            r = float(np.corrcoef(ref.loc[s], held.loc[h])[0, 1])
            if r > best:
                best, best_lab = r, h
        used.add(best_lab)
        out[s] = best
    return pd.Series(out, name="signature_correlation")


@dataclass(frozen=True)
class ReplicationThresholds:
    """Cutoffs for the cross-cohort reproducibility verdict.

    Attributes:
        ari_replicated: Assignment ARI at or above this supports stable
            transferred labels.
        ari_partial: Below this assignment ARI, transferred labels are
            treated as unstable.
        signature_replicated: Minimum per-subtype signature correlation
            supporting preserved subtype biology.
        signature_partial: Below this minimum signature correlation, the
            subtype signature is treated as not preserved.
    """

    ari_replicated: float = 0.5
    ari_partial: float = 0.3
    signature_replicated: float = 0.8
    signature_partial: float = 0.6


#: Proposed default thresholds from docs/REPRODUCIBILITY_THRESHOLDS.md.
#: PROPOSAL ONLY — pending owner adoption; frozen once issue #11 runs on
#: real data. Do not tune these values against observed results.
PROPOSED_THRESHOLDS = ReplicationThresholds()

#: Verdict labels returned by :func:`replication_verdict`.
VERDICT_REPLICATED = "replicated"
VERDICT_PARTIAL = "partially_replicated"
VERDICT_NOT_REPLICATED = "not_replicated"

#: Discordance patterns (the two metrics dissociate; see METHODS.md).
PATTERN_CONCORDANT = "concordant"
PATTERN_CONCORDANT_FAILURE = "concordant_failure"
PATTERN_LABELS_UNSTABLE = "labels_unstable_biology_preserved"
PATTERN_SIGNATURES_DIVERGE = "assignments_stable_signatures_diverge"


@dataclass(frozen=True)
class ReplicationVerdict:
    """Outcome of the reproducibility decision rule for one held-out cohort.

    Attributes:
        verdict: One of ``VERDICT_REPLICATED``, ``VERDICT_PARTIAL``,
            ``VERDICT_NOT_REPLICATED``.
        assignment_ari: The assignment ARI the verdict was computed from.
        min_signature_correlation: Minimum per-subtype signature
            correlation (the weakest subtype decides the signature tier).
        ari_tier: ``"replicated"``, ``"partial"``, or ``"unstable"``.
        signature_tier: ``"replicated"``, ``"partial"``, or
            ``"not_preserved"``.
        pattern: One of the ``PATTERN_*`` constants, naming the
            concordant/discordant configuration of the two metrics.
    """

    verdict: str
    assignment_ari: float
    min_signature_correlation: float
    ari_tier: str
    signature_tier: str
    pattern: str


def _check_finite_unit_interval(name: str, value: float) -> float:
    """Validate a metric value that must be finite and in [-1, 1].

    Args:
        name: Metric name, used in error messages.
        value: Metric value.

    Returns:
        The value as a float.

    Raises:
        ValueError: If the value is not finite or lies outside [-1, 1].
    """
    v = float(value)
    if not np.isfinite(v) or v < -1.0 or v > 1.0:
        raise ValueError(f"{name} must be finite and in [-1, 1]; got {value!r}.")
    return v


def replication_verdict(
    assignment_ari: float,
    signature_correlations: Mapping[str, float],
    thresholds: ReplicationThresholds = PROPOSED_THRESHOLDS,
) -> ReplicationVerdict:
    """Apply the pre-registered reproducibility decision rule to one cohort.

    Implements the proposed rule in docs/REPRODUCIBILITY_THRESHOLDS.md
    (issue #18): replicated requires BOTH stable transferred labels and
    preserved subtype signatures; failure of both is not-replicated; every
    other configuration — including the two informative discordant patterns —
    is partially replicated. The signature tier is decided by the weakest
    subtype. Boundaries are inclusive upward.

    Args:
        assignment_ari: Assignment ARI between the transferred assignments
            and an independent re-clustering of the held-out cohort.
        signature_correlations: Per-subtype signature correlation after
            label matching (at least one subtype required).
        thresholds: Cutoffs to apply; defaults to ``PROPOSED_THRESHOLDS``.

    Returns:
        The verdict with the tier of each metric and the concordance
        pattern.

    Raises:
        ValueError: If ``signature_correlations`` is empty or any metric
            value is non-finite or outside [-1, 1].
    """
    ari = _check_finite_unit_interval("assignment_ari", assignment_ari)
    if not signature_correlations:
        raise ValueError("signature_correlations must name at least one subtype.")
    sig_min = min(
        _check_finite_unit_interval(f"signature_correlations[{k!r}]", v)
        for k, v in signature_correlations.items()
    )

    if ari >= thresholds.ari_replicated:
        ari_tier = "replicated"
    elif ari >= thresholds.ari_partial:
        ari_tier = "partial"
    else:
        ari_tier = "unstable"

    if sig_min >= thresholds.signature_replicated:
        sig_tier = "replicated"
    elif sig_min >= thresholds.signature_partial:
        sig_tier = "partial"
    else:
        sig_tier = "not_preserved"

    ari_ok = ari_tier == "replicated"
    sig_ok = sig_tier == "replicated"
    if ari_ok and sig_ok:
        verdict = VERDICT_REPLICATED
        pattern = PATTERN_CONCORDANT
    elif ari_tier == "unstable" and sig_tier == "not_preserved":
        verdict = VERDICT_NOT_REPLICATED
        pattern = PATTERN_CONCORDANT_FAILURE
    else:
        verdict = VERDICT_PARTIAL
        if ari_tier == "unstable" and sig_ok:
            pattern = PATTERN_LABELS_UNSTABLE
        elif ari_ok and sig_tier == "not_preserved":
            pattern = PATTERN_SIGNATURES_DIVERGE
        else:
            pattern = PATTERN_CONCORDANT

    return ReplicationVerdict(
        verdict=verdict,
        assignment_ari=ari,
        min_signature_correlation=sig_min,
        ari_tier=ari_tier,
        signature_tier=sig_tier,
        pattern=pattern,
    )
