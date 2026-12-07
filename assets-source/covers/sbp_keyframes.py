# The SBP cover's keyframe code, read by sbp_surfaces.py and run once per timeline; not a script of its own.
# Every beat waits for the one it follows.
def kf(name, stops):
    out = [f"@keyframes {name} {{"]
    for times, decls in stops:
        sel = ",\n  ".join(P(t) for t in (times if isinstance(times, tuple) else (times,)))
        out.append(f"  {sel} {{\n" + "".join(f"    {d};\n" for d in decls) + "  }")
    return "\n".join(out + ["}"])
EASE = "animation-timing-function: cubic-bezier(0.45, 0, 0.55, 1)"
OUT = "animation-timing-function: cubic-bezier(0.2, 0.7, 0.2, 1)"
def show(name, at, dur=0.3):
    return kf(name, [((0, at), ["opacity: 0"]), ((at + dur, CLEAR), ["opacity: var(--o)"]), (C, ["opacity: 0"])])

# ── Timeline: set per surface by sbp_surfaces.py ──

blocks = []
blocks.append("/* The together-clear for a staggered set (see the head of this file). */\n" + kf("sbp-clear", [((0, 1.2), ["opacity: 0", "animation-timing-function: step-end"]), ((1.21, CLEAR), ["opacity: 1"]), (C, ["opacity: 0"])]))
pulse = lambda prop, peak: [(0, [f"{prop}", OUT]), (0.22, [peak, "animation-timing-function: ease-in-out"]), ((0.5, C), [prop])]
blocks.append(f"/* Sources in turn, each starting as the last one's dot is halfway in (--delay {', '.join(f'{x:g}s' for x in PULSE)}): each enlarges with a heavier ink outline and\n   settles back, its label stepping down by the 4px the box grows so the two never touch. */\n"
    + kf("sbp-pulse", pulse("transform: scale(1)", "transform: scale(1.15)")) + "\n"
    + kf("sbp-pulse-label", pulse("transform: translateY(0)", "transform: translateY(4px)")) + "\n"
    + kf("sbp-pulse-ring", [(0, ["opacity: 0", OUT]), (0.22, ["opacity: 1", "animation-timing-function: ease-in-out"]), ((0.5, C), ["opacity: 0"])]))
blocks.append(f"/* ...and once it has settled (--delay {', '.join(f'{x:g}s' for x in DOT)}), its dot runs down the connector into the junction. */\n" + kf("sbp-src", [(0, ["opacity: 0", "transform: translate(var(--dx), var(--dy))", EASE]), (0.05, ["opacity: 1"]), (0.55, ["opacity: 1", "transform: translate(0, 0)"]), ((0.62, C), ["opacity: 0", "transform: translate(0, 0)"])]))
car = [((0, RUNS[0][0][0]), ["opacity: 0", f"transform: translateX({RUNS[0][0][1]}px)", EASE])]
for i, run in enumerate(RUNS):
    last = i == len(RUNS) - 1
    (t0, x0) = run[0]
    if i: car.append((t0, ["opacity: 0", f"transform: translateX({x0}px)", EASE]))
    car.append((t0 + 0.05, ["opacity: 1"]))
    for t, x in run[1:]:
        car.append((t, ["opacity: 1", f"transform: translateX({x}px)", EASE]))
    tz, xz = run[-1]
    car.append(((tz + 0.05, C) if last else tz + 0.05, ["opacity: 0"] + ([f"transform: translateX({xz}px)"] if last else [])))
blocks.append("/* The page in transit: it leaves a stage once the stage is done, sits under each check while it fills, holding\n   under check 1 while note 2 writes, then carries on into the next stage. */\n" + kf("sbp-carrier", car))
blocks.append("/* A stage's outline turns to the focal colour from the page's arrival until its gate turns. */\n" + "\n".join(kf(f"sbp-active-{i}", [((0, a), ["opacity: 0"]), ((a + 0.15, b), ["opacity: 1"]), ((b + 0.2, C), ["opacity: 0"])]) for i, (a, b) in enumerate(ACTIVE)))
g0 = GATES[0]
blocks.append(f"/* A gate pulses as the page reaches it: the first at {g0}s, the others offset by their --delay\n   ({', '.join(f'{x - g0:.2f}s' for x in GATES[1:])}). */\n" + kf("sbp-gate", [((0, g0 - 0.1), ["transform: scale(1)", OUT]), (g0, ["transform: scale(1.14)", "animation-timing-function: ease-in-out"]), ((g0 + 0.19, C), ["transform: scale(1)"])]))
blocks.append("/* ...the focal badge filling over the grey one from the side the page enters, back to grey with the erase. */\n" + "\n".join(kf(f"sbp-gate-on-{i}", [((0, f0), ["clip-path: inset(0 100% 0 0)", "opacity: 1", "animation-timing-function: cubic-bezier(0.4, 0, 0.3, 1)"]), ((f1, CLEAR), ["clip-path: inset(0 0 0 0)", "opacity: 1"]), (C, ["clip-path: inset(0 0 0 0)", "opacity: 0"])]) for i, (f0, f1) in enumerate(FILLS)))
def typed(name, a):
    return kf(name, [((0, a), ["clip-path: inset(0 100% 0 0)", "opacity: var(--o)", "animation-timing-function: steps(6, end)"]), ((a + 0.25, CLEAR), ["clip-path: inset(0 0 0 0)", "opacity: var(--o)"]), (C, ["clip-path: inset(0 0 0 0)", "opacity: 0"])])
blocks.append(f"/* Prose types in, a word at a time: Content at {TYPE}s, Assets' caption at {TYPE_A}s. */\n" + typed("sbp-type", TYPE) + "\n" + typed("sbp-type-a", TYPE_A))
blocks.append("/* What a stage carries in from the last one fades in with the page (0.3s, so a whole page never pops). */\n" + "\n".join([show("sbp-carry-a", ARRIVE[1]), show("sbp-carry-c", ARRIVE[2]), show("sbp-carry-r", ARRIVE[3]), show("sbp-carry-o", ARRIVE[4])]))
blocks.append("/* Assets: the figure drops into place. */\n" + kf("sbp-settle", [((0, SETTLE[0]), ["opacity: 0", "transform: translateY(8px)", OUT]), ((SETTLE[1], CLEAR), ["opacity: var(--o)", "transform: translateY(0)"]), (C, ["opacity: 0", "transform: translateY(0)"])]))
blocks.append("/* Cover: the hero image slides down into its slot from under the page's top edge — the clip hides exactly what\n   the translate lifts above the edge (--band is the band's height). */\n" + kf("sbp-band", [((0, BAND[0]), ["transform: translateY(calc(-1 * var(--band)))", "clip-path: inset(var(--band) 0 0 0)", "opacity: var(--o)", "animation-timing-function: cubic-bezier(0.2, 0.8, 0.25, 1)"]), ((BAND[1], CLEAR), ["transform: translateY(0)", "clip-path: inset(0 0 0 0)", "opacity: var(--o)"]), (C, ["transform: translateY(0)", "clip-path: inset(0 0 0 0)", "opacity: 0"])]))
scan = [((0, SCAN[0][0] - 0.05), ["opacity: 0", "transform: translateY(0)", "animation-timing-function: ease-in-out"])]
for i, (a, b) in enumerate(SCAN):
    if i: scan.append((a + 0.01, ["opacity: 0", "transform: translateY(0)", "animation-timing-function: ease-in-out"]))
    scan += [(a + 0.05, ["opacity: 0.7"]), (b - 0.05, ["opacity: 0.7"])]
    scan.append(((b, C) if i == len(SCAN) - 1 else b, ["opacity: 0", "transform: translateY(var(--scan))"]))
blocks.append("/* Review: two cold reads pass down the page (--scan is the distance); only then is its grey check stamped in\n   the focal colour. */\n" + kf("sbp-scan", scan) + "\n" + kf("sbp-stamp", [((0, STAMP[0]), ["opacity: 0", "transform: scale(0.9)", "animation-timing-function: cubic-bezier(0.3, 0, 0.2, 1)"]), (STAMP[1], ["opacity: 1", "transform: scale(1.12)", "animation-timing-function: ease-out"]), ((STAMP[2], CLEAR), ["opacity: 1", "transform: scale(1)"]), (C, ["opacity: 0", "transform: scale(1)"])]))
blocks.append("/* The reusable page waits as a faint placeholder; it arrives enlarged, with a heavier ink outline, and settles into\n   its place, then dims back with the erase. */\n" + kf("sbp-output", [((0, OUTPUT[0]), ["transform: scale(1)", "opacity: 0.35", OUT]), (OUTPUT[0] + 0.1, ["opacity: 1"]), (OUTPUT[1], ["transform: scale(1.4)", "animation-timing-function: cubic-bezier(0.4, 0, 0.2, 1)"]), ((OUTPUT[2], CLEAR), ["transform: scale(1)", "opacity: 1"]), (C, ["transform: scale(1)", "opacity: 0.35"])]) + "\n" + kf("sbp-output-ring", [((0, OUTPUT[0]), ["opacity: 0"]), ((OUTPUT[0] + 0.15, OUTPUT[1] + 0.2), ["opacity: 1"]), ((OUTPUT[2], C), ["opacity: 0"])]))
blocks.append(f"""/* Notes, one at a time, each tied to its subject: beside Content once the sources are in, once check 1 has filled
   (the human deciding; the page holds under it), with the review read, once the reusable page has settled ({', '.join(f'{x:g}s' for x in NOTES)}). Each runs on a timeline its
   --delay starts at that moment: the leader draws, the arrowhead lands, then each line writes on in about a second.
   The .sbp-note-on-N group hides the note before its start and erases it with the frame, so its children never show
   their wrapped-round end state. */
""" + "\n".join([
    kf("sbp-lead", [(0, ["stroke-dashoffset: 1", "animation-timing-function: cubic-bezier(0.45, 0.05, 0.25, 1)"]), ((0.3, C), ["stroke-dashoffset: 0"])]),
    kf("sbp-barb", [((0, 0.3), ["opacity: 0"]), ((0.35, C), ["opacity: 1"])]),
    kf("sbp-note", [((0, 0.35), ["clip-path: inset(0 100% 0 0)"]), ((1.4, C), ["clip-path: inset(0 0 0 0)"])]),
    kf("sbp-note-2", [((0, 1.45), ["clip-path: inset(0 100% 0 0)"]), ((2.5, C), ["clip-path: inset(0 0 0 0)"])]),
] + [kf(f"sbp-note-on-{i}", [((0, t), ["opacity: 0", "animation-timing-function: step-end"]), ((t + 0.01, CLEAR), ["opacity: 1"]), (C, ["opacity: 0"])]) for i, t in enumerate(NOTES)]))
classes = ["sbp-clear", "sbp-pulse", "sbp-pulse-label", "sbp-pulse-ring", "sbp-src", "sbp-carrier", *[f"sbp-active-{i}" for i in range(4)], "sbp-gate", *[f"sbp-gate-on-{i}" for i in range(3)], "sbp-type", "sbp-type-a", "sbp-carry-a", "sbp-carry-c", "sbp-carry-r", "sbp-carry-o", "sbp-settle", "sbp-band", "sbp-scan", "sbp-stamp", "sbp-output", "sbp-output-ring", "sbp-lead", "sbp-barb", "sbp-note", "sbp-note-2", *[f"sbp-note-on-{i}" for i in range(4)]]
