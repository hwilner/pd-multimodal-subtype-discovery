"""Integrity guards for the pre-registered real-data scaffolding.

The real-data half of `docs/RESULTS.md` (Tables 4-8 and the planned
Figures 1-2) is pre-registered: structure and metrics are fixed in advance,
each block names the issue that authorizes filling it in, and every one of
those issues is gated upstream on the AMP-PD Tier 2 DUA (issue #5). Until
that chain lands, the placeholders must remain exactly that — unfilled,
marked, and authorized — and the completed demo-track results must keep
their semi-synthetic scope labels. These tests fail closed if a real-data
result row, figure, or claim appears before its authorizing issue chain,
or if the demo scope language is weakened. No benchmark quantity is
measured here; these tests guard documentation integrity only.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_MD = REPO_ROOT / "docs" / "RESULTS.md"
README_MD = REPO_ROOT / "README.md"
PAPER1_DIR = REPO_ROOT / "reports" / "paper1"

PLACEHOLDER_TABLES = (4, 5, 6, 7, 8)
PLANNED_FIGURES = (1, 2)
DEMO_TABLE_HEADINGS = (
    "**Table 1.",
    "**Table 2.",
    "**Table 3.",
    "**Table 3a.",
    "**Table 3b.",
    "**Table 3c.",
)
DEMO_FIGURE_HEADINGS = (
    "**Figure 1 (demo, semi-synthetic stand-in).**",
    "**Figure 2 (demo, semi-synthetic stand-in).**",
)

_SCOPE_RE = re.compile(r"semi[-_]?synthetic|stand-in", re.IGNORECASE)


def _read_results() -> str:
    """Load the committed results document.

    Returns:
        The full text of `docs/RESULTS.md`.
    """
    return RESULTS_MD.read_text(encoding="utf-8")


def _block(text: str, heading: str) -> str:
    """Extract a results block from its heading to the next block.

    Args:
        text: Full text of `docs/RESULTS.md`.
        heading: Exact heading prefix (e.g. ``"**Table 4."``).

    Returns:
        The block text, ending at the next ``**Table``/``**Figure``
        heading, the next section header, or end of file.

    Raises:
        AssertionError: If the heading is absent.
    """
    start = text.find(heading)
    assert start != -1, f"missing results block heading: {heading}"
    tail = text[start:]
    ends = [
        match.start()
        for match in re.finditer(r"\n(\*\*Table |\*\*Figure |## )", tail)
        if match.start() > 0
    ]
    return tail[: min(ends)] if ends else tail


def test_preregistered_section_exists():
    """The real-data pre-registered section must remain present."""
    assert "## Pre-registered results (real-data, issue-gated)" in _read_results()


def test_placeholder_tables_marked_and_authorized():
    """Tables 4-8 must stay marked `_Placeholder._` and issue-authorized.

    Until the authorizing issue chain (#5 DUA and downstream) lands, each
    pre-registered table keeps its placeholder marker and the note naming
    the issue(s) that authorize filling it in.
    """
    text = _read_results()
    for number in PLACEHOLDER_TABLES:
        block = _block(text, f"**Table {number}.")
        assert "_Placeholder._" in block, (
            f"Table {number} lost its placeholder marker before its "
            "authorizing issue chain landed"
        )
        assert "Authorized by issue" in block or re.search(r"#\d+", block), (
            f"Table {number} lost its issue-authorization note"
        )


def test_placeholder_tables_have_no_rendered_rows():
    """Placeholder tables must not contain a rendered markdown table.

    A filled results table requires a `|---|` separator row; any such row
    inside a placeholder block means a real-data result appeared before
    its authorizing issue chain.
    """
    text = _read_results()
    for number in PLACEHOLDER_TABLES:
        block = _block(text, f"**Table {number}.")
        assert "|---" not in block, (
            f"Table {number} contains rendered result rows while still "
            "gated on its authorizing issue chain"
        )


def test_planned_figures_marked_and_authorized():
    """Planned Figures 1-2 must stay marked planned and issue-authorized."""
    text = _read_results()
    for number in PLANNED_FIGURES:
        block = _block(text, f"**Figure {number} (planned).**")
        assert "Authorized by issue" in block, (
            f"planned Figure {number} lost its issue-authorization note"
        )


def test_planned_figures_reference_no_committed_artifact():
    """Planned figure blocks must not link a rendered figure artifact.

    Linking an image file from a planned-figure block would present a
    result figure before its authorizing issue chain landed.
    """
    text = _read_results()
    for number in PLANNED_FIGURES:
        block = _block(text, f"**Figure {number} (planned).**")
        assert ".svg" not in block and ".png" not in block, (
            f"planned Figure {number} references a committed image before "
            "its authorizing issue chain landed"
        )


def test_demo_blocks_keep_scope_language():
    """Every demo-track table/figure block must carry scope language.

    Each completed demo block must say what it is — a semi-synthetic
    stand-in — so the demo results can never be misread as real-data
    findings.
    """
    text = _read_results()
    for heading in DEMO_TABLE_HEADINGS + DEMO_FIGURE_HEADINGS:
        block = _block(text, heading)
        assert _SCOPE_RE.search(block), (
            f"demo block {heading!r} lost its semi-synthetic scope language"
        )


def test_participant_data_mentions_are_negated():
    """`participant data` may only appear in negated form.

    Every mention of participant data in `docs/RESULTS.md` or `README.md`
    must be a disclaimer ("not real participant data" / "not participant
    data"); an un-negated mention is a real-data claim the gated issue
    chain has not authorized.
    """
    for path in (RESULTS_MD, README_MD):
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"participant data", text):
            window = text[max(0, match.start() - 12) : match.start()].lower()
            assert "not " in window, (
                f"{path.name}: un-negated `participant data` mention at "
                f"offset {match.start()} — a real-data claim before the "
                "gating issue chain landed"
            )


def test_demo_figure_files_named_demo():
    """Committed paper1 figures must be named as demo artifacts.

    Enforcing the `demo` infix in every committed `reports/paper1/figure*`
    image filename prevents a real-data figure from being committed
    unlabeled while the real-data chain is gated.
    """
    figures = sorted(
        path.name
        for path in PAPER1_DIR.glob("figure*")
        if path.suffix in {".svg", ".png"}
    )
    assert figures, "no committed paper1 figures found"
    for name in figures:
        assert "demo" in name, (
            f"committed figure {name} lacks the `demo` scope infix"
        )


def test_readme_states_no_real_data_analysis():
    """README must keep the explicit no-real-data-analysis status line.

    The README headline result is a semi-synthetic stand-in; the status
    sentence saying so must remain while issue #5 (AMP-PD Tier 2 DUA)
    gates the real-data chain.
    """
    text = README_MD.read_text(encoding="utf-8")
    assert "No real-data analysis has been run yet" in text
    assert "gated on the AMP-PD Tier 2 DUA" in text
