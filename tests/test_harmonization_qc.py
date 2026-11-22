"""Tests for the harmonization QC machinery (issue #17, demo track).

Covers the diagnostic functions in ``pd_subtypes.harmonization_qc`` and
the integrity of the committed semi-synthetic QC report under
``reports/harmonization/``: it must regenerate byte-identically and its
headline numbers must match recomputation. All numbers are measured on
the semi-synthetic stand-in (published summary statistics; not real
participant data).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pd_subtypes import amppd, harmonize, harmonization_qc

REPO_ROOT = Path(__file__).resolve().parents[1]
QC_DIR = REPO_ROOT / "reports" / "harmonization"
QC_JSON = QC_DIR / "qc_semisynthetic.json"
QC_MD = QC_DIR / "qc_semisynthetic.md"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import run_harmonization_qc  # noqa: E402


@pytest.fixture(scope="module")
def standin():
    """Generate the semi-synthetic stand-in (committed defaults).

    Returns:
        Tuple of (per-view matrices dict, cohort Series, dataset).
    """
    ds = amppd.simulate_semi_synthetic()
    views = dict(ds.views)
    views["cohort"] = ds.cohort
    matrices, cohort = amppd.build_feature_matrices(views)
    return matrices, cohort, ds


def test_eta_squared_bounds_and_effect(standin):
    """Eta^2 lies in [0, 1] and harmonization must shrink it.

    Args:
        standin: Fixture of staged semi-synthetic matrices.
    """
    matrices, cohort, _ = standin
    for name, pre in matrices.items():
        post = harmonize.harmonize(pre, cohort)
        eta_pre = harmonization_qc.cohort_eta_squared(pre, cohort)
        eta_post = harmonization_qc.cohort_eta_squared(post, cohort)
        assert ((eta_pre >= 0) & (eta_pre <= 1)).all()
        assert (eta_post < eta_pre).all(), name
        assert eta_post.max() < 1e-6, name


def test_cohort_probe_drops_to_chance_or_below(standin):
    """The cohort probe must fall to (or below) chance post-correction.

    Below-chance accuracy is a legitimate measured outcome here:
    per-cohort moment equalization makes train/test deviations
    anti-correlated under CV. The test pins direction, not a point value.

    Args:
        standin: Fixture of staged semi-synthetic matrices.
    """
    matrices, cohort, _ = standin
    pre_all = pd.concat(matrices.values(), axis=1)
    post_all = pd.concat(
        [harmonize.harmonize(X, cohort) for X in matrices.values()],
        axis=1)
    chance = 1.0 / cohort.nunique()
    pre = harmonization_qc.cohort_classification_probe(pre_all, cohort)
    post = harmonization_qc.cohort_classification_probe(post_all, cohort)
    assert pre > chance + 0.2
    assert post <= chance + 1e-9


def test_subtype_signal_preserved(standin):
    """The planted subtype contrast must survive harmonization.

    Args:
        standin: Fixture of staged semi-synthetic matrices.
    """
    matrices, cohort, ds = standin
    pre_all = pd.concat(matrices.values(), axis=1)
    post_all = pd.concat(
        [harmonize.harmonize(X, cohort) for X in matrices.values()],
        axis=1)
    pres = harmonization_qc.subtype_signal_preservation(
        pre_all, post_all, ds.subtype)
    assert pres["contrast_correlation"] > 0.95
    assert pres["n_sign_flips"] == 0
    assert pres["n_meaningful"] > 0


def test_cohens_d_rejects_non_binary_labels(standin):
    """Cohen's d helper must refuse non-binary group labels.

    Args:
        standin: Fixture of staged semi-synthetic matrices.
    """
    matrices, cohort, _ = standin
    with pytest.raises(ValueError, match="exactly 2 groups"):
        harmonization_qc.cohens_d_by_group(
            pd.concat(matrices.values(), axis=1), cohort)


def test_committed_qc_report_matches_recomputation():
    """The committed JSON report must equal a fresh measured run."""
    committed = json.loads(QC_JSON.read_text())
    assert committed == run_harmonization_qc.run_qc()


def test_committed_qc_markdown_byte_parity(tmp_path):
    """The committed Markdown must regenerate byte-identically.

    Args:
        tmp_path: Pytest temporary directory.
    """
    out = tmp_path / "harmonization"
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" /
                             "run_harmonization_qc.py"),
         "--out", str(out)],
        check=True, capture_output=True,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(REPO_ROOT / "src"),
             "PYTHONHASHSEED": "0"},
    )
    assert (out / "qc_semisynthetic.md").read_bytes() == \
        QC_MD.read_bytes()
    assert (out / "qc_semisynthetic.json").read_bytes() == \
        QC_JSON.read_bytes()


def test_qc_markdown_labels_scope():
    """The committed report must carry the not-real-data disclaimer."""
    text = QC_MD.read_text()
    assert "not real participant data" in text.lower()
    assert "semi-synthetic" in text.lower()
