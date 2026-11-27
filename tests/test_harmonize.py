"""Tests for cohort-label handling in pd_subtypes.harmonize.

A subject without a cohort label cannot be placed in any cohort block.
The harmonization routines must say so, rather than quietly returning a
matrix in which that subject sits on a completely different scale from
every other row.
"""

import numpy as np
import pandas as pd
import pytest

from pd_subtypes import harmonize


@pytest.fixture
def cohort_frame():
    """Two cohorts over twelve subjects.

    Returns:
        Tuple of (feature matrix, cohort labels).
    """
    rng = np.random.default_rng(0)
    index = [f"S{i:02d}" for i in range(12)]
    features = pd.DataFrame(
        rng.normal(size=(12, 3)), index=index, columns=["a", "b", "c"]
    )
    cohort = pd.Series(["PPMI"] * 6 + ["PDBP"] * 6, index=index)
    return features, cohort


def test_zscore_within_cohort_rejects_unlabelled_subject(cohort_frame):
    """An unlabelled subject must be rejected, not silently left raw.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    unlabelled = cohort.drop("S07")
    with pytest.raises(ValueError, match="no cohort label") as excinfo:
        harmonize.zscore_within_cohort(features, unlabelled)
    # The error must name the offending subject, not just the count.
    assert "S07" in str(excinfo.value)


def test_combat_batch_correction_rejects_unlabelled_subject(cohort_frame):
    """ComBat-style correction must reject an unlabelled subject too.

    Without this check the subject's row is never written, so it holds
    whatever np.empty_like handed out.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    unlabelled = cohort.drop("S07")
    with pytest.raises(ValueError, match="no cohort label") as excinfo:
        harmonize.combat_batch_correction(features, unlabelled)
    assert "S07" in str(excinfo.value)


def test_harmonize_rejects_unlabelled_subject(cohort_frame):
    """The top-level pipeline must reject an unlabelled subject.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    unlabelled = cohort.drop("S07")
    with pytest.raises(ValueError, match="no cohort label"):
        harmonize.harmonize(features, unlabelled)


def test_labelled_subjects_are_all_z_scored(cohort_frame):
    """Every labelled subject must be z-scored within its cohort.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    z = harmonize.zscore_within_cohort(features, cohort)
    for c in cohort.unique():
        block = z[cohort == c]
        assert np.allclose(block.mean(), 0, atol=1e-8)
        assert np.allclose(block.std(ddof=0), 1, atol=1e-6)


def test_zscore_matches_manual_per_cohort_standardization(cohort_frame):
    """The per-cohort z-scores must match a manual computation.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    z = harmonize.zscore_within_cohort(features, cohort)
    for c in cohort.unique():
        mask = cohort == c
        block = features[mask]
        expected = (block - block.mean()) / (block.std(ddof=0) + 1e-8)
        np.testing.assert_allclose(
            z[mask].to_numpy(), expected.to_numpy(), atol=1e-12
        )


def test_cohort_labels_are_matched_by_subject_not_by_position(cohort_frame):
    """Labels are aligned by subject, so their order must not matter.

    Args:
        cohort_frame: Fixture of (features, cohort labels).
    """
    features, cohort = cohort_frame
    reversed_labels = cohort.iloc[::-1]
    np.testing.assert_allclose(
        harmonize.zscore_within_cohort(features, cohort).to_numpy(),
        harmonize.zscore_within_cohort(features, reversed_labels).to_numpy(),
        atol=1e-12,
    )
