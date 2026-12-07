"""
system-map.py — the four stages as built, and the public beta's separate path.
Storefronts feed three shared transports and five bespoke paths, which land raw listings in one Postgres database;
normalize, resolve and serve follow. The public beta runs on the search prototype, fed by a merged export rather
than by this pipeline, so it is drawn apart, joined only by the design question it settled.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/components-radar/system-map.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

# Column x=20..340 (centre 180); stage boxes h=44 on a 68px pitch; the Collect zone encloses the scraper paths and
# the raw listings. The beta box carries a dashed border, and its connector has no arrowhead: no data flows along it.
BODY = """  <!-- ── Sources ── -->
  <rect class="n" x="20" y="0" width="320" height="44" rx="4"/>
  <text class="lbl" x="180" y="18" text-anchor="middle">17 retailer storefronts</text>
  <text class="sub" x="180" y="32" text-anchor="middle">many platforms, some of them bot-protected</text>

  <line class="conn" x1="98" y1="44" x2="98" y2="92" marker-end="url(#arr)"/>
  <line class="conn" x1="262" y1="44" x2="262" y2="92" marker-end="url(#arr)"/>

  <!-- ── Stage 1: Collect ── -->
  <rect class="zone" x="8" y="60" width="344" height="164" rx="6"/>
  <text class="lbl" x="180" y="80" text-anchor="middle">1 · Collect</text>

  <rect class="n" x="20" y="92" width="156" height="44" rx="4"/>
  <text class="lbl" x="98" y="110" text-anchor="middle">3 shared transports</text>
  <text class="sub" x="98" y="124" text-anchor="middle">12 stores</text>

  <rect class="n" x="184" y="92" width="156" height="44" rx="4"/>
  <text class="lbl" x="262" y="110" text-anchor="middle">5 bespoke paths</text>
  <text class="sub" x="262" y="124" text-anchor="middle">one store each</text>

  <line class="conn" x1="98" y1="136" x2="98" y2="164" marker-end="url(#arr)"/>
  <line class="conn" x1="262" y1="136" x2="262" y2="164" marker-end="url(#arr)"/>

  <rect class="n" x="20" y="164" width="320" height="44" rx="4"/>
  <text class="lbl" x="180" y="182" text-anchor="middle">Raw listings, in one Postgres database</text>
  <text class="sub" x="180" y="196" text-anchor="middle">184,801 from the first full run, stored as collected</text>

  <line class="conn" x1="180" y1="208" x2="180" y2="248" marker-end="url(#arr)"/>

  <!-- ── Stage 2: Normalize ── -->
  <rect class="n" x="20" y="248" width="320" height="44" rx="4"/>
  <text class="lbl" x="180" y="266" text-anchor="middle">2 · Normalize</text>
  <text class="sub" x="180" y="280" text-anchor="middle">part number · manufacturer · category · per-unit price</text>

  <line class="conn" x1="180" y1="292" x2="180" y2="316" marker-end="url(#arr)"/>

  <!-- ── Stage 3: Resolve [accent — identity is the product] ── -->
  <rect class="na" x="20" y="316" width="320" height="44" rx="4"/>
  <text class="lbl" x="180" y="334" text-anchor="middle">3 · Resolve</text>
  <text class="sub" x="180" y="348" text-anchor="middle">one record per physical part, keyed on its part number</text>

  <line class="conn" x1="180" y1="360" x2="180" y2="384" marker-end="url(#arr)"/>

  <!-- ── Stage 4: Serve ── -->
  <rect class="n" x="20" y="384" width="320" height="44" rx="4"/>
  <text class="lbl" x="180" y="402" text-anchor="middle">4 · Serve</text>
  <text class="sub" x="180" y="416" text-anchor="middle">keyword and meaning, fused into one ranking</text>

  <!-- ── The beta: a separate path ── -->
  <line class="conn" x1="180" y1="428" x2="180" y2="476" stroke-dasharray="4 3"/>
  <text class="sub" x="190" y="456">settled the search design</text>

  <rect class="nt" x="20" y="476" width="320" height="44" rx="4" stroke-dasharray="4 3"/>
  <text class="lbl" x="180" y="494" text-anchor="middle">Public beta, on the search prototype</text>
  <text class="sub" x="180" y="508" text-anchor="middle">132,884 classified products from a merged export</text>"""

_theme.build(
    out_rel="public/projects/components-radar/system-map.svg",
    title="Components Radar, the four stages as built",
    aria_label=(
        "Seventeen retailer storefronts feed three shared scraper transports covering twelve stores and five "
        "bespoke paths, which land 184,801 raw listings in one Postgres database. Normalize, resolve and serve "
        "follow in turn. Apart from that chain, the public beta runs on the search prototype over a merged export "
        "of 132,884 classified products, the prototype that settled the search design."
    ),
    content_bbox=(8, 0, 352, 520),
    body=BODY,
    slot=1,
)
