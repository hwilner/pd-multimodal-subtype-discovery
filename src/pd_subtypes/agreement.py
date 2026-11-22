"""Cross-method subtype agreement quantification.

Issue #16 machinery: assignment overlap (ARI, contingency table) between
the SuStaIn and multi-view consensus solutions and a characterization of
discordant subjects. Agreement quantification only; no method changes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment


def contingency_table(labels_a: np.ndarray, labels_b: np.ndarray) -> pd.DataFrame:
    """Cross-tabulation of two labelings over the same subjects.

    Args:
        labels_a: First labeling (one entry per subject).
        labels_b: Second labeling over the same subjects.

    Returns:
        Counts matrix indexed by ``labels_a`` values (rows) and
        ``labels_b`` values (columns), both sorted.
    """
    a = pd.Series(np.asarray(labels_a), name="a")
    b = pd.Series(np.asarray(labels_b), name="b")
    return pd.crosstab(a, b)


def optimal_label_mapping(table: pd.DataFrame) -> dict:
    """Maximum-overlap mapping from row labels to column labels.

    Solves the assignment problem on the contingency table so each
    row label is matched to its best-overlapping column label.

    Args:
        table: Contingency table from :func:`contingency_table`.

    Returns:
        Dict mapping each row label to its matched column label.
    """
    rows, cols = linear_sum_assignment(-table.to_numpy())
    return {table.index[r]: table.columns[c] for r, c in zip(rows, cols)}


def discordant_mask(
    labels_a: np.ndarray, labels_b: np.ndarray, mapping: dict
) -> np.ndarray:
    """Boolean mask of subjects whose labels disagree after matching.

    Args:
        labels_a: First labeling (one entry per subject).
        labels_b: Second labeling over the same subjects.
        mapping: Row-label -> column-label mapping from
            :func:`optimal_label_mapping`.

    Returns:
        Boolean array, True where ``mapping[labels_a[i]] != labels_b[i]``.
    """
    a = np.asarray(labels_a)
    b = np.asarray(labels_b)
    mapped = np.array([mapping[v] for v in a])
    return mapped != b


def characterize_discordance(
    features: pd.DataFrame,
    discordant: np.ndarray,
    stages: np.ndarray | None = None,
) -> dict:
    """Compare discordant and concordant subjects.

    Args:
        features: Harmonized feature matrix (subjects x features).
        discordant: Boolean mask from :func:`discordant_mask`.
        stages: Optional per-subject disease stage (SuStaIn stage).

    Returns:
        Dict with the discordance rate, mean |z| profile magnitude per
        group, and — when ``stages`` is given — mean stage per group.
    """
    discordant = np.asarray(discordant, dtype=bool)
    mag = features.abs().mean(axis=1).to_numpy()
    out = {
        "n_subjects": int(len(discordant)),
        "n_discordant": int(discordant.sum()),
        "discordance_rate": float(discordant.mean()),
        "mean_abs_z_concordant": float(mag[~discordant].mean()),
        "mean_abs_z_discordant": float(mag[discordant].mean()),
    }
    if stages is not None:
        stages = np.asarray(stages, dtype=float)
        out["mean_stage_concordant"] = float(stages[~discordant].mean())
        out["mean_stage_discordant"] = float(stages[discordant].mean())
    return out
