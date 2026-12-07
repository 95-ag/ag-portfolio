"""
dqn_road.py — the road and the lane paths for the dqn-lane-localization artefact cover.

The road is TuSimple test frame `clips/0530/1492626153155598528_0/20.jpg`, copied byte for byte (`--fetch` downloads it
from the dataset's Hugging Face mirror); thesis Fig 5.5e (`full-road-reconstruction.png`) is that frame with lanes drawn
over it, which the frame check below proves. Three lane sets are drawn over it as SVG, each in its thesis colour:
  - green, the ground truth: TuSimple's own label for the frame (`test_label.json`), held below as data;
  - blue, the detector's lanes, and red, the agent's localized lanes: these exist only in the thesis's figures, so they
    are traced off Fig 5.7 (a)–(d) — the Point Localizer with the pretrained ResNet-50 and no history, the 0.892 model
    the page names as its best. Each of those four panels is one lane's square box of this frame resized to 224×224
    (`dqn-fig5-7/lane<i>.png`, extracted from the thesis PDF). The boxes were found by a search of the frame; the check
    re-reads the frame through each box and requires the panel's photo to match it and the panel's green, traced the
    same way as blue and red, to land on the label.

  python assets-source/covers/dqn_road.py --fetch          # downloads the frame to public/ (once)
  python assets-source/covers/dqn_road.py                  # checks everything and writes dqn-lanes.ts
  python assets-source/covers/dqn_road.py --dry-run        # prints the checks, writes nothing
  python assets-source/covers/dqn_road.py --out-dir DIR    # writes dqn-lanes.ts into DIR instead (scratch regenerate)
  python assets-source/covers/dqn_road.py --trace PNG      # also writes the three lane sets over the frame
  python assets-source/covers/dqn_road.py --shift 8        # negative control: moves every box 8px, which must fail

numpy + Pillow only. Coordinates are the frame's own pixels (1280×720); lanes are TuSimple's lane 0–3, far end first.
"""

import argparse
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
FIGURE = ROOT / "public/projects/dqn-lane-localization/full-road-reconstruction.png"
FRAME = ROOT / "public/projects/dqn-lane-localization/road.jpg"
PANELS = Path(__file__).resolve().parent / "dqn-fig5-7"
FRAME_URL = ("https://huggingface.co/datasets/dotblue/TuSimple/resolve/main/"
             "clips/0530/1492626153155598528_0/20.jpg")
OUT_TS = ROOT / "src/components/project/covers/artefacts/dqn-lanes.ts"

# TuSimple test_label.json, raw_file clips/0530/1492626153155598528_0/20.jpg — x per h_sample, -2 where the lane is absent.
H_SAMPLES = list(range(160, 720, 10))
LABEL_LANES = [
    [-2, -2, -2, -2, 639, 628, 618, 607, 590, 570, 550, 526, 496, 466, 435, 403, 368, 333, 298, 262, 227, 192, 157, 122,
     87, 51, 16] + [-2] * 29,
    [-2, -2, -2, 669, 666, 663, 660, 654, 647, 640, 632, 620, 608, 596, 584, 570, 555, 541, 527, 513, 499, 484, 470, 456,
     442, 428, 413, 399, 385, 371, 357, 342, 328, 314, 300, 285, 271, 257, 243, 229, 214, 200, 186, 172, 158, 143, 129,
     115, 101, 87, 72, 58, 44, 30, 15, -2],
    [-2, -2, -2, -2, 692, 692, 692, 692, 695, 699, 703, 707, 717, 727, 737, 747, 757, 768, 778, 788, 798, 808, 819, 829,
     839, 849, 860, 870, 880, 890, 900, 911, 921, 931, 941, 951, 962, 972, 982, 992, 1002, 1013, 1023, 1033, 1043, 1053,
     1064, 1074, 1084, 1094, 1104, 1115, 1125, 1135, 1145, 1155],
    [-2, -2, -2, -2, 755, 744, 739, 742, 752, 764, 777, 802, 831, 860, 889, 918, 948, 977, 1006, 1035, 1064, 1093, 1122,
     1151, 1180, 1209, 1238, 1267] + [-2] * 28,
]

# Fig 5.7 panel i is the frame inside BOX[i] = (x0, y0, width, height), resized to PANEL×PANEL.
PANEL = 224
BOX = [(16.0, 97.0, 623.0, 623.0), (15.25, 66.25, 653.5, 653.5), (692.0, 200.0, 510.0, 510.0),
       (738.75, 192.0, 528.5, 528.0)]

INK = {"red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255)}
THRESHOLD = 130          # Fig 5.5e: RGB distance to the pure data colour; catches the anti-aliased edge, not the road
PANEL_THRESHOLD = 110    # the same on the 224px panels, whose lines are thinner
SIMPLIFY = 2.0           # px tolerance of the polyline simplification (a panel pixel is 2.3–2.9 frame px)
MIN_MATCH = 0.99         # normalised cross-correlation of a panel's photo with the frame through its box
MAX_LABEL_OFF = 4.0      # px: the median distance from a panel's traced green to the label, per lane
MAX_DEVIATION = 3.0      # px: a simplified trace off the line centres it was simplified from
MAX_FRAME_DIFF = 2.0     # mean RGB levels between frame and figure away from the lines (JPEG vs PNG is ~1)


def colour_mask(img, rgb, threshold):
    return np.sqrt(((img - np.array(rgb, float)) ** 2).sum(-1)) < threshold


def dilate(mask, r):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy * dy + dx * dx <= r * r:
                out |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return out


def simplify(pts, tol):
    """Douglas–Peucker."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    norm = np.hypot(*ab) or 1.0
    d = np.abs(ab[0] * (pts[:, 1] - a[1]) - ab[1] * (pts[:, 0] - a[0])) / norm
    i = int(d.argmax())
    if d[i] <= tol:
        return np.array([a, b])
    return np.vstack([simplify(pts[: i + 1], tol)[:-1], simplify(pts[i:], tol)])


# --- the panels ----------------------------------------------------------------------------------------------------


def panel_match(frame_grey, panel, box):
    """How well the panel's photo, away from its lines, matches the frame resized through the box (NCC)."""
    x0, y0, w, h = box
    lines = dilate(np.logical_or.reduce([colour_mask(panel, c, PANEL_THRESHOLD) for c in INK.values()]), 3)
    seen = np.asarray(frame_grey.resize((PANEL, PANEL), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h)), float)
    grey = np.asarray(Image.fromarray(panel.astype(np.uint8)).convert("L"), float)
    a, b = seen[~lines], grey[~lines]
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def centre_line(mask, by_col, hidden_under):
    """The line's centre on each scan line (a column for a shallow lane, a row for a steep one), in panel pixels.

    Each scan line takes the middle of its longest run. Where the line is missing between two visible stretches it was
    drawn over by a later line, so the gap is filled straight across — but only where the filled point lies on a line
    drawn after it (`hidden_under`); elsewhere a gap stays a gap."""
    lines = mask.T if by_col else mask
    found = {}
    for k, line in enumerate(lines):
        idx = np.nonzero(line)[0]
        if len(idx):
            runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
            run = max(runs, key=len)
            found[k] = (run[0] + run[-1]) / 2 + 0.5
    keys = np.array(sorted(found))
    filled = np.interp(np.arange(keys.min(), keys.max() + 1), keys, [found[k] for k in keys])
    pts = []
    for k, v in zip(range(keys.min(), keys.max() + 1), filled):
        u, w = (k + 0.5, v) if by_col else (v, k + 0.5)
        if k in found or (hidden_under is not None and hidden_under[min(int(w), PANEL - 1), min(int(u), PANEL - 1)]):
            pts.append((u, w))
    return np.array(pts)


def panel_lanes(panel, box):
    """Blue, red and green of one panel in frame pixels, far end first. Drawn blue, then green, then red on top."""
    x0, y0, w, h = box
    masks = {name: colour_mask(panel, rgb, PANEL_THRESHOLD) for name, rgb in INK.items()}
    ys, xs = np.nonzero(masks["green"])
    by_col = (xs.max() - xs.min()) > (ys.max() - ys.min())
    above = {"blue": masks["green"] | masks["red"], "green": masks["red"], "red": None}
    out = {}
    for name in INK:
        pts = centre_line(masks[name], by_col, above[name])
        pts = np.column_stack([x0 + pts[:, 0] * w / PANEL, y0 + pts[:, 1] * h / PANEL])
        out[name] = pts[np.argsort(pts[:, 1])]
    return out


def label_lines():
    return [np.array([(x, y) for x, y in zip(lane, H_SAMPLES) if x >= 0], float) for lane in LABEL_LANES]


def off_label(traced, label):
    """Median horizontal distance from the label's points to the traced line, over the rows both cover."""
    tx = np.interp(label[:, 1], traced[:, 1], traced[:, 0], left=np.nan, right=np.nan)
    return float(np.nanmedian(np.abs(tx - label[:, 0])))


def max_off(line, pts):
    """Largest distance from a centre point to the simplified polyline."""
    best = np.full(len(pts), np.inf)
    for a, b in zip(line[:-1], line[1:]):
        ab = b - a
        t = np.clip(((pts - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        best = np.minimum(best, np.hypot(*(pts - (a + t[:, None] * ab)).T))
    return float(best.max())


# --- outputs -------------------------------------------------------------------------------------------------------


def ts_module(sets):
    def fmt(line):
        return "[" + ", ".join(f"[{x:g}, {y:g}]" for x, y in line) + "]"

    out = (
        "// GENERATED by assets-source/covers/dqn_road.py — do not edit by hand; re-run the generator.\n"
        "// Lane paths over road.jpg (TuSimple test clips/0530/1492626153155598528_0/20.jpg) in its own pixels (1280×720),\n"
        "// TuSimple's lanes 0–3 in order, far end first. Green: TuSimple's ground-truth label. Blue: the detector's lanes.\n"
        "// Red: the agent's localized lanes (ResNet-50, no history). Blue and red are traced off thesis Fig 5.7 (a)–(d).\n\n"
        "export const ROAD_SIZE: [number, number] = [1280, 720];\n\n"
    )
    for name, lines in sets:
        out += f"export const {name}_LANES: [number, number][][] = [\n" + "".join(f"  {fmt(l)},\n" for l in lines) + "];\n\n"
    return out.rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir")
    ap.add_argument("--trace")
    ap.add_argument("--shift", type=float, default=0.0)
    args = ap.parse_args()

    if args.fetch:
        urllib.request.urlretrieve(FRAME_URL, FRAME)
        print(f"fetched {FRAME_URL} → {FRAME.relative_to(ROOT)}")
    if not FRAME.exists():
        sys.exit(f"{FRAME.relative_to(ROOT)} missing: run with --fetch")

    figure = np.asarray(Image.open(FIGURE).convert("RGB")).astype(float)
    frame = np.asarray(Image.open(FRAME).convert("RGB")).astype(float)
    assert figure.shape == frame.shape == (720, 1280, 3), (figure.shape, frame.shape)
    failed = False

    drawn = colour_mask(figure, INK["red"], THRESHOLD) | colour_mask(figure, INK["green"], THRESHOLD)
    away = ~dilate(drawn, 12)
    diff = float(np.abs(frame - figure).mean(-1)[away].mean())
    print(f"frame vs Fig 5.5e away from its lines: mean {diff:.2f} RGB levels (bound {MAX_FRAME_DIFF})")
    failed |= diff > MAX_FRAME_DIFF

    grey = Image.open(FRAME).convert("L")
    green = label_lines()
    blue, red = [], []
    for i, box in enumerate(BOX):
        box = (box[0] + args.shift, box[1] + args.shift, box[2], box[3])
        panel = np.asarray(Image.open(PANELS / f"lane{i}.png").convert("RGB")).astype(float)
        assert panel.shape == (PANEL, PANEL, 3), panel.shape
        match = panel_match(grey, panel, box)
        traced = panel_lanes(panel, box)
        off = off_label(traced["green"], green[i])
        simple = {k: simplify(traced[k], SIMPLIFY) for k in ("blue", "red")}
        dev = max(max_off(simple[k], traced[k]) for k in simple)
        blue.append(simple["blue"])
        red.append(simple["red"])
        print(f"lane {i}: panel vs frame {match:.4f} (min {MIN_MATCH}); panel green off the label {off:.2f}px "
              f"(max {MAX_LABEL_OFF}); vertices blue {len(simple['blue'])}, red {len(simple['red'])}; "
              f"max deviation {dev:.2f}px (max {MAX_DEVIATION})")
        failed |= match < MIN_MATCH or off > MAX_LABEL_OFF or dev > MAX_DEVIATION
    if failed:
        sys.exit("FAIL: see the bounds above")

    if args.trace:
        over = Image.open(FRAME).convert("RGB")
        draw = ImageDraw.Draw(over)
        for lines, ink in ((green, INK["green"]), (blue, INK["blue"]), (red, INK["red"])):
            for line in lines:
                draw.line([tuple(p) for p in line], fill=ink, width=2)
        Path(args.trace).parent.mkdir(parents=True, exist_ok=True)
        over.save(args.trace)
        print(f"trace → {args.trace}")

    if args.dry_run:
        print("dry run: nothing written")
        return
    out_ts = Path(args.out_dir) / OUT_TS.name if args.out_dir else OUT_TS
    out_ts.parent.mkdir(parents=True, exist_ok=True)
    # Formatted through stdin so a scratch --out-dir (outside biome's includes) gets the same bytes as the real path.
    module = ts_module((("GREEN", green), ("BLUE", blue), ("RED", red)))
    fmt = subprocess.run(["npx", "biome", "format", f"--stdin-file-path={OUT_TS.relative_to(ROOT)}"], cwd=ROOT,
                         input=module, capture_output=True, text=True, check=True)
    out_ts.write_text(fmt.stdout)
    print(f"wrote {out_ts}")


if __name__ == "__main__":
    main()
