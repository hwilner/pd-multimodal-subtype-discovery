"""Tests for the Paper 1 demo progression figure and its source artifact.

Covers issue #15's demo track: ``scripts/run_progression_summary.py`` must
reproduce the committed ``reports/progression/`` artifacts byte-identically
and must refuse to write when the committed summary diverges, and
``reports/paper1/make_figure1.py`` must regenerate
``figure1_progression_demo.svg`` byte-identically with values matching the
committed artifact. No benchmark quantity is re-measured here beyond the
deterministic stand-in pipeline; these tests guard integrity and
determinism only.
"""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PAPER1 = REPO_ROOT / "reports" / "paper1"
SCRIPTS = REPO_ROOT / "scripts"
REPORTS = REPO_ROOT / "reports"
PROGRESSION_JSON = REPORTS / "progression" / "progression_semisynthetic.json"
PROGRESSION_MD = REPORTS / "progression" / "progression_semisynthetic.md"
FIGURE_SVG = PAPER1 / "figure1_progression_demo.svg"

sys.path.insert(0, str(PAPER1))
sys.path.insert(0, str(SCRIPTS))
import make_figure1  # noqa: E402
import run_progression_summary  # noqa: E402


@pytest.fixture(scope="module")
def progression():
    """Load the committed progression summary artifact.

    Returns:
        Parsed ``progression_semisynthetic.json`` dict.
    """
    with open(PROGRESSION_JSON) as fh:
        return json.load(fh)


def test_progression_artifacts_regenerate_byte_identical(tmp_path):
    """Re-running the summary script must reproduce both artifacts exactly.

    Args:
        tmp_path: Pytest temporary directory.
    """
    out = tmp_path / "progression"
    subprocess.run(
        [sys.executable, str(SCRIPTS / "run_progression_summary.py"),
         "--out", str(out)],
        check=True, capture_output=True,
    )
    assert (out / "progression_semisynthetic.json").read_bytes() == \
        PROGRESSION_JSON.read_bytes()
    assert (out / "progression_semisynthetic.md").read_bytes() == \
        PROGRESSION_MD.read_bytes()


def test_progression_values_match_recomputation(progression):
    """The committed artifact must equal a fresh pipeline recomputation.

    Args:
        progression: Fixture of the committed artifact.
    """
    recomputed = run_progression_summary.run_progression()
    assert recomputed == progression


def test_refuses_divergent_log_likelihood(tmp_path):
    """A committed summary with a perturbed log-likelihood must refuse.

    Args:
        tmp_path: Pytest temporary directory.
    """
    with open(REPORTS / "subtyping_summary.json") as fh:
        summary = json.load(fh)
    summary["sustain_log_likelihood"] += 1e-6
    bad = tmp_path / "subtyping_summary.json"
    bad.write_text(json.dumps(summary))
    with pytest.raises(SystemExit, match="log-likelihood"):
        run_progression_summary.run_progression(prepared_summary=bad)


def test_refuses_divergent_ari(tmp_path):
    """A committed summary with a perturbed ARI must refuse.

    Args:
        tmp_path: Pytest temporary directory.
    """
    with open(REPORTS / "subtyping_summary.json") as fh:
        summary = json.load(fh)
    summary["sustain_vs_consensus_ari"] += 1e-6
    bad = tmp_path / "subtyping_summary.json"
    bad.write_text(json.dumps(summary))
    with pytest.raises(SystemExit, match="ARI"):
        run_progression_summary.run_progression(prepared_summary=bad)


def test_figure_regenerates_byte_identical(tmp_path):
    """Re-running make_figure1.py must reproduce the committed SVG exactly.

    Args:
        tmp_path: Pytest temporary directory.
    """
    out = tmp_path / "figure.svg"
    subprocess.run(
        [sys.executable, str(PAPER1 / "make_figure1.py"), "--out", str(out)],
        check=True, capture_output=True,
    )
    assert out.read_bytes() == FIGURE_SVG.read_bytes()


def test_figure_is_deterministic_across_hash_seeds(tmp_path):
    """SVG output must not depend on PYTHONHASHSEED.

    Args:
        tmp_path: Pytest temporary directory.
    """
    outs = []
    for i, seed in enumerate(("0", "42")):
        out = tmp_path / f"figure_{i}.svg"
        subprocess.run(
            [sys.executable, str(PAPER1 / "make_figure1.py"),
             "--out", str(out)],
            check=True, capture_output=True,
            env={"PYTHONHASHSEED": seed, "PATH": "/usr/bin:/bin"},
        )
        outs.append(out.read_bytes())
    assert outs[0] == outs[1]


def test_figure_refuses_missing_artifact(tmp_path):
    """The renderer must fail closed when the source artifact is absent.

    Args:
        tmp_path: Pytest temporary directory.
    """
    proc = subprocess.run(
        [sys.executable, str(PAPER1 / "make_figure1.py"),
         "--reports", str(tmp_path), "--out", str(tmp_path / "f.svg")],
        capture_output=True,
    )
    assert proc.returncode != 0
    assert b"Missing committed artifact" in proc.stderr
    assert not (tmp_path / "f.svg").exists()


def test_figure_is_well_formed_and_labeled():
    """The SVG must parse as XML and carry the not-real-data disclaimer."""
    root = ET.parse(FIGURE_SVG).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    text = FIGURE_SVG.read_text()
    assert "not real participant data" in text
    assert "reports/progression/progression_semisynthetic.json" in text
    # No positional variance is estimated by the committed model; the
    # figure must say so rather than draw invented panels.
    assert "no positional variance" in text


def test_figure_values_match_committed_artifact(progression):
    """Every panel and bar in the SVG must match the committed artifact.

    Args:
        progression: Fixture of the committed artifact.
    """
    text = FIGURE_SVG.read_text()
    max_count = max(
        count for sub in progression["subtypes"]
        for count in sub["stage_histogram"]
    )
    for x0, sub in zip(make_figure1.PANEL_X, progression["subtypes"]):
        assert f"Subtype {sub['subtype']} (n = {sub['n_subjects']})" in text
        for i, feature in enumerate(sub["event_order"]):
            assert f"{i + 1}. {feature}" in text
        for stage, count in enumerate(sub["stage_histogram"]):
            x = x0 + 14 + stage * (make_figure1.BAR_W
                                   + make_figure1.BAR_GAP)
            height = count / max_count * make_figure1.HIST_MAX_H
            y = make_figure1.HIST_BASE_Y - height
            bar = (
                f'<rect x="{x}" y="{y:.2f}" width="{make_figure1.BAR_W}" '
                f'height="{height:.2f}" fill="#756bb1"/>'
            )
            assert bar in text
            assert f'<text x="{x + make_figure1.BAR_W / 2:.0f}" ' \
                f'y="{y - 3:.2f}" font-size="8" text-anchor="middle">' \
                f"{count}</text>" in text


def test_counts_match_committed_subtype_counts(progression):
    """Per-subtype n must equal the committed per-cohort counts table.

    Args:
        progression: Fixture of the committed artifact.
    """
    counts = pd.read_csv(REPORTS / "subtype_counts_by_cohort.csv")
    totals = {
        int(col.rsplit("_", 1)[-1]): int(counts[col].sum())
        for col in counts.columns if col.startswith("subtype_")
    }
    for sub in progression["subtypes"]:
        assert sub["n_subjects"] == totals[sub["subtype"]]
        assert sum(sub["stage_histogram"]) == sub["n_subjects"]
    assert sum(totals.values()) == progression["n_subjects"] == 240


def test_markdown_report_quotes_artifact(progression):
    """Doc-drift guard: the .md report must quote the artifact values.

    Args:
        progression: Fixture of the committed artifact.
    """
    text = PROGRESSION_MD.read_text()
    for sub in progression["subtypes"]:
        assert f"Subtype {sub['subtype']} (n = {sub['n_subjects']}, " \
            f"median stage {sub['median_stage']:.1f})" in text
        for i, feature in enumerate(sub["event_order"]):
            assert f"| {i + 1} | {feature} | " \
                f"{progression['feature_views'][feature]} |" in text
    assert f"| Fitted-vs-planted label ARI | " \
        f"{progression['fitted_vs_planted_ari']:.3f} |" in text


def test_results_doc_embeds_figure1(progression):
    """Doc-drift guard: docs/RESULTS.md must embed and caption the figure.

    Args:
        progression: Fixture of the committed artifact.
    """
    doc = (REPO_ROOT / "docs" / "RESULTS.md").read_text()
    assert "Figure 1 (demo, semi-synthetic stand-in)" in doc
    assert "reports/paper1/figure1_progression_demo.svg" in doc
    assert "reports/paper1/make_figure1.py" in doc
    ari = progression["fitted_vs_planted_ari"]
    assert f"{ari:.3f}" in doc
    for sub in progression["subtypes"]:
        assert f"n = {sub['n_subjects']}" in doc
        tau = sub["planted_match"]["position_kendall_tau"]
        assert f"{tau:.2f}" in doc
