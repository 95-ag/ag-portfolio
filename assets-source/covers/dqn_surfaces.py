# Writes the lane-localization cover's stylesheet: one timeline per surface — the hero's, and a 7s cut
# for every other surface (Home spotlight, Work card, post rail). Beats run one at a time, the detector's
# blue between the ground truth and the agent:
#   the ground truth draws in → its note → the detector's lanes draw in → its note → for each lane the camera moves onto
#   it and the agent's lane draws in discrete steps → the camera returns → the agent's note → hold → the lanes and notes
#   fade off the photo.
# The cut has no camera tour, and nothing writes all at once (hard to read on a card): the agent's
# four lanes arrive together, and the time the tour took goes to the notes, which write slower with air between them.
# The camera is a real, eased zoom: each move is written as a run of keyframes along an
# eased path, the scale changing geometrically and the point at the frame's centre moving straight, so the view never
# swings about the photo's corner as an interpolated translate-and-scale does. The first two notes step aside (fade)
# inside the camera's first move and come back once it has returned (mid-return the zoomed photo under note 0 is too light for white).
# Every timed element has its own keyframes per surface (dqn-* hero, dqnc-* cut), so the component carries no timing.
#   python assets-source/covers/dqn_surfaces.py [--dry-run]   → src/components/project/covers/artefacts/dqn-lane-localization.css
import json, math, os, re, subprocess, sys

DRY = "--dry-run" in sys.argv
EASE = "animation-timing-function: cubic-bezier(0.45, 0.05, 0.25, 1)"
CSS_PATH = "src/components/project/covers/artefacts/dqn-lane-localization.css"
TS_PATH = "src/components/project/covers/artefacts/dqn-lanes.ts"

# The lanes, read from the generated module (the same numbers the component draws).
ts = open(TS_PATH).read()
def lanes(name):
    block = ts[ts.index(f"export const {name}_LANES"):]
    block = block[: block.index("];") + 2]
    return [[tuple(map(float, p)) for p in re.findall(r"\[(-?[\d.]+),\s*(-?[\d.]+)\]", lane)]
            for lane in re.findall(r"\[\s*(\[[^\[\]]+\](?:,\s*\[[^\[\]]+\])*),?\s*\]", block)]
GREEN, BLUE, RED = lanes("GREEN"), lanes("BLUE"), lanes("RED")
assert len(GREEN) == len(BLUE) == len(RED) == 4, (len(GREEN), len(BLUE), len(RED))
assert all(len(l) >= 2 for l in GREEN + BLUE + RED), [len(l) for l in GREEN + BLUE + RED]

IMG_W, IMG_H = 1280, 720
VISIBLE_X = (64, 1216)            # the 16:10 frame shows the middle 1152 of the frame's 1280 columns
CENTRE = ((VISIBLE_X[0] + VISIBLE_X[1]) / 2, IMG_H / 2)
VP = (670, 190)                   # where the lanes meet
length = lambda l: sum(math.dist(a, b) for a, b in zip(l, l[1:]))
lane_pts = lambda i: GREEN[i] + BLUE[i] + RED[i]

# The camera visits the lanes sweeping round the road, left to right through the vanishing point.
ORDER = sorted(range(4), key=lambda i: -math.atan2(RED[i][-1][1] - VP[1], RED[i][-1][0] - VP[0]))
SCALE = (1.35, 2.0)               # every zoom at least this far in, never past this
MARGIN = 0.07                     # of the window, round the lane
SUBSTEPS = 14                     # keyframes per camera move


def clamp(s, tx, ty):
    """No edge of the photo may come into the frame."""
    return s, max(min(tx, VISIBLE_X[0]), VISIBLE_X[1] - s * IMG_W), max(min(ty, 0.0), IMG_H - s * IMG_H)


def view(i):
    """(scale, translate x px, translate y px) that frame lane i — all three of its lines."""
    if i is None:
        return 1.0, 0.0, 0.0
    xs, ys = [p[0] for p in lane_pts(i)], [p[1] for p in lane_pts(i)]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    fit = min((VISIBLE_X[1] - VISIBLE_X[0]) * (1 - 2 * MARGIN) / w, IMG_H * (1 - 2 * MARGIN) / h)
    s = min(SCALE[1], max(SCALE[0], fit))
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return clamp(s, CENTRE[0] - s * cx, CENTRE[1] - s * cy)


def pct(v):
    s, tx, ty = v
    return round(s, 4), round(tx / IMG_W * 100, 3), round(ty / IMG_H * 100, 3)


CAMS = {i: pct(view(i)) for i in range(4)}


def ease(p):
    """Ease in and out (cubic): slow away, slow in to land."""
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def path(a, b, p):
    """The camera between views a and b at progress p: scale geometric, the frame-centre point straight across."""
    (s0, tx0, ty0), (s1, tx1, ty1) = a, b
    c0 = ((CENTRE[0] - tx0) / s0, (CENTRE[1] - ty0) / s0)
    c1 = ((CENTRE[0] - tx1) / s1, (CENTRE[1] - ty1) / s1)
    q = ease(p)
    s = s0 * (s1 / s0) ** q
    cx, cy = c0[0] + (c1[0] - c0[0]) * q, c0[1] + (c1[1] - c0[1]) * q
    return clamp(s, CENTRE[0] - s * cx, CENTRE[1] - s * cy)


def steps(i, per):
    return max(6, round(length(RED[i]) / per))


# Each note's line widths (notes units, Caveat 700 at 32px), from the layout dqn-leaders.py wrote.
NOTE_WIDTHS = {int(n): v["widths"] for n, v in json.load(open("assets-source/covers/dqn_notes.json")).items()}


def timeline(prefix, *, breath, green, blue, gap, move, draw, settle, W, text_at, hold=None, erase=None, clear=None,
             cycle=None, step_px, tour=True):
    note = (text_at + 1.05) * W
    t = {"order": ORDER, "move": move}
    at = breath
    t["green"] = [round(at, 3), round(at + green, 3)]
    at += green + gap
    t["notes"] = [round(at, 3)]
    at += note + gap
    t["blue"] = [round(at, 3), round(at + blue, 3)]
    at += blue + gap
    t["notes"].append(round(at, 3))
    at += note + gap
    t["zoom"], t["red"] = [], {}
    if tour:
        for i in ORDER:
            t["zoom"].append([round(at, 3), round(at + move, 3), i])
            at += move
            t["red"][i] = [round(at, 3), round(at + draw, 3), steps(i, step_px)]
            at += draw + settle
        t["zoom"].append([round(at, 3), round(at + move, 3), None])   # back out to the whole road
        at += move + gap
    else:
        for i in ORDER:
            t["red"][i] = [round(at, 3), round(at + draw, 3), steps(i, step_px)]
        at += draw + gap
    t["notes"].append(round(at, 3))
    last = at + note
    if clear is None:
        cycle = round(last + hold + erase, 1)
        clear = round(cycle - erase, 2)
    t.update(C=cycle, CLEAR=clear, W=W, text_at=text_at, last=round(last, 3), hold=round(clear - last, 3))
    # Hold the finished frame ~2s on the hero and ~1s on the cut.
    assert clear - last >= (1.95 if prefix == "dqn" else 0.95), (prefix, last, clear)
    assert 0.05 <= round((cycle - clear) / cycle, 4) <= 0.15, (prefix, cycle, clear)   # DESIGN.md: clear in the last 5–15%
    return t


H = timeline("dqn", breath=0.3, green=1.0, blue=0.9, gap=0.15, move=0.85, draw=0.65, settle=0.1, W=0.5, text_at=0.2,
             hold=2.0, erase=0.75, step_px=55)
K = timeline("dqnc", breath=0.05, green=0.6, blue=0.55, gap=0.2, move=0, draw=0.8, settle=0, W=0.55, text_at=0.2,
             clear=6.65, cycle=7.0, step_px=70, tour=False)
assert 12 <= H["C"] <= 15, H["C"]
assert K["last"] < 6.6, K["last"]                 # finished before the spotlight turns (7.7s advance, 1050ms first wait)

if DRY:
    print(json.dumps({"order": ORDER, "cameras": CAMS, "hero": {k: H[k] for k in ("C", "CLEAR", "hold", "green", "blue", "zoom", "red", "notes")},
                      "cut": {k: K[k] for k in ("C", "CLEAR", "hold", "green", "blue", "zoom", "red", "notes")}}, indent=1))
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
    # Lanes draw near end first: a dash offset of −1 hides the path from its far end (pathLength 1, dasharray 1).
    fade = [(CLEAR, ["opacity: 1"]), (C, ["opacity: 0", "stroke-dashoffset: 0"])]
    for name, label in (("green", "The ground truth"), ("blue", "The detector's lanes")):
        a0, a1 = T[name]
        b.append(f"/* {label} draw in, all four together, from the near end toward the vanishing point. */\n"
                 + kf(name, [((0, a0), ["opacity: 1", "stroke-dashoffset: -1", EASE]), (a1, ["stroke-dashoffset: 0"])] + fade))
    cam = lambda v: "transform: translate({1}%, {2}%) scale({0})".format(*pct(v)) if v != (1.0, 0.0, 0.0) else "transform: translate(0, 0) scale(1)"
    stops, cur = [(0, [cam(view(None))])], view(None)
    for z0, z1, i in T["zoom"]:
        dest = view(i)
        for k in range(SUBSTEPS + 1):
            p = k / SUBSTEPS
            stops.append((z0 + (z1 - z0) * p, [cam(dest if k == SUBSTEPS else path(cur, dest, p))]))
        cur = dest
    b.append("/* The camera moves onto each lane in turn, holds while the agent's lane draws, and returns to the whole road;\n"
             "   each move is a run of keyframes along an eased zoom (scale geometric, the frame-centre point straight). */\n"
             + kf("stage", stops + [(C, [cam(view(None))])]))
    reds = []
    for i, (r0, r1, n) in T["red"].items():
        reds.append(kf(f"red-{i}", [((0, r0), ["opacity: 1", "stroke-dashoffset: -1", f"animation-timing-function: steps({n}, end)"]),
                                    (r1, ["stroke-dashoffset: 0"])] + fade))
    b.append("/* Each of the agent's lanes arrives in discrete steps, as the agent moves its points"
             + (": one lane per camera stop. */\n" if T["zoom"] else ", all four together. */\n") + "\n".join(reds))
    W, ta, notes = T["W"], T["text_at"], []
    if T["zoom"]:
        away0, away1 = T["zoom"][0][0], T["zoom"][0][0] + 0.3 * T["move"]
        back0, back1 = T["zoom"][-1][1], T["zoom"][-1][1] + 0.12   # once the camera has landed: mid-return the zoomed photo under note 0 is too light
    for n, x in enumerate(T["notes"]):
        if n < 2 and T["zoom"]:   # steps aside inside the camera's first move, back once it has returned
            on = [((0, x), ["opacity: 0", "animation-timing-function: step-end"]), ((x + 0.01, away0), ["opacity: 1"]),
                  ((away1, back0), ["opacity: 0"]), ((back1, CLEAR), ["opacity: 1"]), (C, ["opacity: 0"])]
        else:
            on = [((0, x), ["opacity: 0", "animation-timing-function: step-end"]), ((x + 0.01, CLEAR), ["opacity: 1"]), (C, ["opacity: 0"])]
        notes += [kf(f"note-on-{n}", on),
                  kf(f"n{n}-lead", [((0, x), ["stroke-dashoffset: 1", EASE]), ((x + 0.3 * W, C), ["stroke-dashoffset: 0"])]),
                  kf(f"n{n}-barb", [((0, x + 0.3 * W), ["opacity: 0"]), ((x + 0.35 * W, C), ["opacity: 1"])]),
                  ]
        # The lines write one after another inside the note's write window, each for its share of the ink.
        widths = [w for w in NOTE_WIDTHS[n]]
        w0 = x + ta * W
        for k, w in enumerate(widths):
            w1 = w0 + 1.05 * W * w / sum(widths)
            notes.append(kf(f"n{n}-l{k + 1}", [((0, w0), ["clip-path: inset(0 100% 0 0)"]), ((w1, C), ["clip-path: inset(0 0 0 0)"])]))
            w0 = w1
    b.append(f"/* Notes, each once its lines are drawn ({', '.join(f'{x:g}s' for x in T['notes'])}): the leader draws, the arrowhead\n"
             "   lands, then the line writes on; the note-on group steps the first two aside while the camera is in close and\n"
             "   erases every note with the frame. */\n" + "\n".join(notes))
    return "\n\n".join(b)


CLASSES = (["green", "blue", "stage"] + [f"red-{i}" for i in range(4)] + [f"note-on-{n}" for n in range(3)]
           + [f"n{n}-{k}" for n in range(3) for k in ("lead", "barb")]
           + [f"n{n}-l{k + 1}" for n in range(3) for k in range(len(NOTE_WIDTHS[n]))])
PLAY = ['.cover[data-playing="true"]', '[data-cover-active="true"] .cover', "[data-cover-host]:is(:hover, :focus-within) .cover"]
play = lambda extra="": ":is(" + ", ".join(s + extra for s in PLAY) + ")"
names = lambda prefix, classes: "".join(f"    & .dqn-{c} {{\n      animation-name: {prefix}-{c};\n    }}\n" for c in classes)
head = f"""/* The lane-localization cover's cycle (DESIGN.md → Hero Cover → Artefact cover rules). Generated by
   assets-source/covers/dqn_surfaces.py (do not edit by hand) from one set of beats run on two timelines: the hero's {H['C']:g}s, and a {K['C']:g}s cut for
   every other surface (Home spotlight, Work card, post rail). The ground truth draws in and its note points at it; the
   detector's lanes draw in and theirs does; the agent's lanes arrive in discrete steps — on the hero the camera moves
   onto each lane in turn and returns, on the cut all four arrive together — and the agent's note points at them. The complete frame
   holds, then the lanes and notes fade off the photo. Each timed element has its own keyframes per surface, so the
   component carries no timing. Declared exceptions to the duration scale: the cycles, their clears
   ({H['C'] - H['CLEAR']:.2g}s and {K['C'] - K['CLEAR']:.2g}s), the camera's eased path and the beat timings below.

   Declared custom values of this cover's own:
   - The lanes keep the source figure's data colours: pure green (ground truth), pure blue (the detector) and pure
     red (the agent).
   - The notes are white over the photo's road, where neither --cover-focal passes: the slot ink reads at best 2.1:1
     light and 2.65:1 dark against the photo, on each note's worst hero frame.
   - The notes are Caveat 700 at 32px with 2.5px leaders, heavier than the shared annotation, so they hold against a
     photograph.
   - Contrast exception: the agent's note sits on the sunlit concrete, about 2.3:1 against the brightest pixel
     behind it — the one cover note under 4.5:1, chosen over an outline, a shade under it, and keeping it in the
     shadow. The other two notes pass. */

.dqn {{
  --dqn-cycle: {H['C']:g}s;
  /* The declared custom values above: the source figure's data colours, and the notes' ink over the photo. */
  --dqn-truth: #00ff00;
  --dqn-detector: #0000ff;
  --dqn-agent: #ff0000;
  --dqn-note: #ffffff;
}}
.cover:not([data-variant="hero"]) .dqn {{
  --dqn-cycle: {K['C']:g}s;
}}

/* The photo is 16:9 and the frame 16:10: the stage keeps the photo's shape at the frame's height, centred, so the
   frame shows its middle 1152 of 1280 columns. The lanes share its coordinates; the camera moves both together. */
.dqn {{
  position: absolute;
  inset: 0;
  overflow: hidden;
}}
.dqn-stage {{
  position: absolute;
  top: 0;
  left: -5.5556%;
  width: 111.1111%;
  height: 100%;
  transform-origin: 0 0;
}}
.dqn-road {{
  position: absolute;
  inset: 0;
  background: url(/projects/dqn-lane-localization/road.jpg) center / 100% 100% no-repeat;
}}
.dqn-lanes,
.dqn-notes {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}}

/* Play state as cover.css → Play defines it. */
@media (prefers-reduced-motion: no-preference) {{
  {play()} .dqn {{
    & :is({', '.join('.dqn-' + c for c in CLASSES)}) {{
      animation-duration: var(--dqn-cycle);
      animation-iteration-count: infinite;
      animation-fill-mode: both;
      animation-timing-function: linear;
    }}
    & :is(.dqn-green, .dqn-blue, {', '.join(f'.dqn-red-{i}' for i in range(4))}) {{
      stroke-dasharray: 1;
    }}
    & :is(.dqn-n0-lead, .dqn-n1-lead, .dqn-n2-lead) {{
      stroke-dasharray: 1;
    }}
{names("dqn", CLASSES)}  }}
  {play(':not([data-variant="hero"])')} .dqn {{
{names("dqnc", CLASSES)}  }}
}}
"""
out = head + "\n/* ── The hero's keyframes ── */\n\n" + css("dqn", H) + "\n\n/* ── The cut's keyframes ── */\n\n" + css("dqnc", K) + "\n"
open(CSS_PATH, "w").write(out)
subprocess.run(["npx", "biome", "format", "--write", CSS_PATH], check=True, capture_output=True)
os.makedirs("tmp/hero-covers", exist_ok=True)  # the cover checks under tmp/ (gitignored) read the timeline
json.dump({"hero": H, "cut": K, "cameras": CAMS}, open("tmp/hero-covers/dqn-timeline.json", "w"), indent=1)
print(json.dumps({k: {f: T[f] for f in ("C", "CLEAR", "hold", "last", "notes")} for k, T in (("hero", H), ("cut", K))}))
