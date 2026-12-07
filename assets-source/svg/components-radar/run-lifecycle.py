"""
run-lifecycle.py — one collection run: the master starts and closes it, long-lived workers share out the store's queue,
a failed message is retried and one that keeps failing is set aside.
Structure only; the per-step detail (backoff timings, timeouts, the lock) is carried by the Workflow prose.
Body uses the shared diagram system (assets-source/svg/_theme.py). Run from repo root:
  .venv/bin/python3 assets-source/svg/components-radar/run-lifecycle.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _theme  # noqa: E402

STEP_H = 40
MASTER_X, MASTER_W = 0, 150
QUEUE_X, QUEUE_W, QUEUE_TOP, QUEUE_BOTTOM = 176, 40, 96, 192
WORKER_X, WORKER_W = 244, 208
RETRY_X, RETRY_W = 244, 96
DEAD_X, DEAD_W = 358, 94
ROW = {"start": 40, "discover": 96, "wait": 152, "close": 208}
WORKER_ROW = {"w1": 96, "w2": 152}
LOWER_ROW = 208
MC, QC, WC = MASTER_X + MASTER_W // 2, QUEUE_X + QUEUE_W // 2, WORKER_X + WORKER_W // 2


def box(x, y, w, label, sub):
    cx = x + w // 2
    return (
        f'  <rect class="n" x="{x}" y="{y}" width="{w}" height="{STEP_H}" rx="4"/>\n'
        f'  <text class="lbl" x="{cx}" y="{y + 17}" text-anchor="middle">{label}</text>\n'
        f'  <text class="sub" x="{cx}" y="{y + 31}" text-anchor="middle">{sub}</text>'
    )


def arrow(x1, y1, x2, y2):
    return f'  <line class="conn" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#arr)"/>'


parts = [
    f'  <text class="lbl" x="{MC}" y="12" text-anchor="middle">Master</text>',
    f'  <text class="sub" x="{MC}" y="25" text-anchor="middle">one per run</text>',
    f'  <text class="lbl" x="{QC}" y="12" text-anchor="middle">Queue</text>',
    f'  <text class="lbl" x="{WC}" y="12" text-anchor="middle">Workers</text>',
    f'  <text class="sub" x="{WC}" y="25" text-anchor="middle">always running</text>',
    box(MASTER_X, ROW["start"], MASTER_W, "Start safely", "one run per store"),
    arrow(MC, ROW["start"] + STEP_H, MC, ROW["discover"]),
    box(MASTER_X, ROW["discover"], MASTER_W, "Discover", "feeds the store's queue"),
    arrow(MC, ROW["discover"] + STEP_H, MC, ROW["wait"]),
    box(MASTER_X, ROW["wait"], MASTER_W, "Wait for drain", "three empty polls"),
    arrow(MC, ROW["wait"] + STEP_H, MC, ROW["close"]),
    box(MASTER_X, ROW["close"], MASTER_W, "Close the run", "outcome recomputed in SQL"),
    f'  <rect class="na" x="{QUEUE_X}" y="{QUEUE_TOP}" width="{QUEUE_W}" height="{QUEUE_BOTTOM - QUEUE_TOP}" rx="4"/>',
    arrow(MASTER_X + MASTER_W, 116, QUEUE_X, 116),
    arrow(QUEUE_X, 172, MASTER_X + MASTER_W, 172),
    arrow(QUEUE_X + QUEUE_W, 116, WORKER_X, 116),
    arrow(QUEUE_X + QUEUE_W, 172, WORKER_X, 172),
    box(WORKER_X, WORKER_ROW["w1"], WORKER_W, "Worker", "claims a message, processes it"),
    box(WORKER_X, WORKER_ROW["w2"], WORKER_W, "Worker", "each message to one worker"),
    arrow(262, WORKER_ROW["w2"] + STEP_H, 262, LOWER_ROW),
    box(RETRY_X, LOWER_ROW, RETRY_W, "Retry", "back to the queue"),
    f'  <polyline class="conn" points="{RETRY_X},236 {QC},236 {QC},{QUEUE_BOTTOM}" fill="none" '
    'marker-end="url(#arr)"/>',
    arrow(RETRY_X + RETRY_W, 228, DEAD_X, 228),
    box(DEAD_X, LOWER_ROW, DEAD_W, "Dead-letter", "after four tries"),
]

# --- Animated twin (DESIGN.md → Motion Principles → Diagram motion) -------------------------------------------------
# One play, told in order: the run's lock is taken; Discover fills the queue; two workers claim messages at once; one
# message fails, waits in Retry, returns to the queue and succeeds on its next claim; another keeps failing (four
# ticks, compressed) and is set aside in dead-letter; the empty queue is polled three times; the run closes. Then a
# rest. Every motion element sits in the shared body at opacity 0, so the static file draws nothing extra; only the
# twin's keyframes reveal them. Transform and opacity only. A message is a solid accent disc, a failed one a ring.

PLAY_END = 9.6  # seconds of play
REST = 5.0  # seconds still before the next play
CYCLE = PLAY_END + REST

SLOTS = [182, 170, 158, 146, 134]  # queue positions, bottom (next to be claimed) first
DISCOVER_OUT, QUEUE_IN = (MASTER_X + MASTER_W, 116), (QC, 116)
AT_WORKER = {"w1": (258, 116), "w2": (258, 172)}
CLAIM_EXIT = {"w1": (228, 116), "w2": (228, 172)}
RETRY_SPOT, DEAD_SPOT = (256, 222), (364, 222)


def emitted(t):
    """Discover → queue entry → its slot."""
    return [(t, *DISCOVER_OUT), (t + 0.25, *QUEUE_IN)]


def claimed(t, worker):
    """From its slot to the queue's edge, then into the worker."""
    return [(t + 0.3, *CLAIM_EXIT[worker]), (t + 0.55, *AT_WORKER[worker])]


# Message waypoints: (second, x, y). Each disc shows from its first waypoint to its last and fades just after.
MESSAGES = {
    "m1": emitted(1.0) + [(1.45, QC, SLOTS[0]), (2.8, QC, SLOTS[0])] + claimed(2.8, "w1"),
    "m2": emitted(1.3) + [(1.75, QC, SLOTS[1]), (2.8, QC, SLOTS[1])] + claimed(2.8, "w2"),
    "m3": emitted(1.6) + [(2.05, QC, SLOTS[2]), (2.9, QC, SLOTS[2]), (3.2, QC, SLOTS[0]), (3.9, QC, SLOTS[0])]
    + claimed(3.9, "w1"),
    "m4": emitted(1.9) + [(2.35, QC, SLOTS[3]), (2.9, QC, SLOTS[3]), (3.2, QC, SLOTS[1]), (4.0, QC, SLOTS[1]),
                          (4.2, QC, SLOTS[0]), (4.3, QC, SLOTS[0])] + claimed(4.3, "w2"),
    "m5": emitted(2.2) + [(2.65, QC, SLOTS[4]), (2.9, QC, SLOTS[4]), (3.2, QC, SLOTS[2]), (4.0, QC, SLOTS[2]),
                          (4.2, QC, SLOTS[1]), (4.4, QC, SLOTS[1]), (4.6, QC, SLOTS[0]), (5.5, QC, SLOTS[0])]
    + claimed(5.5, "w1"),
    # m2 back from Retry, queued above m5, then claimed with it and succeeds
    "m2-again": [(5.15, QC, SLOTS[1]), (5.5, QC, SLOTS[1])] + claimed(5.5, "w2"),
}
# Rings: m2's failure, out to Retry, a wait, back along the arrow into the queue; m4's, out to Retry, then dead-letter.
RINGS = {
    "fail-retry": [(3.55, *AT_WORKER["w2"]), (3.85, 262, 198), (4.05, *RETRY_SPOT), (4.6, *RETRY_SPOT),
                   (4.75, 244, 236), (4.9, QC, 236), (5.0, QC, QUEUE_BOTTOM), (5.15, QC, SLOTS[1])],
    "fail-dead": [(5.05, *AT_WORKER["w2"]), (5.35, 262, 198), (5.55, *RETRY_SPOT), (7.05, *RETRY_SPOT),
                  (7.35, DEAD_X - 4, 228), (7.6, *DEAD_SPOT), (PLAY_END - 0.2, *DEAD_SPOT)],
}
# Outline glows: (on, off) windows per box.
GLOWS = {
    "start": ((MASTER_X, ROW["start"], MASTER_W), [(0.2, 0.9)]),
    "discover": ((MASTER_X, ROW["discover"], MASTER_W), [(0.9, 2.6)]),
    "wait": ((MASTER_X, ROW["wait"], MASTER_W), [(7.75, 9.0)]),
    "close": ((MASTER_X, ROW["close"], MASTER_W), [(8.95, PLAY_END - 0.2)]),
    "w1": ((WORKER_X, WORKER_ROW["w1"], WORKER_W), [(3.3, 3.7), (4.45, 4.85), (6.05, 6.45)]),
    "w2": ((WORKER_X, WORKER_ROW["w2"], WORKER_W), [(3.3, 3.6), (4.85, 5.1), (6.05, 6.45)]),
    "retry": ((RETRY_X, LOWER_ROW, RETRY_W), [(4.05, 4.6), (5.55, 7.05)]),
    "dead": ((DEAD_X, LOWER_ROW, DEAD_W), [(7.5, PLAY_END - 0.2)]),
}
# Small marks that light one by one and stay: m4's four tries in Retry, the three empty polls in Wait for drain.
TICKS = {
    "try": ([(314, 214), (321, 214), (328, 214), (335, 214)], [5.7, 6.1, 6.5, 6.9], PLAY_END - 0.2),
    "poll": ([(128, 166), (136, 166), (144, 166)], [7.95, 8.3, 8.65], PLAY_END - 0.2),
}

FADE = 0.12


def pct(second):
    return f"{100 * second / CYCLE:.3f}%"


def keyframes(name, frames):
    """frames: (second, css) in time order. The first state holds from 0%, the last to 100%, so the seam is still."""
    times = [second for second, _ in frames]
    assert times == sorted(times) and len(set(times)) == len(times), f"{name}: times must strictly increase"
    assert times[0] > 0 and times[-1] < CYCLE, f"{name}: keyframes must sit inside the cycle"
    lines = [f"  0% {{ {frames[0][1]} }}"]
    lines += [f"  {pct(second)} {{ {css} }}" for second, css in frames]
    lines.append(f"  100% {{ {frames[-1][1]} }}")
    return f"@keyframes {name} {{\n" + "\n".join(lines) + "\n}"


def moving(points):
    """Waypoints → frames: fade in on the first, fade out after the last."""
    (t0, x0, y0), (t1, x1, y1) = points[0], points[-1]
    move = lambda x, y, o: f"transform: translate({x}px, {y}px); opacity: {o};"  # noqa: E731
    frames = [(round(t0 - FADE, 3), move(x0, y0, 0))]
    frames += [(t, move(x, y, 1)) for t, x, y in points]
    frames.append((round(t1 + FADE, 3), move(x1, y1, 0)))
    return frames


def windows(spans):
    frames = []
    for on, off in spans:
        frames += [(round(on - FADE, 3), "opacity: 0;"), (on, "opacity: 1;"), (off, "opacity: 1;"),
                   (round(off + FADE, 3), "opacity: 0;")]
    return frames


css, elements = [], []
for name, points in MESSAGES.items():
    css.append(keyframes(name, moving(points)))
    # r 3 with a 4-wide accent stroke reads as a solid accent disc in both themes
    elements.append(f'  <circle class="na {name}" cx="0" cy="0" r="3" style="stroke-width: 4" opacity="0"/>')
for name, points in RINGS.items():
    css.append(keyframes(name, moving(points)))
    elements.append(f'  <circle class="na {name}" cx="0" cy="0" r="4" style="fill: none; stroke-width: 2" '
                    'opacity="0"/>')
for name, ((x, y, w), spans) in GLOWS.items():
    glow = f"glow-{name}"
    css.append(keyframes(glow, windows(spans)))
    elements.insert(0, f'  <rect class="na {glow}" x="{x}" y="{y}" width="{w}" height="{STEP_H}" rx="4" '
                       'style="fill: none; stroke-width: 2.5" opacity="0"/>')
for name, (spots, lights, off) in TICKS.items():
    for index, ((x, y), on) in enumerate(zip(spots, lights, strict=True)):
        tick = f"{name}-{index + 1}"
        css.append(keyframes(tick, windows([(on, off)])))
        elements.append(f'  <circle class="na {tick}" cx="{x}" cy="{y}" r="1" style="stroke-width: 2.5" '
                        'opacity="0"/>')

names = [*MESSAGES, *RINGS, *(f"glow-{name}" for name in GLOWS),
         *(f"{name}-{i + 1}" for name, (spots, _, _) in TICKS.items() for i in range(len(spots)))]
css += [f".{name} {{ animation: {name} {CYCLE}s linear infinite; }}" for name in names]
MOTION_CSS = "\n".join(css)

parts += elements

_theme.build(
    out_rel="public/projects/components-radar/run-lifecycle.svg",
    title="One collection run, master and workers",
    aria_label=(
        "One collection run. The master starts safely, discovers work into the store's queue, waits until three "
        "polls find the queue empty, then closes the run with its outcome recomputed in SQL. Always-running workers "
        "share out the queue's messages, each message to one worker. A failed message goes to Retry and back to the "
        "queue; after four tries it is set aside in a dead-letter queue."
    ),
    content_bbox=(0, 0, WORKER_X + WORKER_W, 248),
    body="\n".join(parts),
    slot=1,
    motion_css=MOTION_CSS,
)
