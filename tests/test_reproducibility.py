"""Tests for the proposed reproducibility decision rule (issue #18).

Covers ``pd_subtypes.reproducibility.replication_verdict``: known-answer
verdicts on hand-computed metric combinations (including both discordant
patterns), exact-boundary behaviour (inclusive upward), input-contract
rejection, and a sync guard pinning the code defaults to the proposed
thresholds published in docs/REPRODUCIBILITY_THRESHOLDS.md. All inputs are
hand-picked fixtures — no measured results are involved (the rule consumes
metrics that only real data, gated on issue #11, will produce).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pd_subtypes.reproducibility import (
    PATTERN_CONCORDANT,
    PATTERN_CONCORDANT_FAILURE,
    PATTERN_LABELS_UNSTABLE,
    PATTERN_SIGNATURES_DIVERGE,
    PROPOSED_THRESHOLDS,
    VERDICT_NOT_REPLICATED,
    VERDICT_PARTIAL,
    VERDICT_REPLICATED,
    ReplicationThresholds,
    replication_verdict,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS_DOC = REPO_ROOT / "docs" / "REPRODUCIBILITY_THRESHOLDS.md"


class TestVerdictRule:
    """Known-answer verdicts for hand-picked metric combinations."""

    def test_replicated_at_exact_boundaries(self):
        """ARI 0.5 with minimum signature 0.8 is replicated (inclusive)."""
        v = replication_verdict(0.5, {"a": 0.8, "b": 0.95})
        assert v.verdict == VERDICT_REPLICATED
        assert v.pattern == PATTERN_CONCORDANT
        assert v.ari_tier == "replicated"
        assert v.signature_tier == "replicated"
        assert v.min_signature_correlation == pytest.approx(0.8)

    def test_strong_metrics_replicate(self):
        """The semi-synthetic-scale regime sits comfortably in replicated."""
        v = replication_verdict(0.95, {"motor-first": 0.997, "cognitive-first": 0.99})
        assert v.verdict == VERDICT_REPLICATED

    def test_not_replicated_below_both_partial_cutoffs(self):
        """ARI < 0.3 with minimum signature < 0.6 is not replicated."""
        v = replication_verdict(0.29, {"a": 0.59, "b": 0.9})
        assert v.verdict == VERDICT_NOT_REPLICATED
        assert v.pattern == PATTERN_CONCORDANT_FAILURE
        assert v.ari_tier == "unstable"
        assert v.signature_tier == "not_preserved"

    def test_exact_partial_boundaries_are_not_failure(self):
        """ARI 0.3 and signature 0.6 sit in the partial band, not failure."""
        v = replication_verdict(0.3, {"a": 0.6})
        assert v.verdict == VERDICT_PARTIAL
        assert v.ari_tier == "partial"
        assert v.signature_tier == "partial"

    def test_discordance_labels_unstable_biology_preserved(self):
        """Unstable labels with preserved signatures name their pattern."""
        v = replication_verdict(0.2, {"a": 0.85, "b": 0.9})
        assert v.verdict == VERDICT_PARTIAL
        assert v.pattern == PATTERN_LABELS_UNSTABLE

    def test_discordance_assignments_stable_signatures_diverge(self):
        """Stable labels with vanished signatures name their pattern."""
        v = replication_verdict(0.6, {"a": 0.5, "b": 0.95})
        assert v.verdict == VERDICT_PARTIAL
        assert v.pattern == PATTERN_SIGNATURES_DIVERGE

    def test_partial_concordant_middle_band(self):
        """Both metrics in their partial bands give a concordant partial."""
        v = replication_verdict(0.4, {"a": 0.7})
        assert v.verdict == VERDICT_PARTIAL
        assert v.pattern == PATTERN_CONCORDANT

    def test_weakest_subtype_decides_the_signature_tier(self):
        """One vanished subtype blocks replication despite a strong twin."""
        v = replication_verdict(0.9, {"strong": 0.99, "vanished": 0.4})
        assert v.verdict == VERDICT_PARTIAL
        assert v.signature_tier == "not_preserved"
        assert v.min_signature_correlation == pytest.approx(0.4)

    def test_custom_thresholds_are_respected(self):
        """A stricter adopted rule can be supplied without code changes."""
        strict = ReplicationThresholds(
            ari_replicated=0.7,
            ari_partial=0.5,
            signature_replicated=0.9,
            signature_partial=0.7,
        )
        v = replication_verdict(0.6, {"a": 0.85}, thresholds=strict)
        assert v.verdict == VERDICT_PARTIAL
        assert v.ari_tier == "partial"
        assert v.signature_tier == "partial"


class TestInputContract:
    """Malformed metric inputs are rejected, never silently absorbed."""

    def test_empty_signature_mapping_raises(self):
        """A verdict needs at least one subtype signature."""
        with pytest.raises(ValueError, match="at least one subtype"):
            replication_verdict(0.9, {})

    @pytest.mark.parametrize("bad", [np.nan, np.inf, 1.5, -1.5])
    def test_invalid_ari_raises(self, bad):
        """Non-finite or out-of-range ARI is rejected with the value named."""
        with pytest.raises(ValueError, match="assignment_ari"):
            replication_verdict(bad, {"a": 0.9})

    @pytest.mark.parametrize("bad", [np.nan, -np.inf, 2.0])
    def test_invalid_signature_raises(self, bad):
        """Non-finite or out-of-range signature correlation is rejected."""
        with pytest.raises(ValueError, match="signature_correlations"):
            replication_verdict(0.9, {"a": bad})


class TestDocSync:
    """The published proposal must not drift from the code defaults."""

    def test_thresholds_doc_exists_and_is_labelled_proposal(self):
        """The doc exists, names its status, and points at issue #18."""
        text = THRESHOLDS_DOC.read_text(encoding="utf-8")
        assert "PROPOSAL — pending owner adoption" in text
        assert "#18" in text

    def test_doc_contains_the_code_default_thresholds(self):
        """Every default cutoff appears in the doc as published."""
        text = THRESHOLDS_DOC.read_text(encoding="utf-8")
        t = PROPOSED_THRESHOLDS
        for value in (
            t.ari_replicated,
            t.ari_partial,
            t.signature_replicated,
            t.signature_partial,
        ):
            assert f"{value:.1f}" in text

    def test_doc_contains_all_verdict_and_pattern_labels(self):
        """The verdict vocabulary the report must quote is in the doc."""
        text = THRESHOLDS_DOC.read_text(encoding="utf-8")
        for phrase in (
            "Replicated",
            "Partially replicated",
            "Not replicated",
            "labels unstable, biology preserved",
            "assignments stable, signatures diverge",
        ):
            assert phrase in text

    def test_doc_forbids_post_hoc_tuning(self):
        """The freeze rule (no tuning after real data) is stated."""
        text = THRESHOLDS_DOC.read_text(encoding="utf-8")
        assert "frozen" in text
        assert "issue #11" in text.lower() or "#11" in text
