# Writes the masked-autoencoders cover's stylesheet, on two timelines: the
# hero's, and a 7s cut for every other surface (Home spotlight, Work card, post rail). Beats, one at a time:
#   the bubble pops in over the masked input with the full photo → the photo and the grid mask in the same waves while
#   the grid swells (emphasis) → "75% masking / sweet spot" → the dash runs arrow 1 while the bubble glides to the
#   encoder → the encoder swells, the visible patches flicker → the encoder's note → arrow 2 + glide → the decoder
#   swells, the hidden patches flicker → arrow 3 + glide → the reconstruction fills in, photo and grid in the same
#   waves, the output grid swells → hold → quick clear back to the first frame.
# Every timed element has its own keyframes per surface (maec-* hero, maecc-* cut), so the component carries no timing.
#   python assets-source/covers/mae_surfaces.py [--dry-run]   → src/components/project/covers/artefacts/masked-autoencoders.css
import json, subprocess, sys

DRY = "--dry-run" in sys.argv
CSS_PATH = "src/components/project/covers/artefacts/masked-autoencoders.css"
EASE = "animation-timing-function: cubic-bezier(0.2, 0.7, 0.2, 1)"
INOUT = "animation-timing-function: cubic-bezier(0.45, 0.05, 0.25, 1)"
STEP = "animation-timing-function: step-end"
# Sine in-out: no steep middle, so a glide, an emphasis fade or the clear never covers most of its distance in one frame.
SINE = "animation-timing-function: cubic-bezier(0.37, 0, 0.63, 1)"
WAVES = 7
NOTES = [["75% masking", "sweet spot"], ["66.85% linear-probe acc", "vs 32.7% with no masking"]]

# The component's geometry (masked-autoencoders.tsx: SCALE, CX, CY, GRID, STOPS, TAIL_TIP) — the bubble's stops and
# its tail tip, the scale origin. It is drawn at the last stop, so each stop is an offset from there.
SCALE = 0.78
CX = lambda x: 134.73 + SCALE * x
CY = lambda y: 162.44 + SCALE * y
GRID = 5 * 45 * SCALE + 40 * SCALE
STOPS = [CX(120) + GRID / 2, CX(512), CX(680), CX(808) + GRID / 2]
TAIL = (round(STOPS[3], 2), round(CY(202) - 16, 2))


def beats(spec):
    """spec: list of (name, duration, gap-before). Returns {name: (start, end)} and the end time."""
    t, out = 0.0, {}
    for name, dur, gap in spec:
        t += gap
        out[name] = (round(t, 3), round(t + dur, 3))
        t += dur
    return out, round(t, 3)


def waves(t0, step, dur):
    return [(round(t0 + k * step, 3), round(t0 + k * step + dur, 3)) for k in range(WAVES)]


def timeline(cut):
    W = (0.1, 0.1) if cut else (0.26, 0.24)
    spec = [("pop", 0.45 if cut else 0.6, 0.1 if cut else 0.05),
            ("see", 0.2 if cut else 0.4, 0),
            ("mask", W[0] * (WAVES - 1) + W[1], 0),
            ("n0", 0.5 if cut else 0.95, 0.12 if cut else 0.2),
            ("go1", 0.35 if cut else 0.7, 0.12 if cut else 0.35),
            ("enc", 0.45 if cut else 1.0, 0),
            ("n1", 0.6 if cut else 1.1, 0.1 if cut else 0.15),
            ("go2", 0.25 if cut else 0.5, 0.12 if cut else 0.3),
            ("dec", 0.4 if cut else 1.0, 0),
            ("go3", 0.3 if cut else 0.6, 0.1 if cut else 0.15),
            ("fill", W[0] * (WAVES - 1) + W[1], 0.06 if cut else 0.05)]
    b, end = beats(spec)
    clear = 0.35 if cut else 0.6
    hold = round(7.0 - clear - end, 3) if cut else 2.0     # the cut runs exactly 7s; its spare time is hold
    return dict(b, CLEAR=round(end + hold, 3), C=round(end + hold + clear, 3), hold=hold,
                drop_w=waves(b["mask"][0], *W), fill_w=waves(b["fill"][0], *W), blink=0.15 if cut else 0.24)


TL = {"maec": timeline(False), "maecc": timeline(True)}
assert 12 <= TL["maec"]["C"] <= 15, TL["maec"]["C"]
assert TL["maecc"]["C"] <= 7.0 and TL["maecc"]["CLEAR"] - TL["maecc"]["hold"] < 6.6, "the cut's last beat after the spotlight turn"
for T in TL.values():   # one thing at a time: the beats never overlap
    names = ["pop", "see", "mask", "n0", "go1", "enc", "n1", "go2", "dec", "go3", "fill"]
    assert all(T[a][1] <= T[b][0] for a, b in zip(names, names[1:])), T
if DRY:
    print(json.dumps({k: {n: v for n, v in T.items() if n not in ("drop_w", "fill_w")} for k, T in TL.items()}, indent=1))
    sys.exit()


def css(prefix, T):
    C, CLEAR = T["C"], T["CLEAR"]
    P = lambda t: "100%" if t >= C else (f"{t / C * 100:.3f}".rstrip("0").rstrip(".") + "%")

    def kf(name, stops):
        out = [f"@keyframes {prefix}-{name} {{"]
        for times, decls in stops:
            sel = ", ".join(P(x) for x in (times if isinstance(times, tuple) else (times,)))
            out.append(f"  {sel} {{\n" + "".join(f"    {d};\n" for d in decls) + "  }")
        return "\n".join(out + ["}"])

    b = []
    for k, (w0, w1) in enumerate(T["drop_w"]):
        b.append(kf(f"drop-{k}", [((0, w0), ["opacity: 0", EASE]), ((w1, CLEAR), ["opacity: 1", SINE]), (C, ["opacity: 0"])]))
    for k, (w0, w1) in enumerate(T["fill_w"]):
        b.append(kf(f"fill-{k}", [((0, w0), ["opacity: 1", EASE]), ((w1, CLEAR), ["opacity: 0", SINE]), (C, ["opacity: 1"])]))
    f0 = T["fill"][0]
    b.append(kf("swap", [((0, round(f0 - 0.001, 3)), ["opacity: 0", STEP]), ((f0, C), ["opacity: 1"])]))
    # The bubble pops in over the input, glides stop to stop in the dash's windows, pops out in the clear.
    dx = [round(x - STOPS[3], 2) for x in STOPS]
    tr = lambda i, k=1: f"transform: translate({dx[i]}px, 0) scale({k})"
    p0, p1 = T["pop"]
    stops = [((0, p0), ["opacity: 0", tr(0, 0.4), SINE]),
             (round(p0 + 0.6 * (p1 - p0), 3), ["opacity: 1", tr(0, 1.06), SINE]),
             ((p1, T["go1"][0]), ["opacity: 1", tr(0), SINE])]
    for i, g, nxt in ((1, "go1", T["go2"][0]), (2, "go2", T["go3"][0]), (3, "go3", CLEAR)):
        stops.append(((T[g][1], nxt), ["opacity: 1", tr(i), SINE]))
    stops.append((C, ["opacity: 0", tr(3, 0.6)]))
    b.append(kf("bub", stops))
    # The dash runs its arrow in the bubble's glide window: in at the arrow's start, out past its head.
    for n, g in ((1, "go1"), (2, "go2"), (3, "go3")):
        g0, g1 = T[g]
        b.append(kf(f"d{n}", [((0, g0), ["opacity: 0", "stroke-dashoffset: 0.5", STEP]),
                              (round(g0 + 0.001, 3), ["opacity: 1", "stroke-dashoffset: 0.5", INOUT]),
                              (g1, ["opacity: 1", "stroke-dashoffset: -1", STEP]),
                              ((round(g1 + 0.001, 3), C), ["opacity: 0", "stroke-dashoffset: -1"])]))
    # Emphasis: the element under the bubble swells and takes an accent outline for its beat.
    for el, w in (("in", "mask"), ("enc", "enc"), ("dec", "dec"), ("out", "fill")):
        a0, a1 = T[w]
        rise = min(0.35, 0.35 * (a1 - a0))
        b.append(kf(f"em-{el}", [((0, a0), ["transform: scale(1)", SINE]),
                                 ((round(a0 + rise, 3), round(a1 - rise, 3)), ["transform: scale(1.04)", SINE]),
                                 ((a1, C), ["transform: scale(1)"])]))
        b.append(kf(f"ol-{el}", [((0, a0), ["opacity: 0", SINE]),
                                 ((round(a0 + rise, 3), round(a1 - rise, 3)), ["opacity: 1", SINE]),
                                 ((a1, C), ["opacity: 0"])]))
    # Processing: the visible patches flicker over the encoder, the hidden ones over the decoder.
    for tag, w in (("vfl", "enc"), ("mfl", "dec")):
        a0, a1 = T[w]
        per = T["blink"]
        for k in range(WAVES):
            # Each blink ramps up and down rather than switching, so the processing shimmers instead of strobing.
            t = a0 + 0.04 + k * per / WAVES   # starts once the bubble has landed, not on its landing frame
            st = [((0, round(t, 3)), ["opacity: 0"])]
            while t + per * 0.6 < a1:
                st += [(round(t + per * 0.25, 3), ["opacity: 0.55"]), (round(t + per * 0.6, 3), ["opacity: 0"])]
                t += per
            st.append((C, ["opacity: 0"]))
            b.append(kf(f"{tag}-{k}", st))
    for n, lines in enumerate(NOTES):
        x0, x1 = T[f"n{n}"]
        W = x1 - x0
        b += [kf(f"n{n}-on", [((0, x0), ["opacity: 0", STEP]), ((x0 + 0.01, CLEAR), ["opacity: 1", SINE]), (C, ["opacity: 0"])]),
              kf(f"n{n}-lead", [((0, x0), ["stroke-dashoffset: 1", EASE]), ((x0 + 0.3 * W, C), ["stroke-dashoffset: 0"])]),
              kf(f"n{n}-barb", [((0, x0 + 0.3 * W), ["opacity: 0"]), ((x0 + 0.35 * W, C), ["opacity: 1"])])]
        lens = [len(l) for l in lines]
        w0 = x0 + 0.3 * W
        for k, n_ch in enumerate(lens):
            w1 = w0 + 0.7 * W * n_ch / sum(lens)
            b.append(kf(f"n{n}-l{k + 1}", [((0, w0), ["clip-path: inset(0 100% 0 0)"]), ((w1, C), ["clip-path: inset(0 0 0 0)"])]))
            w0 = w1
    return "\n".join(b)


CLASSES = ([f"drop-{k}" for k in range(WAVES)] + [f"fill-{k}" for k in range(WAVES)] + ["swap", "bub", "d1", "d2", "d3"]
           + [f"{p}-{e}" for e in ("in", "enc", "dec", "out") for p in ("em", "ol")]
           + [f"{t}-{k}" for t in ("vfl", "mfl") for k in range(WAVES)]
           + [c for n, lines in enumerate(NOTES) for c in [f"n{n}-on", f"n{n}-lead", f"n{n}-barb"] + [f"n{n}-l{k + 1}" for k in range(len(lines))]])
PLAY = ['.cover[data-playing="true"]', '[data-cover-active="true"] .cover', "[data-cover-host]:is(:hover, :focus-within) .cover"]
play = lambda extra="": ":is(" + ", ".join(s + extra for s in PLAY) + ")"
names = lambda prefix: "".join(f"    & .maec-{c} {{\n      animation-name: {prefix}-{c};\n    }}\n" for c in CLASSES)
sel = ",\n".join(f"        .maec-{c}" for c in CLASSES)
leads = ", ".join(f".maec-n{n}-lead" for n in range(len(NOTES)))

out = f"""/* The masked-autoencoders cover's cycle (DESIGN.md → Hero Cover → Artefact cover rules). Generated by
   assets-source/covers/mae_surfaces.py — do not edit by hand. Hero {TL['maec']['C']:g}s, cut {TL['maecc']['C']:g}s.
   Declared exceptions to the duration scale: the cycles, their clears and the beat timings below.

   Declared custom values of this cover's own: the report's photo rides in a chat bubble over a schematic MAE flow
   drawn as a live cover's diagram (tokens, the focal rule's accent on the visible cells).
   - The bubble is a solid --ink ground with a 14px corner and a tail, so the photo holds against the cover ground in
     both themes.
   - Its hidden patches take the figure's own mask grey, rgb(123, 116, 103), read off the figure.
   - The bubble glides in the same windows as an accent dash on each arrow; the element under it swells to 1.04 with
     a 4px --accent outline; patches being processed shimmer in --accent at up to 0.55 opacity. */

.mae {{
  position: absolute;
  inset: 0;
}}
.mae > svg {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}}
/* The bubble scales about its tail tip and glides stop to stop; an element swells about its own centre. */
.maec-bub {{
  transform-box: view-box;
  transform-origin: {TAIL[0]}px {TAIL[1]}px;
}}
.maec-em {{
  transform-box: fill-box;
  transform-origin: center;
}}
/* Static base (reduced motion, OG frame): the complete frame — motion-only marks off. */
.maec-dash,
.maec-ol,
.maec-flick,
.maec-fill {{
  opacity: 0;
}}
.maec {{
  --maec-cycle: {TL['maec']['C']:g}s;
}}
.cover:not([data-variant="hero"]) .maec {{
  --maec-cycle: {TL['maecc']['C']:g}s;
}}
@media (prefers-reduced-motion: no-preference) {{
  {play()}
    .maec {{
    & :is(
{sel}
      ) {{
      animation-duration: var(--maec-cycle);
      animation-iteration-count: infinite;
      animation-fill-mode: both;
      animation-timing-function: linear;
    }}
    & :is({leads}) {{
      stroke-dasharray: 1;
    }}
{names('maec')}  }}
  {play(':not([data-variant="hero"])')}
    .maec {{
{names('maecc')}  }}
}}
"""
for k, T in TL.items():
    out += f"\n/* {k}: {T['C']:g}s */\n" + css(k, T) + "\n"
open(CSS_PATH, "w").write(out)
subprocess.run(["npx", "biome", "format", "--write", CSS_PATH], check=True, capture_output=True)
print("wrote", CSS_PATH, len(out.splitlines()), "lines")
for k, T in TL.items():
    print(k, "C", T["C"], "hold", T["hold"], "last beat ends", round(T["CLEAR"] - T["hold"], 3))
