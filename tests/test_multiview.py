"""Tests for subject alignment in pd_subtypes.multiview.

The consensus co-association matrix pairs subjects by row position, so the
views must be aligned by subject label before clustering. Otherwise the
consensus silently pairs unrelated subjects and returns a different
partition, or fails with a numpy broadcast error that says nothing about
the real cause.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

from pd_subtypes import multiview, simulate


@pytest.fixture(scope="module")
def four_views():
    """Four simulated views over the same ninety subjects.

    Returns:
        Mapping of view name -> feature matrix.
    """
    ds = simulate.simulate_dataset(
        n_per_cohort=30, n_subtypes=2, signal=2.0, noise=0.8,
        batch_shift=1.5, random_state=42,
    )
    return dict(ds.views)


def _shuffled_rows(views, names, seed=11):
    """Return a copy of ``views`` with some views' rows permuted.

    Args:
        views: Mapping of view name -> feature matrix.
        names: Names of the views whose row order to permute.
        seed: Seed for the permutation.

    Returns:
        Mapping of view name -> feature matrix, same keys and subject sets.
    """
    out = dict(views)
    rng = np.random.default_rng(seed)
    for name in names:
        out[name] = views[name].iloc[rng.permutation(len(views[name]))]
    return out


def test_consensus_is_invariant_to_view_row_order(four_views):
    """A view listed in a different row order must not change the consensus.

    The co-association matrix pairs row i of one view with row i of
    another, so a permuted row order pairs unrelated subjects and yields a
    different partition. Aligning the views by subject label removes that.

    Args:
        four_views: Fixture of four simulated views.
    """
    aligned = multiview.consensus_clustering(four_views, n_clusters=2)
    reordered = multiview.consensus_clustering(
        _shuffled_rows(four_views, ("imaging", "csf")), n_clusters=2
    )
    np.testing.assert_array_equal(reordered, aligned)


def test_consensus_uses_only_subjects_shared_by_every_view(four_views):
    """Subjects missing from one view must be left out, not mispaired.

    Args:
        four_views: Fixture of four simulated views.
    """
    partial = dict(four_views)
    partial["csf"] = four_views["csf"].drop(index=four_views["csf"].index[:5])
    labels = multiview.consensus_clustering(partial, n_clusters=2)
    assert len(labels) == len(four_views["clinical"]) - 5


def test_consensus_rejects_views_without_shared_subjects(four_views):
    """Views covering disjoint subjects have no consensus to compute.

    Args:
        four_views: Fixture of four simulated views.
    """
    disjoint = {
        "clinical": four_views["clinical"],
        "imaging": four_views["imaging"].rename(
            index=lambda s: f"T{s.split('-', 1)[1]}"
        ),
    }
    with pytest.raises(ValueError, match="share no subjects"):
        multiview.consensus_clustering(disjoint, n_clusters=2)


def test_consensus_rejects_an_empty_view_mapping():
    """An empty mapping has no subjects to cluster."""
    with pytest.raises(ValueError, match="At least one view"):
        multiview.consensus_clustering({}, n_clusters=2)


def test_consensus_recovers_planted_groups_when_views_are_aligned():
    """The consensus must recover the planted two-group structure."""
    rng = np.random.default_rng(0)
    index = [f"S{i:02d}" for i in range(20)]
    groups = np.array([0] * 10 + [1] * 10)
    views = {}
    for name in ("a", "b"):
        values = np.column_stack(
            [groups * 10.0, rng.normal(scale=0.1, size=(20, 3))]
        )
        views[name] = pd.DataFrame(
            values, index=index, columns=[f"{name}_f{j}" for j in range(4)]
        )
    labels = multiview.consensus_clustering(views, n_clusters=2)
    assert adjusted_rand_score(groups, labels) == 1.0
