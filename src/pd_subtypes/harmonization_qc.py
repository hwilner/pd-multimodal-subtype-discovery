"""Harmonization quality-control diagnostics.

Pre/post-correction batch-effect diagnostics for the cross-cohort
harmonization pipeline (:mod:`pd_subtypes.harmonize`): cohort variance
decomposition (eta^2), a cross-validated cohort-classification probe,
cohort mean-shift magnitudes, and biological-signal preservation against
reference (e.g. planted or published) subtype labels.

Issue #17 machinery: QC reporting only; no method changes. On the
semi-synthetic stand-in the planted subtype labels serve as the
biological signal that harmonization must preserve.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict


def cohort_eta_squared(features: pd.DataFrame, cohort: pd.Series) -> pd.Series:
    """Per-feature share of variance explained by cohort (eta^2).

    Eta^2 = SS_between / SS_total with cohort as the grouping factor.
    A successful batch correction drives this toward 0 for every
    feature.

    Args:
        features: Rows are subjects, columns are features.
        cohort: Cohort label per row, aligned with ``features.index``.

    Returns:
        Per-feature eta^2 in [0, 1], Series name ``"cohort_eta2"``.
    """
    cohort = pd.Series(cohort, index=features.index)
    out = {}
    for col in features.columns:
        x = features[col].to_numpy(dtype=float)
        total = float(((x - x.mean()) ** 2).sum())
        between = 0.0
        for c in cohort.unique():
            block = x[(cohort == c).to_numpy()]
            between += len(block) * float((block.mean() - x.mean()) ** 2)
        out[col] = between / total if total > 0 else 0.0
    return pd.Series(out, name="cohort_eta2")


def cohort_classification_probe(
    features: pd.DataFrame,
    cohort: pd.Series,
    n_splits: int = 5,
    random_state: int = 0,
) -> float:
    """Cross-validated accuracy of a linear probe predicting cohort.

    A multinomial logistic-regression probe is evaluated with seeded
    stratified cross-validation. High accuracy means cohort identity is
    linearly decodable from the features (residual batch effect);
    chance level is 1 / n_cohorts.

    Args:
        features: Rows are subjects, columns are features.
        cohort: Cohort label per row, aligned with ``features.index``.
        n_splits: Number of stratified folds.
        random_state: Seed for the fold shuffle.

    Returns:
        Cross-validated cohort-classification accuracy in [0, 1].
    """
    cohort = pd.Series(cohort, index=features.index)
    X = features.to_numpy(dtype=float)
    y = cohort.to_numpy()
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True,
                          random_state=random_state)
    clf = LogisticRegression(max_iter=5000)
    pred = cross_val_predict(clf, X, y, cv=skf)
    return float((pred == y).mean())


def cohens_d_by_group(features: pd.DataFrame, labels: pd.Series) -> pd.Series:
    """Per-feature Cohen's d between two groups.

    Args:
        features: Rows are subjects, columns are features.
        labels: Binary group label per row, aligned with
            ``features.index``; exactly two distinct values required.

    Returns:
        Per-feature signed Cohen's d (group 1 minus group 0, pooled SD).

    Raises:
        ValueError: If ``labels`` does not take exactly two values.
    """
    labels = pd.Series(labels, index=features.index)
    groups = sorted(labels.unique())
    if len(groups) != 2:
        raise ValueError(f"Need exactly 2 groups, got {groups}")
    a = features[(labels == groups[0]).to_numpy()].to_numpy(dtype=float)
    b = features[(labels == groups[1]).to_numpy()].to_numpy(dtype=float)
    pooled = np.sqrt((a.var(axis=0, ddof=0) + b.var(axis=0, ddof=0)) / 2)
    d = (b.mean(axis=0) - a.mean(axis=0)) / (pooled + 1e-12)
    return pd.Series(d, index=features.columns, name="cohens_d")


def subtype_signal_preservation(
    pre: pd.DataFrame,
    post: pd.DataFrame,
    labels: pd.Series,
    meaningful_d: float = 0.2,
) -> dict:
    """Quantify how well a biological contrast survives correction.

    Computes the per-feature Cohen's d between the two reference groups
    before and after correction, then reports their Pearson correlation
    and the number of sign flips among features whose pre-correction
    contrast is meaningful (|d| > ``meaningful_d``).

    Args:
        pre: Feature matrix before correction (subjects x features).
        post: Feature matrix after correction, same rows/columns.
        labels: Binary reference (e.g. planted subtype) label per row.
        meaningful_d: |d| threshold for counting a sign flip.

    Returns:
        Dict with ``contrast_correlation`` (float), ``n_meaningful``
        (int), ``n_sign_flips`` (int), and the per-feature ``d_pre`` /
        ``d_post`` Series.
    """
    d_pre = cohens_d_by_group(pre, labels)
    d_post = cohens_d_by_group(post, labels)
    meaningful = d_pre.abs() > meaningful_d
    flips = int(((np.sign(d_pre) != np.sign(d_post)) & meaningful).sum())
    return {
        "contrast_correlation": float(np.corrcoef(d_pre, d_post)[0, 1]),
        "n_meaningful": int(meaningful.sum()),
        "n_sign_flips": flips,
        "d_pre": d_pre,
        "d_post": d_post,
    }
