"""Tests for the cross-method agreement machinery (issue #16, demo track).

Covers ``pd_subtypes.agreement`` and the integrity of the committed
semi-synthetic agreement report under ``results/agreement/``: it must
regenerate byte-identically, its headline ARI must match the committed
pipeline summary exactly, and the contingency table must be consistent
with the committed subtype counts. All numbers are measured on the
semi-synthetic stand-in (published summary statistics; not real
participant data).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from pd_subtypes import agreement

REPO_ROOT = Path(__file__).resolve().parents[1]
AGREE_DIR = REPO_ROOT / "results" / "agreement"
AGREE_JSON = AGREE_DIR / "agreement_semisynthetic.json"
CONTINGENCY_CSV = AGREE_DIR / "contingency_semisynthetic.csv"
SUMMARY_JSON = REPO_ROOT / "reports" / "subtyping_summary.json"
COUNTS_CSV = REPO_ROOT / "reports" / "subtype_counts_by_cohort.csv"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import run_agreement  # noqa: E402


def test_contingency_table_counts():
    """Contingency entries must sum to n and margins must match inputs."""
    a = np.array([0, 0, 1, 1, 1])
    b = np.array([1, 0, 1, 0, 1])
    table = agreement.contingency_table(a, b)
    assert table.to_numpy().sum() == 5
    assert table.loc[1, 1] == 2
    assert table.sum(axis=1).to_dict() == {0: 2, 1: 3}


def test_optimal_mapping_is_permutation():
    """The matched mapping must be a bijection over the label set."""
    rng = np.random.default_rng(0)
    a = rng.integers(0, 3, 200)
    b = (a + (rng.random(200) < 0.2)) % 3
    table = agreement.contingency_table(a, b)
    mapping = agreement.optimal_label_mapping(table)
    assert sorted(mapping.values()) == sorted(table.columns)


def test_discordant_mask_and_characterization():
    """Discordance bookkeeping must be internally consistent."""
    features = __import__("pandas").DataFrame(
        np.arange(20, dtype=float).reshape(5, 4))
    a = np.array([0, 0, 1, 1, 1])
    b = np.array([0, 1, 1, 0, 1])
    table = agreement.contingency_table(a, b)
    mapping = agreement.optimal_label_mapping(table)
    disc = agreement.discordant_mask(a, b, mapping)
    out = agreement.characterize_discordance(features, disc,
                                             stages=np.arange(5))
    assert out["n_subjects"] == 5
    assert out["n_discordant"] == int(disc.sum())
    assert 0.0 <= out["discordance_rate"] <= 1.0
    assert "mean_stage_discordant" in out


def test_committed_report_matches_recomputation():
    """The committed JSON must equal a fresh measured run.

    Also pins the headline ARI to the committed pipeline summary: the
    script itself refuses to write on mismatch, and this test pins the
    committed artifact to the same invariant.
    """
    committed = json.loads(AGREE_JSON.read_text())
    fresh = run_agreement.run_agreement()
    fresh.pop("contingency")
    assert committed == fresh
    summary = json.loads(SUMMARY_JSON.read_text())
    assert committed["ari_overall"] == \
        pytest.approx(summary["sustain_vs_consensus_ari"], abs=1e-12)


def test_contingency_consistent_with_committed_counts():
    """Contingency margins must reproduce the committed subtype totals."""
    import pandas as pd
    table = pd.read_csv(CONTINGENCY_CSV, index_col=0)
    committed = json.loads(AGREE_JSON.read_text())
    counts = pd.read_csv(COUNTS_CSV)
    sustain_totals = counts[["subtype_0", "subtype_1"]].sum()
    assert int(table.sum(axis=1).iloc[0]) == int(sustain_totals.iloc[0])
    assert int(table.sum(axis=1).iloc[1]) == int(sustain_totals.iloc[1])
    n_disc = committed["discordance"]["n_discordant"]
    mapping = committed["label_mapping_sustain_to_consensus"]
    off_diag = sum(
        int(table.loc[s, c])
        for s in table.index for c in table.columns
        if str(s) not in mapping or mapping[str(s)] != int(c))
    assert off_diag == n_disc


def test_committed_artifacts_byte_parity(tmp_path):
    """The committed JSON/CSV must regenerate byte-identically.

    Args:
        tmp_path: Pytest temporary directory.
    """
    out = tmp_path / "agreement"
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "run_agreement.py"),
         "--out", str(out)],
        check=True, capture_output=True, cwd=REPO_ROOT,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(REPO_ROOT / "src"),
             "PYTHONHASHSEED": "0"},
    )
    assert (out / "agreement_semisynthetic.json").read_bytes() == \
        AGREE_JSON.read_bytes()
    assert (out / "contingency_semisynthetic.csv").read_bytes() == \
        CONTINGENCY_CSV.read_bytes()


def test_committed_report_labels_scope():
    """The committed report must carry the not-real-data disclaimer."""
    committed = json.loads(AGREE_JSON.read_text())
    assert "not real participant data" in committed["scope"].lower()
    assert "semi-synthetic" in committed["scope"].lower()
