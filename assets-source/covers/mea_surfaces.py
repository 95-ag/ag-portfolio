# Writes the MEA cover stylesheet: one timeline per surface — the hero's, and a 7s cut for every
# other surface (Home spotlight, Work card, post rail). Beats run one at a time, each starting once the one before it
# has finished; a note writes after its beat. Every timed element has its own keyframes per surface (mea-* hero,
# meac-* cut), so nothing in the component carries a timing.
#   python assets-source/covers/mea_surfaces.py   → src/components/project/covers/model-extraction-attacks.css
import json, math, os

OUT = "animation-timing-function: cubic-bezier(0.2, 0.7, 0.2, 1)"
EASE = "animation-timing-function: cubic-bezier(0.45, 0.05, 0.25, 1)"
PICKS, QUERIES, ANSWERS, FEEDS, BARS = 6, 12, 6, 3, 3
CELLS, MATCH_GROUPS = 10, ((0, 1, 2), (3, 4, 5), (6, 7))   # the victim's ten answers; the surrogate matches 3, 6, then 8 after its passes
VLAYERS, SLAYERS, PASSES = 4, 3, 3   # the victim network 4→6→6→3, the surrogate 3→3→2; the surrogate trains in three passes
S_EDGE = (0.15, 0.6)                 # the surrogate links: faint before training, full (the complete frame) after
V_EDGE = 0.35


def timeline(prefix, *, breath, pick_step, pop, W, q_step, q_jit, q_run, a_step, a_jit, a_run, grow, f_step, f_jit,
             f_run, v_step, s_step, s_gap, c_pop, m_step, m_pop, g_run,
             gap, hold=None, clear=None, cycle=None, erase=None, s_edge0=S_EDGE[0], dot_scale=1, text_at=0.35):
    t = {}
    picks = [round(breath + i * pick_step, 3) for i in range(PICKS)]
    at = picks[-1] + pop + gap
    notes = [at]; at += (text_at + 2.15) * W + gap   # two lines
    q = [round(at + i * q_step + q_jit * math.sin(i * 2.7), 3) for i in range(QUERIES)]
    assert all(b > a for a, b in zip(q, q[1:])), q
    at = q[-1] + q_run + gap
    notes.append(at); at += (text_at + 1.05) * W + gap   # one line
    v = round(at, 3)                        # a signal passes through the victim, layer by layer
    vspan = 2 * VLAYERS * v_step
    cells = [round(v + i * (vspan - c_pop) / (CELLS - 1), 3) for i in range(CELLS)]   # the victim's answers outline under it, over its pass
    at = v + vspan + gap
    a = [round(at + i * a_step + a_jit * math.sin(i * 1.9), 3) for i in range(ANSWERS)]
    assert all(b > x for x, b in zip(a, a[1:])), a
    at = a[-1] + a_run + gap
    bars = [round(at + i * grow, 3) for i in range(BARS)]   # once every answer is in, the bars fill one after another
    at = bars[-1] + grow + gap
    # Once the labels have formed, the answer track glides from under the victim to under the surrogate, passing under
    # them without stopping (the agreement is measured on held-out inputs, not on the labels); only then are the labels
    # carried in, so one thing moves at a time.
    glide = [round(at, 3), round(at + g_run, 3)]
    at += g_run + gap
    f = [round(at + i * f_step + f_jit * math.sin(i * 2.1), 3) for i in range(FEEDS)]   # the labels carried to the surrogate
    at = f[-1] + f_run + gap
    span = 2 * SLAYERS * s_step               # one training pass, inputs to outputs
    # After each pass, more of the victim's answers match: those matches fill in the gap before the next pass.
    assert s_gap >= (len(MATCH_GROUPS[0]) - 1) * m_step + m_pop, (prefix, s_gap)
    passes = [round(at + i * (span + s_gap), 3) for i in range(PASSES)]
    matches = [round(p + span + k * m_step, 3) for p, group in zip(passes, MATCH_GROUPS) for k in range(len(group))]
    at = matches[-1] + m_pop + gap
    notes.append(at); at += (text_at + 1.05) * W
    last = at
    if clear is None:
        cycle = round(last + hold + erase, 1); clear = round(cycle - erase, 2)
    # Hold the finished frame ~2s on the hero and ~1s on the cut.
    assert clear - last >= (1.95 if prefix == "mea" else 0.95), (prefix, last, clear)
    return dict(C=cycle, CLEAR=clear, W=W, s_edge0=s_edge0, dot_scale=dot_scale, text_at=text_at, picks=picks, pop=pop, q=q, q_run=q_run, a=a, a_run=a_run, f=f, f_run=f_run, bars=bars,
                grow=grow, v=v, v_step=v_step, cells=cells, c_pop=c_pop, glide=glide, passes=passes, s_step=s_step, matches=matches, m_pop=m_pop,
                notes=[round(n, 3) for n in notes],
                last_note_done=round(last, 3))


def css(prefix, T):
    C, CLEAR = T["C"], T["CLEAR"]
    P = lambda t: "100%" if t >= C else (f"{t / C * 100:.3f}".rstrip("0").rstrip(".") + "%")

    def kf(name, stops):
        out = [f"@keyframes {prefix}-{name} {{"]
        for times, decls in stops:
            sel = ", ".join(P(x) for x in (times if isinstance(times, tuple) else (times,)))
            out.append(f"  {sel} {{\n" + "".join(f"    {d};\n" for d in decls) + "  }")
        return "\n".join(out + ["}"])

    def popin(name, at, dur, scale):
        return kf(name, [((0, at), ["opacity: 0", f"transform: scale({scale})"]), (at + 0.01, ["opacity: 1", OUT]),
                         ((at + dur, CLEAR), ["opacity: 1", "transform: scale(1)"]), (C, ["opacity: 0", "transform: scale(1)"])])

    sc = "" if T["dot_scale"] == 1 else f" scale({T['dot_scale']})"

    def travel(name, at, dur):
        return kf(name, [((0, at), ["opacity: 0", f"transform: translate(0, 0){sc}"]), (at + 0.04, ["opacity: 1"]),
                         (at + dur, ["opacity: 1", f"transform: translate(var(--dx), var(--dy)){sc}"]),
                         ((at + dur + 0.01, C), ["opacity: 0", f"transform: translate(var(--dx), var(--dy)){sc}"])])

    W, b = T["W"], []
    b.append(f"/* The ranking picks its six queries out of the pool, in rank order, each snapping in. */\n"
             + "\n".join(popin(f"pick-{i}", x, T["pop"], 1.6) for i, x in enumerate(T["picks"])))
    b.append("/* The queries leave the picked dots for the victim at an irregular, machine rate and vanish into the box. */\n"
             + "\n".join(travel(f"q-{i}", x, T["q_run"]) for i, x in enumerate(T["q"])))
    b.append("/* The answers come back out of it; once all are in, the label bars fill from the left, one after another. */\n"
             + "\n".join(travel(f"a-{i}", x, T["a_run"]) for i, x in enumerate(T["a"])) + "\n"
             + "\n".join(kf(f"bar-{i}", [((0, x), ["opacity: var(--o)", "transform: scaleX(0)", OUT]),
                                          ((x + T["grow"], CLEAR), ["opacity: var(--o)", "transform: scaleX(1)"]),
                                          (C, ["opacity: 0", "transform: scaleX(1)"])]) for i, x in enumerate(T["bars"])))
    b.append("/* The labels are carried into the surrogate. */\n" + "\n".join(travel(f"f-{i}", x, T["f_run"]) for i, x in enumerate(T["f"])))
    def pulse(name, starts, d):
        # A neuron the signal reaches swells and settles; it never leaves the frame.
        stops = [(0, ["transform: scale(1)"])]
        for x in starts:
            stops += [(x, ["transform: scale(1)", OUT]), (x + 0.4 * d, ["transform: scale(1.5)", EASE]), (x + d, ["transform: scale(1)"])]
        return kf(name, stops + [(C, ["transform: scale(1)"])])

    def links(name, flashes, rest, end):
        # Links the signal crosses brighten, then rest at the level they reach (a surrogate pass strengthens them).
        stops, level = [(0, [f"opacity: {rest[0]}"])], rest[0]
        for (x, d), after in zip(flashes, rest[1:]):
            stops += [(x, [f"opacity: {level}", OUT]), (x + 0.4 * d, ["opacity: 1", EASE]), (x + d, [f"opacity: {after}"])]
            level = after
        if end is not None:
            stops += [(CLEAR, [f"opacity: {level}"]), (C, [f"opacity: {end}"])]
        return kf(name, stops + ([] if end is not None else [(C, [f"opacity: {level}"])]))

    v, vs = T["v"], T["v_step"]
    b.append("/* A signal passes through the victim, layer by layer: each layer's neurons swell, then the links leaving it light. */\n"
             + "\n".join(pulse(f"v-n{k}", [v + 2 * k * vs], 2 * vs) for k in range(VLAYERS)) + "\n"
             + "\n".join(links(f"v-e{k}", [(v + (2 * k + 1) * vs, 2 * vs)], [V_EDGE, V_EDGE], None) for k in range(VLAYERS - 1)))
    ss = T["s_step"]
    e0 = T["s_edge0"]
    lv = [round(e0 + (S_EDGE[1] - e0) * i / PASSES, 3) for i in range(PASSES + 1)]
    b.append(f"/* The surrogate trains in {PASSES} passes: the signal runs through it layer by layer, and its links rest a step stronger after\n"
             f"   each ({' → '.join(map(str, lv))}); they fade back with the erase. */\n"
             + "\n".join(pulse(f"s-n{k}", [p + 2 * k * ss for p in T["passes"]], 2 * ss) for k in range(SLAYERS)) + "\n"
             + "\n".join(links(f"s-e{k}", [(p + (2 * k + 1) * ss, 2 * ss) for p in T["passes"]], lv, e0) for k in range(SLAYERS - 1)))
    c0 = T["cells"][0]
    b.append("/* The victim's ten answers outline under it, one at a time, over its pass; the track is named as the first lands. */\n"
             + kf("tracklabel", [((0, c0), ["opacity: 0"]), ((c0 + T["c_pop"], CLEAR), ["opacity: 0.6"]), (C, ["opacity: 0"])]) + "\n"
             + "\n".join(popin(f"cell-{i}", x, T["c_pop"], 1.3) for i, x in enumerate(T["cells"])))
    g0, g1 = T["glide"]
    b.append("/* The track glides from under the victim to under the surrogate as the labels form and are carried in. */\n"
             + kf("track", [((0, g0), ["transform: translate(var(--dx), var(--dy))", EASE]), ((g1, C), ["transform: translate(0, 0)"])]))
    b.append("/* After each training pass, more of the victim's answers match: 3, then 6, then 8 of 10. */\n"
             + "\n".join(popin(f"match-{i}", x, T["m_pop"], 1.3) for i, x in enumerate(T["matches"])))
    notes, ta = [], T["text_at"]
    for n, x in enumerate(T["notes"]):
        notes += [kf(f"note-on-{n}", [((0, x), ["opacity: 0", "animation-timing-function: step-end"]), ((x + 0.01, CLEAR), ["opacity: 1"]), (C, ["opacity: 0"])]),
                  kf(f"n{n}-lead", [((0, x), ["stroke-dashoffset: 1", EASE]), ((x + 0.3 * W, C), ["stroke-dashoffset: 0"])]),
                  kf(f"n{n}-barb", [((0, x + 0.3 * W), ["opacity: 0"]), ((x + 0.35 * W, C), ["opacity: 1"])]),
                  kf(f"n{n}-l1", [((0, x + ta * W), ["clip-path: inset(0 100% 0 0)"]), ((x + (ta + 1.05) * W, C), ["clip-path: inset(0 0 0 0)"])])]
        if n == 0:
            notes.append(kf(f"n{n}-l2", [((0, x + (ta + 1.1) * W), ["clip-path: inset(0 100% 0 0)"]), ((x + (ta + 2.15) * W, C), ["clip-path: inset(0 0 0 0)"])]))
    b.append(f"/* Notes, one at a time, each once its beat is done ({', '.join(f'{x:g}s' for x in T['notes'])}): the leader draws, the\n"
             "   arrowhead lands, then each line writes on. The note-on group hides it before then and erases it with the frame. */\n" + "\n".join(notes))
    return "\n\n".join(b)


CLASSES = ([f"pick-{i}" for i in range(PICKS)] + [f"q-{i}" for i in range(QUERIES)] + [f"a-{i}" for i in range(ANSWERS)] + [f"f-{i}" for i in range(FEEDS)]
           + [f"bar-{i}" for i in range(BARS)] + [f"v-n{k}" for k in range(VLAYERS)] + [f"v-e{k}" for k in range(VLAYERS - 1)]
           + [f"s-n{k}" for k in range(SLAYERS)] + [f"s-e{k}" for k in range(SLAYERS - 1)] + ["track", "tracklabel"]
           + [f"cell-{i}" for i in range(CELLS)] + [f"match-{i}" for g in MATCH_GROUPS for i in g] + [f"note-on-{n}" for n in range(3)]
           + [f"n{n}-{k}" for n in range(3) for k in ("lead", "barb", "l1")] + ["n0-l2"])

# Hero: slower, deliberate picks; faster notes whose text starts as the
# leader lands; larger travelling dots; a slower victim pass; longer training passes from fainter links, with the
# matches filling between them; tighter gaps; a 2s hold, 0.75s erase.
H = timeline("mea", breath=0.3, pick_step=0.17, pop=0.3, W=0.45, q_step=0.1, q_jit=0.04, q_run=0.3,
             a_step=0.115, a_jit=0.035, a_run=0.3, grow=0.2, f_step=0.13, f_jit=0.035, f_run=0.28, v_step=0.14, s_step=0.1, s_gap=0.35,
             c_pop=0.2, m_step=0.06, m_pop=0.22, g_run=0.7, gap=0.05,
             hold=2.0, erase=0.75, s_edge0=0.08, dot_scale=1.6, text_at=0.2)
# The cut: the same beats at about half the pace, notes and gaps tightened to buy a ≥1s hold; on
# Home the turn starts at 6.63s, as the erase begins (6.65s).
# Picks twice as far apart, so the choice of queries reads; the glide on its own beat;
# notes start as their leader lands and the matches fill faster, to keep the ~1s hold.
K = timeline("meac", breath=0.05, pick_step=0.09, pop=0.14, W=0.3, q_step=0.04, q_jit=0.018, q_run=0.17,
             a_step=0.05, a_jit=0.015, a_run=0.17, grow=0.1, f_step=0.06, f_jit=0.015, f_run=0.15, v_step=0.045, s_step=0.04, s_gap=0.12,
             c_pop=0.1, m_step=0.02, m_pop=0.08, g_run=0.3, gap=0.03,
             clear=6.65, cycle=7.0, text_at=0.2)
assert 12 <= H["C"] <= 15, H["C"]
for T in (H, K):   # DESIGN.md → Hero Cover: the clear takes the last 5–15% of the cycle
    assert 0.05 <= round((T["C"] - T["CLEAR"]) / T["C"], 4) <= 0.15, (T["C"], T["CLEAR"])

PLAY = ['.cover[data-playing="true"]', '[data-cover-active="true"] .cover', "[data-cover-host]:is(:hover, :focus-within) .cover"]
play = lambda extra="": ":is(" + ", ".join(s + extra for s in PLAY) + ")"
names = lambda prefix, classes: "".join(f"    & .mea-{c} {{\n      animation-name: {prefix}-{c};\n    }}\n" for c in classes)
head = f"""/* The extraction cover's cycle (DESIGN.md → Hero Cover → Motion). Generated by assets-source/covers/mea_surfaces.py (do not edit by hand) from
   one set of beats run on two timelines: the hero's {H['C']:g}s, and a {K['C']:g}s cut for every other surface (Home
   spotlight, Work card, post rail). Busy and machine-like, one beat at a time: the ranking picks its queries, they
   leave the picked dots for the victim, a signal passes through it as its ten answers outline underneath, the answers
   come back and the label bars fill, the labels are carried into the surrogate as the answer track glides under it,
   and it trains in three passes, more of the victim's answers matching after each (3, 6, then 8 of 10); each note
   writes once its beat is done. The complete frame holds,
   then everything built erases. Each timed element has its own keyframes per surface, so the component carries no
   timing. Declared exceptions to the duration scale: the cycles, their erases ({H['C'] - H['CLEAR']:.2g}s and
   {K['C'] - K['CLEAR']:.2g}s) and the beat timings below. */

.mea {{
  --mea-cycle: {H['C']:g}s;
}}
.cover:not([data-variant="hero"]) .mea {{
  --mea-cycle: {K['C']:g}s;
}}
/* Motion only: the query and answer dots are not part of the complete frame. */
.mea .mea-dot {{
  opacity: 0;
}}

/* Play state as cover.css → Play defines it. */
@media (prefers-reduced-motion: no-preference) {{
  {play()} .mea {{
    & :is({', '.join('.mea-' + c for c in CLASSES)}) {{
      animation-duration: var(--mea-cycle);
      animation-iteration-count: infinite;
      animation-fill-mode: both;
      animation-timing-function: linear;
    }}
    & :is(.mea-dot, {', '.join(f'.mea-pick-{i}' for i in range(PICKS))}, {', '.join(f'.mea-cell-{i}' for i in range(CELLS))}, {', '.join(f'.mea-match-{i}' for g in MATCH_GROUPS for i in g)}, {', '.join([f".mea-v-n{k}" for k in range(VLAYERS)] + [f".mea-s-n{k}" for k in range(SLAYERS)])}) {{
      transform-box: fill-box;
      transform-origin: center;
    }}
    & :is(.mea-bar-0, .mea-bar-1, .mea-bar-2) {{
      transform-box: fill-box;
      transform-origin: left center;
    }}
    & :is(.mea-n0-lead, .mea-n1-lead, .mea-n2-lead) {{
      stroke-dasharray: 1;
    }}
{names("mea", CLASSES)}  }}
  {play(':not([data-variant="hero"])')} .mea {{
{names("meac", CLASSES)}  }}
}}
"""
out = head + "\n/* ── The hero's keyframes ── */\n\n" + css("mea", H) + "\n\n/* ── The cut's keyframes ── */\n\n" + css("meac", K) + "\n"
CSS_PATH = "src/components/project/covers/model-extraction-attacks.css"
open(CSS_PATH, "w").write(out)
# Leave it in the project's own format, so the committed file is exactly what a regenerate produces.
import subprocess
subprocess.run(["npx", "biome", "format", "--write", CSS_PATH], check=True, capture_output=True)
summary = {k: {f: v for f, v in T.items() if f in ("C", "CLEAR", "notes", "last_note_done", "picks", "v", "glide", "passes", "matches")} | {"q": [T["q"][0], T["q"][-1]], "a": [T["a"][0], T["a"][-1]], "bars": T["bars"], "f": T["f"]} for k, T in (("hero", H), ("cut", K))}
os.makedirs("tmp/hero-covers", exist_ok=True)  # the cover checks under tmp/ (gitignored) read the timeline
json.dump({"hero": H, "cut": K}, open("tmp/hero-covers/mea-timeline.json", "w"), indent=1)
print(json.dumps(summary))
