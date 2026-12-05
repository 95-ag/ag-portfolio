# Note blocks and leaders for the lane cover, by the cover standard's notebook gesture (self-building-portfolio.tsx →
# leader): the tail 8px off the line's stroke edge, leaving along startDeg; the tip 8px off the text's facing edge at
# the block's mid-height; the path ending 8px before the tip, arriving along endDeg; barbs ±28°, 10px.
# Lane geometry is read from dqn-lanes.ts (frame px), mapped into the notes' 1200×750 space. Prints JSX props.
import json, math, re
src = open("src/components/project/covers/artefacts/dqn-lanes.ts").read()
def lanes(name):
    body = src.split(f"export const {name}")[1].split("=", 1)[1]
    body = body[:body.index("];") + 1]
    return json.loads(re.sub(r",\s*\]", "]", body))
K = 1200 / 1152
N = lambda p: ((p[0] - 64) * K, p[1] * K)
HALF = 2.5 * K                                   # half the lanes' 5px stroke
SIZE, PITCH, CAP, ASC, DESC = 32, 34, 19, 31, 10  # Caveat 700 at 32px (notes units)
def at_y(lane, y_notes):
    """The lane's centre at a notes-space height, by linear interpolation along its points."""
    pts = [N(p) for p in lane]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if min(y0, y1) <= y_notes <= max(y0, y1) and y1 != y0:
            return x0 + (x1 - x0) * (y_notes - y0) / (y1 - y0)
    raise ValueError(y_notes)
def leader(tail, tip, s_deg, e_deg, sl, el):
    r = math.radians
    sdx, sdy, edx, edy = math.cos(r(s_deg)), math.sin(r(s_deg)), math.cos(r(e_deg)), math.sin(r(e_deg))
    sx, sy = tail[0] + 8 * sdx, tail[1] + 8 * sdy
    ex, ey = tip[0] - 8 * edx, tip[1] - 8 * edy
    th = r(28)
    barb = lambda s: (tip[0] + 10 * (-edx * math.cos(s * th) + edy * math.sin(s * th)),
                      tip[1] + 10 * (-edx * math.sin(s * th) - edy * math.cos(s * th)))
    f = lambda p: f"{p[0]:.1f},{p[1]:.1f}"
    d = f"M {f((sx, sy))} C {f((sx + sl * sdx, sy + sl * sdy))} {f((ex - el * edx, ey - el * edy))} {f((ex, ey))}"
    return d, f"M {f(barb(1))} L {f(tip)} L {f(barb(-1))}"
G, B, R = lanes("GREEN_LANES"), lanes("BLUE_LANES"), lanes("RED_LANES")
# n: (lines, widths at 32px bold, x, first baseline, lane, its line, height on the line, side of the line, start, end, arms)
# Layout: every note below the car, the detector's bottom just above the white marking right of lane 2 (notes
# y ≈ 600) and moved right to clear lane 2, which runs right as it comes down. The agent's note sits on the sunlit
# concrete, under 4.5:1 — a declared exception (the stylesheet header dqn_surfaces.py writes).
NOTES = {
    0: (["the real lanes"], [153], 560, 478, G[2], "left", 465, 185, 222, 40, 34),
    1: (["lane detector", "90.0% acc"], [147, 116], 1020, 551, B[2], "right", 499, -25, 40, 44, 40),
    2: (["DQN agent, worse", "89.2% acc"], [201, 116], 400, 543, R[1], "right", 515, -15, 20, 44, 40),
}
out = {}
for n, (lines, w, x, base, lane, side, ly, s, e, sl, el) in NOTES.items():
    mid = (base - CAP + base + PITCH * (len(lines) - 1)) / 2
    cx = at_y(lane, ly)
    tail = (cx - HALF, ly) if side == "left" else (cx + HALF, ly)
    tip = (x + w[0] + 8, mid) if side == "left" else (x - 8, mid)
    up = (at_y(lane, ly - 5) - cx, -5)                      # the lane's direction, toward its far end
    nx, ny = (up[1], -up[0]) if side == "left" else (-up[1], up[0])   # normal on the note's side
    away = math.cos(math.radians(s)) * nx + math.sin(math.radians(s)) * ny
    assert away > 0.2 * math.hypot(nx, ny), f"note {n}: the tail runs back across its line ({away:.2f})"
    d, barb = leader(tail, tip, s, e, sl, el)
    out[n] = dict(lines=lines, widths=w, x=x, y=base, d=d, barb=barb,
                  box=[x, base - ASC, max(w), ASC + DESC + PITCH * (len(lines) - 1)])
    print(n, lines, f"x={x} y={base}", f'd="{d}"', f'barb="{barb}"', f"span={math.dist(tail, tip):.0f}")
json.dump(out, open("assets-source/covers/dqn_notes.json", "w"), indent=1)
