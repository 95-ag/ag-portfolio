"""
matching-ladder.py — how the matching engine decides whether two listings are the same part.
Four rungs, strictest first: the exact manufacturer part number, similarity on meaning within one category and
manufacturer, an AI judgment call on the pairs similarity leaves uncertain, then a human review queue for what the AI
cannot settle. Each rung either decides a pair or passes it down; nothing is scored and summed.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/components-radar/matching-ladder.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

RUNGS = [
    ("1 · Exact part number", "the manufacturer's own, matched exactly"),
    ("2 · Similarity on meaning", "same category and manufacturer only"),
    ("3 · AI judgment call", "pairs similarity leaves uncertain"),
    ("4 · Human review queue", "what the AI cannot settle"),
]
RUNG_X, RUNG_W, RUNG_H, PITCH = 0, 240, 44, 80
DECIDED_X, DECIDED_W = 300, 104
height = PITCH * (len(RUNGS) - 1) + RUNG_H
centre_x = RUNG_X + RUNG_W / 2

parts = []
for i, (label, sub) in enumerate(RUNGS):
    top = i * PITCH
    mid = top + RUNG_H / 2
    parts += [
        f'  <rect class="n" x="{RUNG_X}" y="{top}" width="{RUNG_W}" height="{RUNG_H}" rx="4"/>',
        f'  <text class="lbl" x="{centre_x}" y="{top + 18}" text-anchor="middle">{label}</text>',
        f'  <text class="sub" x="{centre_x}" y="{top + 32}" text-anchor="middle">{sub}</text>',
        f'  <line class="conn" x1="{RUNG_X + RUNG_W}" y1="{mid}" x2="{DECIDED_X}" y2="{mid}" marker-end="url(#arr)"/>',
        f'  <text class="sub" x="{(RUNG_X + RUNG_W + DECIDED_X) / 2}" y="{mid - 6}" text-anchor="middle">settled</text>',
    ]
    if i < len(RUNGS) - 1:
        bottom = top + RUNG_H
        parts += [
            f'  <line class="conn" x1="{centre_x}" y1="{bottom}" x2="{centre_x}" y2="{top + PITCH}" marker-end="url(#arr)"/>',
            f'  <text class="sub" x="{centre_x + 8}" y="{bottom + (PITCH - RUNG_H) / 2 + 3}">uncertain</text>',
        ]

decided_mid = height / 2
parts += [
    f'  <rect class="na" x="{DECIDED_X}" y="0" width="{DECIDED_W}" height="{height}" rx="4"/>',
    f'  <text class="lbl" x="{DECIDED_X + DECIDED_W / 2}" y="{decided_mid - 6}" text-anchor="middle">Decided</text>',
    f'  <text class="sub" x="{DECIDED_X + DECIDED_W / 2}" y="{decided_mid + 10}" text-anchor="middle">one record,</text>',
    f'  <text class="sub" x="{DECIDED_X + DECIDED_W / 2}" y="{decided_mid + 23}" text-anchor="middle">or kept apart</text>',
]

_theme.build(
    out_rel="public/projects/components-radar/matching-ladder.svg",
    title="The matching ladder, strictest test first",
    aria_label=(
        "A ladder of four rungs, strictest first: the exact manufacturer part number; similarity on meaning, "
        "compared only within the same category and manufacturer; an AI judgment call on the pairs similarity "
        "leaves uncertain; and a human review queue for what the AI cannot settle. Each rung either decides a "
        "pair, as one record or kept apart, or passes it down to the next."
    ),
    content_bbox=(RUNG_X, 0, DECIDED_X + DECIDED_W, height),
    body="\n".join(parts),
    slot=1,
)
