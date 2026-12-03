"""
diagram-motion.py — neutral animated sample for the dev design-system gallery: a message passes input → model →
output, then rests. Shows Diagram's motionSrc (DESIGN.md → Diagram) without any project's content.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/design-system-samples/diagram-motion.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

PLAY, REST = 2.5, 5.0
CYCLE = PLAY + REST


def pct(second):
    return f"{100 * second / CYCLE:.2f}%"


# The message sits at opacity 0 in the shared body, so the static file draws nothing extra.
BODY = """  <rect class="n" x="20" y="20" width="120" height="44" rx="4"/>
  <text class="lbl" x="80" y="47" text-anchor="middle">input</text>

  <line class="conn" x1="140" y1="42" x2="184" y2="42" marker-end="url(#arr)"/>

  <rect class="na" x="184" y="20" width="120" height="44" rx="4"/>
  <text class="lbl" x="244" y="47" text-anchor="middle">model</text>

  <line class="conn" x1="304" y1="42" x2="348" y2="42" marker-end="url(#arr)"/>

  <rect class="n" x="348" y="20" width="120" height="44" rx="4"/>
  <text class="lbl" x="408" y="47" text-anchor="middle">output</text>

  <circle class="na message" cx="0" cy="0" r="2.5" style="stroke-width: 5" opacity="0"/>"""

MOTION_CSS = f"""@keyframes message {{
  0% {{ transform: translate(140px, 42px); opacity: 0; }}
  {pct(0.1)} {{ transform: translate(140px, 42px); opacity: 1; }}
  {pct(0.8)} {{ transform: translate(184px, 42px); opacity: 1; }}
  {pct(1.2)} {{ transform: translate(184px, 42px); opacity: 0; }}
  {pct(1.4)} {{ transform: translate(304px, 42px); opacity: 0; }}
  {pct(1.5)} {{ transform: translate(304px, 42px); opacity: 1; }}
  {pct(2.2)} {{ transform: translate(348px, 42px); opacity: 1; }}
  {pct(PLAY)} {{ transform: translate(348px, 42px); opacity: 0; }}
  100% {{ transform: translate(348px, 42px); opacity: 0; }}
}}
.message {{ animation: message {CYCLE}s linear infinite; }}"""

_theme.build(
    out_rel="public/design-system/samples/diagram-motion.svg",
    title="Sample animated diagram",
    aria_label="Neutral sample diagram: input flows to a model, which produces an output.",
    content_bbox=(20, 20, 468, 64),
    body=BODY,
    slot=1,
    motion_css=MOTION_CSS,
)
