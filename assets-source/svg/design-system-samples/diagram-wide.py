"""
diagram-wide.py — neutral sample for the dev design-system gallery: input → model → output drawn twice, stacked for
narrow screens and in a row for wide ones. Shows Diagram's wideSrc (DESIGN.md → Diagram) without any project's content.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/design-system-samples/diagram-wide.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

LABELS = [("input", "n"), ("model", "na"), ("output", "n")]
W, H, GAP = 120, 44, 44


def drawing(horizontal):
    parts = []
    for i, (label, cls) in enumerate(LABELS):
        x, y = (i * (W + GAP), 0) if horizontal else (0, i * (H + GAP))
        parts.append(f'  <rect class="{cls}" x="{x}" y="{y}" width="{W}" height="{H}" rx="4"/>')
        parts.append(f'  <text class="lbl" x="{x + W // 2}" y="{y + 27}" text-anchor="middle">{label}</text>')
        if i < len(LABELS) - 1:
            if horizontal:
                parts.append(f'  <line class="conn" x1="{x + W}" y1="22" x2="{x + W + GAP}" y2="22" marker-end="url(#arr)"/>')
            else:
                parts.append(f'  <line class="conn" x1="60" y1="{y + H}" x2="60" y2="{y + H + GAP}" marker-end="url(#arr)"/>')
    return "\n".join(parts)


for name, horizontal, bbox in [
    ("diagram-wide-narrow", False, (0, 0, W, 3 * H + 2 * GAP)),
    ("diagram-wide", True, (0, 0, 3 * W + 2 * GAP, H)),
]:
    _theme.build(
        out_rel=f"public/design-system/samples/{name}.svg",
        title="Neutral sample: input, model, output",
        aria_label="Neutral sample diagram: input flows to a model, which produces an output",
        content_bbox=bbox,
        body=drawing(horizontal),
        slot=1,
    )
