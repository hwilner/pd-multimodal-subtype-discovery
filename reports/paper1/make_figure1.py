#!/usr/bin/env python
"""Render the Paper 1 demo progression figure (SVG) from a committed artifact.

Reads ``reports/progression/progression_semisynthetic.json`` (measured by
``scripts/run_progression_summary.py`` on the semi-synthetic stand-in -- a
documented stand-in built from published summary statistics, NOT real
participant data; see ``docs/DATA_ACCESS.md``) and writes
``reports/paper1/figure1_progression_demo.svg``: the per-subtype SuStaIn
event orderings (ladders, coloured by view) and stage distributions
(histograms).

This is the demo-track companion of the planned real-data Figure 1 in
``docs/RESULTS.md`` (authorized by issues #12 -> #15 once the AMP-PD Tier 2
DUA, issue #5, lands). Rendering is deterministic: same artifact ->
byte-identical SVG. The simplified committed SuStaIn model estimates no
sequence (positional) uncertainty, so no positional-variance panels are
drawn -- inventing them here would be fabrication; they are an issue #12
item for the real-data model.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parents[2]

# Fixed geometry / palette (no randomness anywhere in this file).
WIDTH, HEIGHT = 760, 510
PANEL_W = 340
PANEL_X = (30, 390)
LADDER_Y = 100
ROW_H = 17
HIST_TITLE_Y = 322
HIST_BASE_Y = 430
HIST_MAX_H = 76
BAR_W = 22
BAR_GAP = 2
VIEW_COLORS = {
    "clinical": "#2166ac",
    "imaging": "#1b9e77",
    "datscan": "#b2182b",
    "csf": "#e08214",
}
DISCLAIMER = "Semi-synthetic stand-in - not real participant data"


def load_progression(reports: Path) -> dict:
    """Load the committed progression summary artifact.

    Args:
        reports: Path to the ``reports/`` directory.

    Returns:
        Parsed ``progression/progression_semisynthetic.json`` dict.

    Raises:
        SystemExit: If the artifact is missing.
    """
    path = reports / "progression" / "progression_semisynthetic.json"
    if not path.exists():
        raise SystemExit(f"Missing committed artifact: {path}")
    with open(path) as fh:
        return json.load(fh)


def _ladder(x0: int, subtype: dict, feature_views: dict) -> list[str]:
    """Render one subtype's event-ordering ladder as SVG elements.

    Args:
        x0: Left edge of the panel in pixels.
        subtype: One entry of the artifact's ``subtypes`` list.
        feature_views: Mapping of feature name to view name.

    Returns:
        List of SVG element strings.
    """
    order = subtype["event_order"]
    elems = [
        f'<text x="{x0 + PANEL_W / 2:.0f}" y="76" font-size="13" '
        f'font-weight="bold" text-anchor="middle">'
        f"Subtype {subtype['subtype']} (n = {subtype['n_subjects']})</text>",
    ]
    cy0 = LADDER_Y - 4
    cy1 = LADDER_Y + (len(order) - 1) * ROW_H - 4
    elems.append(
        f'<line x1="{x0 + 10}" y1="{cy0}" x2="{x0 + 10}" y2="{cy1}" '
        f'stroke="#cccccc" stroke-width="1"/>'
    )
    for i, feature in enumerate(order):
        y = LADDER_Y + i * ROW_H
        color = VIEW_COLORS[feature_views[feature]]
        elems.append(
            f'<circle cx="{x0 + 10}" cy="{y - 4}" r="5" fill="{color}"/>'
        )
        elems.append(
            f'<text x="{x0 + 24}" y="{y}" font-size="11">'
            f"{i + 1}. {escape(feature)}</text>"
        )
    return elems


def _histogram(x0: int, subtype: dict, max_count: int) -> list[str]:
    """Render one subtype's stage-distribution histogram as SVG elements.

    Args:
        x0: Left edge of the panel in pixels.
        subtype: One entry of the artifact's ``subtypes`` list.
        max_count: Largest bin count across panels (shared y scale).

    Returns:
        List of SVG element strings.
    """
    hist = subtype["stage_histogram"]
    elems = [
        f'<text x="{x0}" y="{HIST_TITLE_Y}" font-size="11" '
        f'font-weight="bold">Stage distribution</text>',
        f'<line x1="{x0}" y1="{HIST_BASE_Y}" x2="{x0 + PANEL_W}" '
        f'y2="{HIST_BASE_Y}" stroke="#000000" stroke-width="1"/>',
    ]
    for stage, count in enumerate(hist):
        x = x0 + 14 + stage * (BAR_W + BAR_GAP)
        height = count / max_count * HIST_MAX_H if max_count else 0.0
        y = HIST_BASE_Y - height
        elems.append(
            f'<rect x="{x}" y="{y:.2f}" width="{BAR_W}" '
            f'height="{height:.2f}" fill="#756bb1"/>'
        )
        elems.append(
            f'<text x="{x + BAR_W / 2:.0f}" y="{y - 3:.2f}" font-size="8" '
            f'text-anchor="middle">{count}</text>'
        )
        elems.append(
            f'<text x="{x + BAR_W / 2:.0f}" y="{HIST_BASE_Y + 11}" '
            f'font-size="8" text-anchor="middle">{stage}</text>'
        )
    return elems


def render_figure(progression: dict) -> str:
    """Render the full SVG figure.

    Args:
        progression: Parsed ``progression_semisynthetic.json`` dict.

    Returns:
        SVG text.
    """
    feature_views = progression["feature_views"]
    subtypes = progression["subtypes"]
    max_count = max(
        (count for sub in subtypes for count in sub["stage_histogram"]),
        default=0,
    )

    elems = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'font-family="Helvetica, Arial, sans-serif">',
        f'<rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
        f'<text x="{WIDTH / 2:.0f}" y="24" font-size="14" font-weight="bold" '
        f'text-anchor="middle">Subtype progression patterns '
        f"(SuStaIn event orderings)</text>",
        f'<text x="{WIDTH / 2:.0f}" y="42" font-size="11" font-style="italic" '
        f'text-anchor="middle">{DISCLAIMER}</text>',
    ]
    legend_x = WIDTH / 2 - 150
    for view, color in VIEW_COLORS.items():
        elems.append(
            f'<circle cx="{legend_x:.0f}" cy="54" r="5" fill="{color}"/>'
        )
        elems.append(
            f'<text x="{legend_x + 10:.0f}" y="58" font-size="10">'
            f"{view}</text>"
        )
        legend_x += 80
    for x0, subtype in zip(PANEL_X, subtypes):
        elems += _ladder(x0, subtype, feature_views)
        elems += _histogram(x0, subtype, max_count)
    elems.append(
        f'<text x="{WIDTH / 2:.0f}" y="470" font-size="10" '
        f'text-anchor="middle" fill="#555555">Event position 1 = earliest '
        f"abnormality; stages 0-{progression['n_stages']} along each "
        f"sequence. Source: reports/progression/"
        f"progression_semisynthetic.json.</text>"
    )
    elems.append(
        f'<text x="{WIDTH / 2:.0f}" y="484" font-size="10" '
        f'text-anchor="middle" fill="#555555">The simplified committed '
        f"SuStaIn model estimates no positional variance; none is drawn "
        f"(issue #12 item for the real-data model).</text>"
    )
    elems.append("</svg>")
    return "\n".join(elems) + "\n"


def main() -> None:
    """Entry point: load the artifact and write the SVG."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reports", type=Path, default=REPO_ROOT / "reports",
                        help="Directory holding the committed artifacts.")
    parser.add_argument("--out", type=Path,
                        default=REPO_ROOT / "reports" / "paper1"
                        / "figure1_progression_demo.svg",
                        help="Output SVG path.")
    args = parser.parse_args()

    svg = render_figure(load_progression(args.reports))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(svg)
    print(f"Wrote {args.out} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
