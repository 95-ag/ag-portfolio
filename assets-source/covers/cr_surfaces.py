# Writes the components-radar cover's stylesheet, on two timelines: the hero's 15s, and a 7s cut for every other
# surface (Home spotlight, Work card, post rail). Beats, one at a time: "BC547" types into the empty bar in the middle
# of the page (the cut starts typed) → the bar lifts → the beta's search-progress panel works through its stages (the
# cut skips the first) → seven real listings arrive in the beta's order → "each shop names it / its own way" → the page
# scrolls → the rows sort under BC547 and BC547B, the B rows dimming as two BC547 rows pass → the headings land →
# "sorted by / part number" → "the B makes it / another part" → hold → one clear of everything → the empty bar fades
# back in at the middle, which is frame 0.
# Every timed element has its own keyframes per surface (crc-* hero, crcc-* cut), so the component carries no timing.
# The beats are the approved scratch prototype's (2026-12-05, owner: "finalize cover"); each note line's window splits
# by its width, measured in cr_notes.json.
#   python3 assets-source/covers/cr_surfaces.py [--dry-run] [--plant clear|order|seam]
#   → src/components/project/covers/artefacts/components-radar.css
import json, subprocess, sys

DRY = "--dry-run" in sys.argv
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else None
CSS_PATH = "src/components/project/covers/artefacts/components-radar.css"
NOTES = json.load(open("assets-source/covers/cr_notes.json"))["notes"]
# Glides, pops and the clear: sine in-out. A leader draws on the shipped covers' curve. Typing steps one per character.
GLIDE = "cubic-bezier(0.37, 0, 0.63, 1)"
LEAD_EASE = "cubic-bezier(0.45, 0.05, 0.25, 1)"
TYPE_STEPS = "steps(5, end)"

HERO = dict(C=15.0, typed=False, type=(0.3, 0.75), lift=(0.85, 1.35), first_stage=True, panel=1.4, stage2=1.95,
            stage3=2.5, icons_every=0.07, done=3.05, arrive=3.2, stagger=0.06, lead=0.25, write=1.0, note1=4.05,
            listed_out=5.85, scroll=(6.25, 6.8), sort=(7.0, 8.1), headings=8.1, grouped=8.65, note2=9.1, note3=10.85,
            clear=14.1, seam=(14.42, 14.8))
CUT = dict(C=7.0, typed=True, type=(0, 0), lift=(0.25, 0.5), first_stage=False, panel=0.55, stage2=0.55, stage3=0.95,
           icons_every=0.05, done=1.35, arrive=1.5, stagger=0.03, lead=0.15, write=0.4, note1=2.1, listed_out=2.8,
           scroll=(3.0, 3.3), sort=(3.4, 3.9), headings=3.9, grouped=4.25, note2=4.5, note3=5.15, clear=6.6,
           seam=(6.92, 6.99))
if PLANT == "clear":
    HERO["clear"] = 14.9
if PLANT == "order":
    HERO["listed_out"] = 3.0

ROWS = [1, 2, 3, 4, 5, 6, 7]
GROUP_B = [3, 4, 5]
TERMS, ICONS = 5, 6
HIDDEN_CLIP, WHOLE_CLIP = "inset(0 100% 0 0)", "inset(0 0% 0 0)"


def timeline(b):
    """Every animated class → its keyframes as [(seconds, {property: value}, easing or None)]."""
    C = b["C"]
    at = lambda s: min(max(s, 0.0), C)
    gone, back = b["clear"] + 0.3, b["clear"] + 0.32
    sets = {}

    def show(on, off, rise=0.3, fall=0.3, low=0):
        o = lambda v: {"opacity": v}
        return [(0, o(low), None), (at(on), o(low), GLIDE), (at(on + rise), o(1), None), (at(off), o(1), GLIDE),
                (at(off + fall), o(low), None), (C, o(low), None)]

    drop = lambda d: f"translate(0px, {'var(--drop)' if d else '0px'})"
    sets["search"] = [(0, {"transform": drop(1), "opacity": 1}, None),
                      (at(b["lift"][0]), {"transform": drop(1), "opacity": 1}, GLIDE),
                      (at(b["lift"][1]), {"transform": drop(0), "opacity": 1}, None),
                      (at(b["clear"]), {"transform": drop(0), "opacity": 1}, GLIDE),
                      (at(gone), {"transform": drop(0), "opacity": 0}, None),
                      (at(back), {"transform": drop(1), "opacity": 0}, None),
                      (at(b["seam"][0]), {"transform": drop(1), "opacity": 0}, GLIDE),
                      (at(b["seam"][1]), {"transform": drop(1), "opacity": 1}, None),
                      (C, {"transform": drop(1), "opacity": 1}, None)]
    view = lambda rest: f"translate(0px, {'var(--rest)' if rest else '0px'})"
    sets["cam"] = [(0, {"transform": view(0)}, None), (at(b["scroll"][0]), {"transform": view(0)}, GLIDE),
                   (at(b["scroll"][1]), {"transform": view(1)}, None), (at(gone), {"transform": view(1)}, None),
                   (at(back), {"transform": view(0)}, None), (C, {"transform": view(0)}, None)]
    shut, open_ = "translateX(0px)", "translateX(56px)"
    if not b["typed"]:
        sets["typing"] = [(0, {"transform": shut}, None), (at(b["type"][0]), {"transform": shut}, TYPE_STEPS),
                          (at(b["type"][1]), {"transform": open_}, None), (at(gone), {"transform": open_}, None),
                          (at(back), {"transform": shut}, None), (C, {"transform": shut}, None)]

    first = b["first_stage"]
    sets["panel"] = show(b["panel"], b["done"], 0.2, 0.25)
    off = [(0, {"opacity": 0}, None), (C, {"opacity": 0}, None)]
    sets["s0"] = show(b["panel"], b["stage2"] - 0.15, 0.01, 0.15) if first else off
    sets["skel"] = show(b["panel"], b["stage2"] - 0.1, 0.01, 0.15) if first else off
    sets["s1"] = show(b["stage2"], b["stage3"] - 0.1, 0.1 if first else 0.01, 0.1)
    sets["s2"] = show(b["stage3"], b["done"], 0.15, 0.25)
    sets["found"] = show(b["stage2"], b["done"], 0.25 if first else 0.01, 0.25)
    for i in range(TERMS):
        sets[f"term-{i}"] = show(b["stage2"] + 0.1 + i * b["icons_every"] * 0.8, b["done"], 0.15, 0.25)
    for i in range(ICONS):
        sets[f"icon-{i}"] = show(b["stage3"] + i * b["icons_every"], b["done"], 0.12, 0.25, 0.35)
    sc = lambda x: {"transform": f"scaleX({x})"}
    sets["progress"] = [(0, sc(0.09), None), (at(b["panel"]), sc(0.09), GLIDE),
                        (at(b["stage2"]), sc(0.26 if first else 0.09), GLIDE), (at(b["stage3"]), sc(0.55), GLIDE),
                        (at(b["done"] - 0.05), sc(1), None), (at(b["done"] + 0.3), sc(1), None),
                        (at(b["done"] + 0.31), sc(0.09), None), (C, sc(0.09), None)]

    place = lambda w, dy=0: f"translate(var(--{w}x), calc(var(--{w}y) + {dy}px))"
    for n in ROWS:
        a = b["arrive"] + (n - 1) * b["stagger"]
        sets[f"row-{n}"] = [(0, {"transform": place("f", 12), "opacity": 0}, None),
                            (at(a), {"transform": place("f", 12), "opacity": 0}, GLIDE),
                            (at(a + 0.35), {"transform": place("f"), "opacity": 1}, None),
                            (at(b["sort"][0]), {"transform": place("f"), "opacity": 1}, GLIDE),
                            (at(b["sort"][1]), {"transform": place("t"), "opacity": 1}, None),
                            (at(b["clear"]), {"transform": place("t"), "opacity": 1}, GLIDE),
                            (at(gone), {"transform": place("t"), "opacity": 0}, None),
                            (at(back), {"transform": place("f", 12), "opacity": 0}, None),
                            (C, {"transform": place("f", 12), "opacity": 0 if PLANT != "seam" else 1}, None)]
    # BC547 rows 6 and 7 pass over the BC547B rows as they sort; the B rows dim while they are passed.
    s0, s1 = b["sort"]
    sets["dim"] = [(0, {"opacity": 1}, None), (at(s0), {"opacity": 1}, GLIDE), (at(s0 + 0.15), {"opacity": 0.4}, None),
                   (at(s1 - 0.25), {"opacity": 0.4}, GLIDE), (at(s1), {"opacity": 1}, None), (C, {"opacity": 1}, None)]
    sets["head"] = show(b["headings"], b["clear"], 0.5)

    def leads(tag, on, off):
        d = lambda o, v: {"stroke-dashoffset": o, "opacity": v}
        sets[f"lead-{tag}"] = [(0, d(1, 1), None), (at(on), d(1, 1), LEAD_EASE), (at(on + b["lead"]), d(0, 1), None),
                               (at(off), d(0, 1), GLIDE), (at(off + 0.3), d(0, 0), None), (C, d(1, 0), None)]
        sets[f"barb-{tag}"] = show(on + b["lead"] - 0.02, off, 0.06)

    def write(note, on):
        lines = NOTES[f"note{note}"]
        total = sum(l["width"] for l in lines)
        start = on + b["lead"]
        for i, l in enumerate(lines):
            end = start + b["write"] * l["width"] / total
            c = lambda clip, v: {"clip-path": clip, "opacity": v}
            sets[f"n{note}-l{i + 1}"] = [(0, c(HIDDEN_CLIP, 1), None), (at(start), c(HIDDEN_CLIP, 1), None),
                                         (at(end), c(WHOLE_CLIP, 1), None), (at(b["clear"]), c(WHOLE_CLIP, 1), GLIDE),
                                         (at(b["clear"] + 0.3), c(WHOLE_CLIP, 0), None), (C, c(HIDDEN_CLIP, 0), None)]
            start = end

    leads("listed", b["note1"], b["listed_out"])
    write(1, b["note1"])
    leads("grouped", b["grouped"], b["clear"])
    leads("sorted", b["note2"], b["clear"])
    write(2, b["note2"])
    leads("other", b["note3"], b["clear"])
    write(3, b["note3"])
    return sets


def hidden(props):
    return (props.get("opacity") == 0 or props.get("stroke-dashoffset") == 1
            or props.get("clip-path") == HIDDEN_CLIP)


TL = {"crc": (HERO, timeline(HERO)), "crcc": (CUT, timeline(CUT))}
for prefix, (b, sets) in TL.items():
    C = b["C"]
    assert 0.85 <= b["clear"] / C <= 0.95, f"{prefix}: clear at {b['clear'] / C:.1%} of the cycle, not 85–95%"
    for name, frames in sets.items():
        times = [t for t, _, _ in frames]
        assert all(0 <= t <= C for t in times), f"{prefix}-{name}: a beat outside the {C}s cycle"
        assert times == sorted(times), f"{prefix}-{name}: offsets decrease {times}"
        first, last = frames[0][1], frames[-1][1]
        assert first == last or (hidden(first) and hidden(last)), f"{prefix}-{name}: frame 0 ≠ the seam {first} {last}"
        for (t1, p1, _), (t2, p2, _) in zip(frames, frames[1:]):
            assert t1 != t2 or p1 == p2, f"{prefix}-{name}: two values at {t1}s"
    # Notes one at a time: each writes only after the one before it has finished.
    for a, c in (("note1", "note2"), ("note2", "note3")):
        n = int(a[-1])
        ends = sets[f"n{n}-l{len(NOTES[a])}"][2][0]
        assert ends <= b[c], f"{prefix}: {a} still writing at {c}"
    # The hold: ~2s on the hero, ~1s on the cut (cover-standards.md → Motion Pacing → Beats), to within 10%.
    hold = b["clear"] - (b["note3"] + b["lead"] + b["write"])
    assert hold >= 0.9 * (2.0 if prefix == "crc" else 1.0) - 1e-9, f"{prefix}: hold {hold:.2f}s, short of the standard"

ORDER = sorted({n for _, s in TL.values() for n in s})
if DRY:
    print(json.dumps({p: {k: v for k, v in b.items()} for p, (b, _) in TL.items()}, indent=1))
    sys.exit()


def pct(t, C):
    return "100%" if t >= C else (f"{t / C * 100:.3f}".rstrip("0").rstrip(".") + "%")


def css(prefix, b, sets):
    out = []
    for name, frames in sets.items():
        lines = [f"@keyframes {prefix}-{name} {{"]
        last, last_props = None, None
        for t, props, ease in frames:
            p = pct(t, b["C"])
            if p == last:   # a repeat at the same offset must carry the same values; keep the later easing
                assert props == last_props, f"{prefix}-{name}: two values round to {p}"
                lines.pop()
            decls = "".join(f"    {k}: {v};\n" for k, v in props.items())
            if ease:
                decls += f"    animation-timing-function: {ease};\n"
            lines.append(f"  {p} {{\n{decls}  }}")
            last, last_props = p, props
        out.append("\n".join(lines + ["}"]))
    return "\n".join(out)


PLAY = ['.cover[data-playing="true"]', '[data-cover-active="true"] .cover', "[data-cover-host]:is(:hover, :focus-within) .cover"]
play = lambda extra="": ":is(" + ", ".join(s + extra for s in PLAY) + ")"


def names(prefix, sets):
    return "".join(f"    & .crc-{c} {{\n      animation-name: {prefix + '-' + c if c in sets else 'none'};\n    }}\n"
                   for c in ORDER)


sel = ",\n".join(f"        .crc-{c}" for c in ORDER)
hero_b, cut_b = HERO, CUT
out = f"""/* The components-radar cover's cycle (DESIGN.md → Hero Cover → Artefact cover rules → Product screen). Generated by
   assets-source/covers/cr_surfaces.py — do not edit by hand. Hero {hero_b['C']:g}s, cut {cut_b['C']:g}s.
   Declared exceptions to the duration scale: the cycles, their clears, the beat timings below and the panel's spinner
   (one turn per 0.8s, the beta's own).

   Declared custom values of this cover's own:
   - The screen is a rebuild of the beta's results page and keeps its own light theme in both site themes: its colours
     are the beta's (components-radar.tsx), read off the live page's computed styles.
   - Glides, pops and the clear ease sine in-out, {GLIDE}; a leader draws on {LEAD_EASE}; the query types in
     {TYPE_STEPS}, one step per character.
   - Notes are Caveat 700 at 32px (the shared annotation is 30px regular) with 2px leaders, set beside a dense screen.
   - The cut starts with "BC547" already typed and skips the panel's first stage: typing in seven seconds reads as
     flicker, so the opening beat is dropped whole rather than rushed. */

.crc {{
  position: absolute;
  inset: 0;
}}
.crc > svg {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}}
/* The bar fills from its left edge; the spinner turns about its own centre. */
.crc-progress {{
  transform-box: fill-box;
  transform-origin: 0 0;
  transform: scaleX(0.09);
}}
.crc-spinner {{
  transform-box: fill-box;
  transform-origin: 50% 50%;
}}
/* Static base (reduced motion, OG frame): the complete frame — the typed query, no panel. */
.crc-typing {{
  transform: translateX(56px);
}}
.crc-panel {{
  opacity: 0;
}}
.crc-icon {{
  opacity: 0.35;
}}
.crc {{
  --crc-cycle: {hero_b['C']:g}s;
}}
.cover:not([data-variant="hero"]) .crc {{
  --crc-cycle: {cut_b['C']:g}s;
}}
@media (prefers-reduced-motion: no-preference) {{
  {play()}
    .crc {{
    & :is(
{sel}
      ) {{
      animation-duration: var(--crc-cycle);
      animation-iteration-count: infinite;
      animation-fill-mode: both;
      animation-timing-function: linear;
    }}
    & .crc-spinner {{
      animation: crc-spin 0.8s linear infinite;
    }}
{names('crc', TL['crc'][1])}  }}
  {play(':not([data-variant="hero"])')}
    .crc {{
{names('crcc', TL['crcc'][1])}  }}
}}

@keyframes crc-spin {{
  to {{
    transform: rotate(360deg);
  }}
}}
"""
for prefix, (b, sets) in TL.items():
    out += f"\n/* {prefix}: {b['C']:g}s */\n" + css(prefix, b, sets) + "\n"
open(CSS_PATH, "w").write(out) if not PLANT else None
if PLANT:
    sys.exit("planted fault passed every assert")
subprocess.run(["npx", "biome", "format", "--write", CSS_PATH], check=True, capture_output=True)
print("wrote", CSS_PATH, len(out.splitlines()), "lines;", len(ORDER), "classes")
for prefix, (b, sets) in TL.items():
    print(prefix, "C", b["C"], "clear", b["clear"], f"({b['clear'] / b['C']:.1%})", "keyframe sets", len(sets))
