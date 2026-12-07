"""Tests for the cross-cohort validation report (issue #18, demo track).

Covers ``scripts/run_validation.py`` and the integrity of the committed
semi-synthetic validation report under ``reports/validation/``: it must
regenerate byte-identically, its headline metrics must match the
committed pipeline summary, its verdicts must be the known-answer ones
for the stand-in, and it must satisfy all five items of the
pre-registered report contract in ``docs/REPRODUCIBILITY_THRESHOLDS.md``.
All numbers are measured on the semi-synthetic stand-in (published
summary statistics; not real participant data); the verdicts are a
ceiling check, not calibration and not a real-data finding.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from pd_subtypes import reproducibility

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATION_DIR = REPO_ROOT / "reports" / "validation"
VALIDATION_JSON = VALIDATION_DIR / "validation_semisynthetic.json"
VALIDATION_MD = VALIDATION_DIR / "validation_semisynthetic.md"
SUMMARY_JSON = REPO_ROOT / "reports" / "subtyping_summary.json"
RESULTS_MD = REPO_ROOT / "docs" / "RESULTS.md"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import run_validation  # noqa: E402


def test_committed_report_matches_recomputation():
    """The committed JSON must equal a fresh measured run.

    The script itself refuses to write on divergence from the committed
    pipeline summary; this test pins the committed artifact to the same
    invariant.
    """
    committed = json.loads(VALIDATION_JSON.read_text())
    fresh = run_validation.run_validation()
    assert committed == fresh


def test_committed_artifacts_byte_parity(tmp_path):
    """The committed JSON/Markdown must regenerate byte-identically.

    Metrics are recorded at 12 decimal places precisely so that the
    documented last-ULP BLAS drift (root results.md) cannot break this
    parity across environments.

    Args:
        tmp_path: Pytest temporary directory.
    """
    out = tmp_path / "validation"
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "run_validation.py"),
         "--out", str(out)],
        check=True, capture_output=True, cwd=REPO_ROOT,
        env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(REPO_ROOT / "src"),
             "PYTHONHASHSEED": "0"},
    )
    assert (out / "validation_semisynthetic.json").read_bytes() == \
        VALIDATION_JSON.read_bytes()
    assert (out / "validation_semisynthetic.md").read_bytes() == \
        VALIDATION_MD.read_bytes()


def test_verdicts_known_answer_on_stand_in():
    """Stand-in verdicts are the documented ceiling-check outcome.

    Planted structure under idealized conditions must reach
    ``replicated``/``concordant`` in both held-out cohorts, and the
    all-cohorts claim rule must be supported on the stand-in. A change
    here means the pipeline, the thresholds, or the verdict rule moved —
    all three are supposed to be frozen — so it must be loud.
    """
    report = json.loads(VALIDATION_JSON.read_text())
    assert set(report["held_out_cohorts"]) == {"PDBP", "BioFIND"}
    for cohort, d in report["held_out_cohorts"].items():
        assert d["verdict"] == reproducibility.VERDICT_REPLICATED, cohort
        assert d["ari_tier"] == "replicated", cohort
        assert d["signature_tier"] == "replicated", cohort
        assert d["pattern"] == reproducibility.PATTERN_CONCORDANT, cohort
    assert report["claim_supported_on_stand_in"] is True


def test_report_matches_committed_summary():
    """Recorded metrics must match the committed pipeline summary.

    Assignment ARI is combinatorial and must match at 1e-12; the mean
    signature correlation carries the documented last-ULP drift and is
    compared at 1e-9 (the recording precision absorbs it, so both sides
    are compared at the recorded 12 decimal places).
    """
    report = json.loads(VALIDATION_JSON.read_text())
    summary = json.loads(SUMMARY_JSON.read_text())
    for cohort, d in report["held_out_cohorts"].items():
        committed = summary["cross_cohort"][cohort]
        assert d["assignment_ari"] == \
            pytest.approx(committed["assignment_ari"], abs=1e-12)
        assert d["mean_signature_correlation"] == \
            pytest.approx(committed["signature_correlation"], abs=1e-9)
        per_subtype = list(d["signature_correlations_per_subtype"].values())
        assert d["mean_signature_correlation"] == \
            pytest.approx(sum(per_subtype) / len(per_subtype), abs=1e-12)
        assert d["min_signature_correlation"] == min(per_subtype)


def test_report_contract_completeness():
    """All five contract items must be present and correctly sourced."""
    report = json.loads(VALIDATION_JSON.read_text())
    # 1. Label-matching procedure named.
    assert "planted" in report["label_matching"]
    assert "independent re-clustering" in report["label_matching"]
    # 2. Per-subtype signature correlations, all of them.
    for d in report["held_out_cohorts"].values():
        assert len(d["signature_correlations_per_subtype"]) == \
            report["generator"]["n_subtypes"]
    # 3. Verdict from the decision-rule code, not by hand: replaying the
    #    recorded metrics through replication_verdict must reproduce the
    #    recorded verdict exactly.
    for d in report["held_out_cohorts"].values():
        replayed = reproducibility.replication_verdict(
            d["assignment_ari"], d["signature_correlations_per_subtype"])
        assert replayed.verdict == d["verdict"]
        assert replayed.ari_tier == d["ari_tier"]
        assert replayed.signature_tier == d["signature_tier"]
        assert replayed.pattern == d["pattern"]
    # 4. Soft-assignment confidence, labelled diagnostic-not-a-gate.
    for d in report["held_out_cohorts"].values():
        conf = d["soft_assignment_confidence"]
        assert "diagnostic" in conf["note"]
        assert "not a gate" in conf["note"]
        for key in ("mean", "median", "frac_ge_0_9", "frac_le_0_6"):
            assert 0.0 <= conf[key] <= 1.0
    # 5. Thresholds version statement.
    tv = report["thresholds_version"]
    assert tv["document"] == "docs/REPRODUCIBILITY_THRESHOLDS.md"
    assert "PROPOSAL" in tv["status"]
    assert tv["amendment_history"]


def test_thresholds_match_frozen_code_defaults():
    """The recorded thresholds must be the frozen code defaults.

    A hand-typed copy that drifts from ``PROPOSED_THRESHOLDS`` would
    silently void the pre-registration sync guard; this test pins the
    artifact to the code (which ``test_reproducibility.py`` pins to the
    document).
    """
    report = json.loads(VALIDATION_JSON.read_text())
    assert report["thresholds_version"]["thresholds"] == \
        asdict(reproducibility.PROPOSED_THRESHOLDS)


def test_verdict_inputs_safely_clear_of_boundaries():
    """No verdict input may sit near a decision boundary.

    Mirrors the script's own BOUNDARY_SAFETY_MARGIN guard: with the
    documented last-ULP drift (~1e-16), a metric within 1e-6 of a
    boundary could flip a verdict across environments, and that must be
    impossible for a committed report.
    """
    t = reproducibility.PROPOSED_THRESHOLDS
    report = json.loads(VALIDATION_JSON.read_text())
    for cohort, d in report["held_out_cohorts"].items():
        for value, bounds in (
            (d["assignment_ari"], (t.ari_replicated, t.ari_partial)),
            (d["min_signature_correlation"],
             (t.signature_replicated, t.signature_partial)),
        ):
            margin = min(abs(value - b) for b in bounds)
            assert margin >= run_validation.BOUNDARY_SAFETY_MARGIN, cohort


def test_refusal_on_divergent_summary(tmp_path):
    """A divergent committed summary must stop the write, loudly.

    Args:
        tmp_path: Pytest temporary directory.
    """
    summary = json.loads(SUMMARY_JSON.read_text())

    bad_ari = json.loads(SUMMARY_JSON.read_text())
    bad_ari["cross_cohort"]["PDBP"]["assignment_ari"] += 0.01
    path = tmp_path / "bad_ari.json"
    path.write_text(json.dumps(bad_ari))
    with pytest.raises(SystemExit, match="does not match"):
        run_validation.run_validation(prepared_summary=path)

    bad_corr = json.loads(SUMMARY_JSON.read_text())
    bad_corr["cross_cohort"]["PDBP"]["signature_correlation"] += 1e-6
    path = tmp_path / "bad_corr.json"
    path.write_text(json.dumps(bad_corr))
    with pytest.raises(SystemExit, match="diverges from the committed"):
        run_validation.run_validation(prepared_summary=path)

    assert summary["cross_cohort"]["PDBP"]["assignment_ari"] == \
        json.loads(SUMMARY_JSON.read_text())["cross_cohort"]["PDBP"][
            "assignment_ari"]


def test_committed_report_labels_scope():
    """The committed artifacts must carry the not-real-data disclaimers."""
    report = json.loads(VALIDATION_JSON.read_text())
    assert "not real participant data" in report["scope"].lower()
    assert "semi-synthetic" in report["scope"].lower()
    assert "ceiling check" in report["stand_in_caveat"]
    md = VALIDATION_MD.read_text()
    assert "not real participant data" in md.lower()
    assert "PROPOSAL" in md
    assert "diagnostic, not a gate" in md


def test_results_doc_table_matches_report():
    """docs/RESULTS.md Table 3c must quote the committed report exactly."""
    report = json.loads(VALIDATION_JSON.read_text())
    text = RESULTS_MD.read_text()
    assert "Table 3c" in text
    for cohort, d in report["held_out_cohorts"].items():
        assert f"{d['assignment_ari']:.3f}" in text, cohort
        assert f"{d['min_signature_correlation']:.4f}" in text, cohort
        for k, v in d["signature_correlations_per_subtype"].items():
            assert f"S{k} {v:.4f}" in text, (cohort, k)
        conf = d["soft_assignment_confidence"]
        assert f"{conf['mean']:.3f}" in text, cohort
        assert f"{conf['median']:.3f}" in text, cohort
    assert "ceiling check" in text
