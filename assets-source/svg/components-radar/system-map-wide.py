"""
system-map-wide.py — the landscape drawing of system-map.py, shown from `md` (DESIGN.md → Diagram → wideSrc).
Same boxes and words: the Collect block keeps its portrait shape on the left, the chain runs right from the raw
listings through normalize, resolve and serve, and the public beta sits apart above serve, joined only by the design
question it settled. Keep its words in step with system-map.py.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/components-radar/system-map-wide.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

CHAIN_W, CHAIN_GAP, CHAIN_H = 150, 28, 58
CHAIN_X = [356 + i * (CHAIN_W + CHAIN_GAP) for i in range(3)]
CHAIN_Y = 186 - CHAIN_H // 2  # centred on the raw listings row
BETA_X, BETA_W, BETA_Y = 600, 262, 40


def lines(x, y, cls, texts, pitch):
    return "\n".join(
        f'  <text class="{cls}" x="{x}" y="{y + i * pitch}" text-anchor="middle">{t}</text>' for i, t in enumerate(texts)
    )


def stage(x, label, subs, accent=False):
    cx = x + CHAIN_W // 2
    return (
        f'  <rect class="{"na" if accent else "n"}" x="{x}" y="{CHAIN_Y}" width="{CHAIN_W}" height="{CHAIN_H}" rx="4"/>\n'
        + lines(cx, CHAIN_Y + 19, "lbl", [label], 0) + "\n"
        + lines(cx, CHAIN_Y + 34, "sub", subs, 12)
    )


BODY = "\n".join([
    # Sources and Collect: the portrait drawing's own block, unchanged
    '  <rect class="n" x="12" y="0" width="308" height="44" rx="4"/>',
    '  <text class="lbl" x="166" y="18" text-anchor="middle">17 retailer storefronts</text>',
    '  <text class="sub" x="166" y="32" text-anchor="middle">many platforms, some of them bot-protected</text>',
    '  <line class="conn" x1="88" y1="44" x2="88" y2="92" marker-end="url(#arr)"/>',
    '  <line class="conn" x1="244" y1="44" x2="244" y2="92" marker-end="url(#arr)"/>',
    '  <rect class="zone" x="0" y="60" width="332" height="164" rx="6"/>',
    '  <text class="lbl" x="166" y="80" text-anchor="middle">1 · Collect</text>',
    '  <rect class="n" x="12" y="92" width="150" height="44" rx="4"/>',
    '  <text class="lbl" x="87" y="110" text-anchor="middle">3 shared transports</text>',
    '  <text class="sub" x="87" y="124" text-anchor="middle">12 stores</text>',
    '  <rect class="n" x="170" y="92" width="150" height="44" rx="4"/>',
    '  <text class="lbl" x="245" y="110" text-anchor="middle">5 bespoke paths</text>',
    '  <text class="sub" x="245" y="124" text-anchor="middle">one store each</text>',
    '  <line class="conn" x1="88" y1="136" x2="88" y2="164" marker-end="url(#arr)"/>',
    '  <line class="conn" x1="244" y1="136" x2="244" y2="164" marker-end="url(#arr)"/>',
    '  <rect class="n" x="12" y="164" width="308" height="44" rx="4"/>',
    '  <text class="lbl" x="166" y="182" text-anchor="middle">Raw listings, in one Postgres database</text>',
    '  <text class="sub" x="166" y="196" text-anchor="middle">184,801 from the first full run, stored as collected</text>',
    # The chain, left to right
    f'  <line class="conn" x1="332" y1="186" x2="{CHAIN_X[0]}" y2="186" marker-end="url(#arr)"/>',
    stage(CHAIN_X[0], "2 · Normalize", ["part number · manufacturer ·", "category · per-unit price"]),
    f'  <line class="conn" x1="{CHAIN_X[0] + CHAIN_W}" y1="186" x2="{CHAIN_X[1]}" y2="186" marker-end="url(#arr)"/>',
    # Resolve carries the accent: identity is the product
    stage(CHAIN_X[1], "3 · Resolve", ["one record per physical part,", "keyed on its part number"], accent=True),
    f'  <line class="conn" x1="{CHAIN_X[1] + CHAIN_W}" y1="186" x2="{CHAIN_X[2]}" y2="186" marker-end="url(#arr)"/>',
    stage(CHAIN_X[2], "4 · Serve", ["keyword and meaning,", "fused into one ranking"]),
    # The beta: a separate path, dashed and without an arrowhead — no data flows along it
    f'  <line class="conn" x1="{CHAIN_X[2] + CHAIN_W // 2}" y1="{CHAIN_Y}" x2="{CHAIN_X[2] + CHAIN_W // 2}" '
    f'y2="{BETA_Y + 44}" stroke-dasharray="4 3"/>',
    f'  <text class="sub" x="{CHAIN_X[2] + CHAIN_W // 2 - 10}" y="{(CHAIN_Y + BETA_Y + 44) // 2 + 4}" '
    'text-anchor="end">settled the search design</text>',
    f'  <rect class="nt" x="{BETA_X}" y="{BETA_Y}" width="{BETA_W}" height="44" rx="4" stroke-dasharray="4 3"/>',
    f'  <text class="lbl" x="{BETA_X + BETA_W // 2}" y="{BETA_Y + 18}" text-anchor="middle">'
    "Public beta, on the search prototype</text>",
    f'  <text class="sub" x="{BETA_X + BETA_W // 2}" y="{BETA_Y + 32}" text-anchor="middle">'
    "132,884 classified products from a merged export</text>",
])

_theme.build(
    out_rel="public/projects/components-radar/system-map-wide.svg",
    title="Components Radar, the four stages as built",
    aria_label=(
        "Seventeen retailer storefronts feed three shared scraper transports covering twelve stores and five "
        "bespoke paths, which land 184,801 raw listings in one Postgres database. Normalize, resolve and serve "
        "follow in turn. Apart from that chain, the public beta runs on the search prototype over a merged export "
        "of 132,884 classified products, the prototype that settled the search design."
    ),
    content_bbox=(0, 0, CHAIN_X[2] + CHAIN_W, 224),
    body=BODY,
    slot=1,
)
