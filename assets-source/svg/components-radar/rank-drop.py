"""
rank-drop.py — two strong matches before and after an additive category bonus.
Ranks 5 and 14 of 1,500 by fused keyword + vector retrieval fell to 496 and 1,548 of 2,732 once a misclassification's
bonus applied. Each axis ends at its own list's length, so the fall reads against how far down each list goes.
Ranks are on a log scale (rank 1 at the top), so a drop of hundreds and a drop of tens read in proportion.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/components-radar/rank-drop.py
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

TOP, SCALE = 56, 90  # y of rank 1, and px per decade
LEFT_X, RIGHT_X = 100, 300
MATCHES = [(5, 496), (14, 1548)]  # (retrieval rank, rank after the additive bonus) — components-radar-brief.md
TOTALS = (1500, 2732)  # results in the retrieval list and in the composite ranking — components-radar-brief.md


def y(rank):
    return round(TOP + math.log10(rank) * SCALE, 1)


def ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n:,}{suffix}"


parts = [
    f'  <text class="lbl" x="{LEFT_X}" y="14" text-anchor="middle">Retrieval rank</text>',
    f'  <text class="sub" x="{LEFT_X}" y="28" text-anchor="middle">keyword and vector, fused</text>',
    f'  <text class="lbl" x="{RIGHT_X}" y="14" text-anchor="middle">With the category bonus</text>',
    f'  <text class="sub" x="{RIGHT_X}" y="28" text-anchor="middle">additive, before the fix</text>',
]
for tick in (1, 10, 100, 1000):
    parts.append(f'  <line class="n" x1="40" y1="{y(tick)}" x2="360" y2="{y(tick)}"/>')
    parts.append(f'  <text class="sub" x="34" y="{y(tick) + 3}" text-anchor="end">{ordinal(tick)}</text>')
for x, total in zip((LEFT_X, RIGHT_X), TOTALS):
    parts.append(f'  <line class="conn" x1="{x}" y1="{TOP}" x2="{x}" y2="{y(total)}"/>')
    parts.append(f'  <line class="conn" x1="{x - 6}" y1="{y(total)}" x2="{x + 6}" y2="{y(total)}"/>')
    parts.append(f'  <text class="sub" x="{x}" y="{y(total) + 16}" text-anchor="middle">of {total:,}</text>')
bottom = y(max(TOTALS)) + 20
for before, after in MATCHES:
    parts.append(f'  <line class="na" x1="{LEFT_X}" y1="{y(before)}" x2="{RIGHT_X}" y2="{y(after)}"/>')
    for x, rank, anchor, dx in ((LEFT_X, before, "end", -10), (RIGHT_X, after, "start", 10)):
        parts.append(f'  <circle class="na" cx="{x}" cy="{y(rank)}" r="4"/>')
        parts.append(
            f'  <text class="lbl" x="{x + dx}" y="{y(rank) + 4}" text-anchor="{anchor}">{ordinal(rank)}</text>'
        )

_theme.build(
    out_rel="public/projects/components-radar/rank-drop.svg",
    title="Two good matches buried by an additive category bonus",
    aria_label=(
        "Ranks on a log scale, first at the top. Two strong matches retrieved 5th and 14th of 1,500 by fused keyword "
        "and vector search fell to 496th and 1,548th of 2,732 once the additive category bonus was applied."
    ),
    content_bbox=(-12, 0, 380, math.ceil(bottom)),
    body="\n".join(parts),
    slot=1,
)
