"""Multi-view clustering comparator.

Computes a per-view embedding (PCA) and clustering per modality, then
combines them via consensus (co-association) clustering to obtain a
multimodal solution. Used as a comparator to SuStaIn subtyping.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score


def per_view_embeddings(
    views: dict[str, pd.DataFrame], n_components: int = 2
) -> dict[str, np.ndarray]:
    """PCA embedding per view (modality).

    Args:
        views: Mapping of view name -> feature matrix
            (subjects x features).
        n_components: Number of PCA components per view (capped at the
            view's feature count).

    Returns:
        Mapping of view name -> (subjects x n_components) embedding array.
    """
    return {
        name: PCA(
            n_components=min(n_components, X.shape[1]), random_state=0
        ).fit_transform(X)
        for name, X in views.items()
    }


def per_view_clustering(
    views: dict[str, pd.DataFrame], n_clusters: int, n_components: int = 2
) -> dict[str, np.ndarray]:
    """KMeans clustering of each view's PCA embedding.

    Args:
        views: Mapping of view name -> feature matrix
            (subjects x features).
        n_clusters: Number of clusters per view.
        n_components: Number of PCA components computed per view before
            clustering.

    Returns:
        Mapping of view name -> integer cluster label per subject.
    """
    emb = per_view_embeddings(views, n_components)
    return {
        name: KMeans(n_clusters=n_clusters, n_init=10, random_state=0).fit_predict(E)
        for name, E in emb.items()
    }


def _align_views_by_subject(
    views: dict[str, pd.DataFrame]
) -> dict[str, pd.DataFrame]:
    """Restrict every view to the subjects they share, in a common order.

    The co-association matrix is built by comparing row ``i`` of one view's
    labels with row ``i`` of another's, so it pairs subjects by row
    position. Aligning the views by subject label first makes that pairing
    correct regardless of the order each view happens to list its subjects
    in.

    Args:
        views: Mapping of view name -> feature matrix over a shared subject
            set.

    Returns:
        Mapping of view name -> feature matrix restricted to the shared
        subjects, all in the same order.

    Raises:
        ValueError: If ``views`` is empty, or if the views share no
            subjects.
    """
    if not views:
        raise ValueError("At least one view is required for consensus clustering.")
    subjects: pd.Index | None = None
    for X in views.values():
        if subjects is None:
            subjects = X.index
        else:
            # Keep the order of the first view so that the shared subject
            # order does not depend on which view happens to be inspected.
            subjects = subjects[subjects.isin(X.index)]
    if subjects is None or len(subjects) == 0:
        raise ValueError(
            "The views share no subjects, so a consensus clustering over "
            "them is undefined."
        )
    return {name: X.loc[subjects] for name, X in views.items()}


def consensus_clustering(
    views: dict[str, pd.DataFrame], n_clusters: int, n_components: int = 2
) -> np.ndarray:
    """Consensus (co-association) clustering across views.

    Builds the average co-association matrix over per-view clusterings
    and applies agglomerative clustering to the consensus distance.

    The views are aligned by subject label before clustering, so they need
    to cover the same subjects but need not list them in the same order.

    Args:
        views: Mapping of view name -> feature matrix over a shared
            subject set.
        n_clusters: Number of consensus clusters.
        n_components: Number of PCA components per view used by the
            underlying per-view clusterings.

    Returns:
        Integer consensus cluster label per subject, in the order of the
        shared subject index.

    Raises:
        ValueError: If ``views`` is empty, or if the views share no
            subjects.
    """
    aligned = _align_views_by_subject(views)
    labels = per_view_clustering(aligned, n_clusters, n_components)
    subjects = next(iter(aligned.values())).index
    n = len(subjects)
    coassoc = np.zeros((n, n))
    for lab in labels.values():
        coassoc += (lab[:, None] == lab[None, :]).astype(float)
    coassoc /= len(labels)
    distance = 1.0 - coassoc
    return AgglomerativeClustering(
        n_clusters=n_clusters, metric="precomputed", linkage="average"
    ).fit_predict(distance)


def multiview_agreement(labels_a: np.ndarray, labels_b: np.ndarray) -> float:
    """Adjusted Rand index between two labelings (e.g. SuStaIn vs consensus).

    Args:
        labels_a: First integer labeling (one entry per subject).
        labels_b: Second integer labeling over the same subjects.

    Returns:
        Adjusted Rand index in [-1, 1]; 1.0 is perfect agreement.
    """
    return float(adjusted_rand_score(labels_a, labels_b))
