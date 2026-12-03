"""
bake.py — bakes a screen recording into a 16:10 video per site theme, for ScreenFigure's clip box.

    .venv/bin/python assets-source/screen-clips/bake.py <config.json> [--dry-run]

Each clip becomes four files beside its `out` stem: `<out>-light.mp4`, `<out>-dark.mp4` and a WebP poster of each
render's first frame (`<out>-light.webp`, `<out>-dark.webp`). The ground, the screen's frame and its crop are in the
video, so the page only has to show it at the box's size. An upright source also gets a screen-only render, the
recording alone with no ground or frame, for the Lightbox on an upright window: `<out>-screen.mp4` and
`<out>-screen.webp`, one for both themes since the theme changes only the ground. Spec: DESIGN.md → ScreenFigure.

Config — a JSON object with one key, `clips`, a list of:
    source  a video file (path from the repo root, or absolute), or `lavfi:<filtergraph>` for an ffmpeg test source
    out     the output stem, from the repo root (ASSET_OUT_ROOT redirects it, as for every generator)
    crop    "whole" | "top" | "bottom" — the same crops as a still in ScreenFigure — or "fill": a recording that is
            already 16:10 (±1%), such as a laptop window, fills the box edge to edge with no ground or inset, a 1px
            hairline-strong line drawn at the box's edge — stronger than a screen's hairline frame, since that edge
            meets the page, not the ground. The ground and inset are for a screen that cannot fill the box.
    focus   optional, 0–100: the share of the screen's height scrolled past (cropped clips only)
    trim    optional, [start, end] in seconds of the source

Geometry is read from src/components/mdx/screen-figure-geometry.json, which the component imports too; the ground,
hairline, hairline-strong and frame radius from src/styles/theme.css. The frame is drawn as it looks in a box `frameReferenceWidth`
wide and scaled with the video. `--dry-run` lists what would be written and writes nothing.

A source is refused rather than guessed at: it must be unrotated with square pixels, and a YUV source must be tagged
bt709 or bt601 (an RGB one needs no matrix). The output keeps the source's frame rate.

x264's output bytes can depend on the machine's thread count, so to check a regeneration against the committed files,
compare decoded frames (`ffmpeg -i <file> -f framemd5 -`), not bytes.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _tokens import REPO_ROOT, THEME_CSS, token_pair, out_root  # noqa: E402

GENERATOR = "assets-source/screen-clips/bake.py"
GEOMETRY = json.loads((REPO_ROOT / "src/components/mdx/screen-figure-geometry.json").read_text(encoding="utf-8"))
# 1728×1080 keeps H.264 at level 4.0 (at most 8,192 macroblocks a frame), the ceiling of some older phone decoders,
# and is still 2.5× the 680px text column.
VIDEO_WIDTH = 1728
H264_LEVEL = "4.0"
# The screen-only render: 1920 tall is 886 wide from a 1180×2556 phone recording, 6,720 macroblocks, inside level 4.0.
SCREEN_HEIGHT = 1920
CONFIG_KEYS = {"source", "out", "crop", "focus", "trim"}
MATRICES = {"bt709": "bt709", "smpte170m": "bt601", "bt470bg": "bt601"}
# The Figure frame's border is CSS `border` (1px). The box's own corners stay CSS, on the box that clips the video.
FRAME_LINE_PX = 1
SUPERSAMPLE = 4
CROPS = ("whole", "top", "bottom", "fill")
# How far a `fill` source may sit from the box's aspect: it is scaled to the box, so anything wider would stretch it.
FILL_ASPECT_TOLERANCE = 0.01


def theme_colours() -> dict[str, dict[str, str]]:
    css = THEME_CSS.read_text(encoding="utf-8")
    ground = token_pair(css, "--surface-elevated")
    hairline = token_pair(css, "--hairline")
    strong = token_pair(css, "--hairline-strong")
    return {
        "light": {"ground": ground[0], "hairline": hairline[0], "hairline-strong": strong[0]},
        "dark": {"ground": ground[1], "hairline": hairline[1], "hairline-strong": strong[1]},
    }


def frame_radius_px() -> float:
    css = THEME_CSS.read_text(encoding="utf-8")
    match = re.search(r"^\s*--radius-md:\s*(\d+(?:\.\d+)?)px;", css, re.M)
    assert match, "--radius-md: expected a px value in theme.css"
    return float(match.group(1))


def box_size() -> tuple[int, int]:
    ratio = Fraction(GEOMETRY["box"])
    height = VIDEO_WIDTH / ratio
    assert height == int(height), f"box {GEOMETRY['box']} does not give a whole height at {VIDEO_WIDTH}px"
    return VIDEO_WIDTH, int(height)


def probe(source: str) -> dict:
    """The source's first video stream, refused if its rotation, pixel shape or colour matrix would be guessed."""
    target = ["-f", "lavfi", source[len("lavfi:"):]] if source.startswith("lavfi:") else [str(source_path(source))]
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate,sample_aspect_ratio,pix_fmt,color_space:stream_side_data", "-of", "json",
         *target],
        capture_output=True, text=True, check=True,
    )
    stream = json.loads(out.stdout)["streams"][0]
    rotation = next((d["rotation"] for d in stream.get("side_data_list", []) if "rotation" in d), 0)
    assert rotation == 0, f"{source}: rotated {rotation}°; re-encode it upright first"
    sar = stream.get("sample_aspect_ratio", "1:1")
    assert sar in ("1:1", "0:1"), f"{source}: pixels are not square (sample aspect {sar}); re-encode at 1:1 first"
    pix_fmt = stream["pix_fmt"]
    if pix_fmt.startswith(("rgb", "bgr", "gbr", "argb", "abgr")):
        matrix = None
    else:
        tag = stream.get("color_space")
        assert tag in MATRICES, f"{source}: YUV source with colour matrix {tag!r}; tag it bt709 or bt601 first"
        matrix = MATRICES[tag]
    return {
        "width": stream["width"],
        "height": stream["height"],
        "rate": stream["r_frame_rate"],
        "matrix": matrix,
    }


def source_path(source: str) -> Path:
    path = Path(source) if Path(source).is_absolute() else REPO_ROOT / source
    assert path.is_file(), f"source not found: {path}"
    return path


def input_args(source: str, trim: list[float] | None) -> list[str]:
    args: list[str] = []
    if trim:
        args += ["-ss", str(trim[0]), "-to", str(trim[1])]
    if source.startswith("lavfi:"):
        return [*args, "-f", "lavfi", "-i", source[len("lavfi:"):]]
    return [*args, "-i", str(source_path(source))]


def placement(crop: str, focus: float | None, src_w: int, src_h: int) -> tuple[int, int, int, int]:
    """The screen's rect (x, y, w, h) in the video, by the same geometry as ScreenFigure's CSS."""
    box_w, box_h = box_size()
    if crop == "fill":
        return 0, 0, box_w, box_h
    inset = GEOMETRY["inset"] / 100 * box_h
    if crop == "whole":
        h = box_h - 2 * inset
        w = h * src_w / src_h
        return round((box_w - w) / 2), round(inset), round(w), round(h)
    w = GEOMETRY["width"]["one"] / 100 * box_w
    h = w * src_h / src_w
    content_h = box_h - inset
    if focus is None:
        y = inset if crop == "top" else content_h - h
    else:
        y = inset - max(0.0, min(focus / 100 * h, h - content_h))
    return round((box_w - w) / 2), round(y), round(w), round(h)


def overlay(rect: tuple[int, int, int, int], ground: str, line_colour: str, path: Path) -> None:
    """Ground-coloured corner wedges and a ring in `line_colour`, with a transparent window over the screen."""
    box_w, box_h = box_size()
    scale = box_w / GEOMETRY["frameReferenceWidth"] * SUPERSAMPLE
    radius, line = frame_radius_px() * scale, FRAME_LINE_PX * scale
    x, y, w, h = (v * SUPERSAMPLE for v in rect)
    outer = (x, y, x + w - 1, y + h - 1)
    inner = (x + line, y + line, x + w - 1 - line, y + h - 1 - line)

    size = (box_w * SUPERSAMPLE, box_h * SUPERSAMPLE)
    rounded = Image.new("L", size, 0)
    ImageDraw.Draw(rounded).rounded_rectangle(outer, radius=radius, fill=255)
    window = Image.new("L", size, 0)
    ImageDraw.Draw(window).rounded_rectangle(inner, radius=max(0.0, radius - line), fill=255)
    square = Image.new("L", size, 0)
    ImageDraw.Draw(square).rectangle(outer, fill=255)

    wedges = Image.composite(square, Image.new("L", size, 0), Image.eval(rounded, lambda v: 255 - v))
    ring = Image.composite(rounded, Image.new("L", size, 0), Image.eval(window, lambda v: 255 - v))
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", size, ground), mask=wedges)
    layer.paste(Image.new("RGBA", size, line_colour), mask=ring)
    layer.resize((box_w, box_h), Image.Resampling.LANCZOS).save(path)


def bake(clip: dict, theme: str, colours: dict[str, str], stem: Path, work: Path) -> None:
    source, crop, trim = clip["source"], clip["crop"], clip.get("trim")
    focus = clip.get("focus")
    src = probe(source)
    rect = placement(crop, focus, src["width"], src["height"])
    box_w, box_h = box_size()
    overlay_png = work / f"{stem.name}-{theme}-overlay.png"
    line_colour = colours["hairline-strong"] if crop == "fill" else colours["hairline"]
    overlay(rect, colours["ground"], line_colour, overlay_png)

    x, y, w, h = rect
    matrix = f":in_color_matrix={src['matrix']}" if src["matrix"] else ""
    graph = (
        f"color=c={colours['ground']}:s={box_w}x{box_h}:r={src['rate']},format=gbrp[ground];"
        f"[0:v]scale={w}:{h}:flags=lanczos{matrix},format=gbrap[screen];"
        f"[ground][screen]overlay=x={x}:y={y}:shortest=1:format=gbrp[placed];"
        f"[placed][1:v]overlay=0:0:shortest=1:format=gbrp,"
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[out]"
    )
    encode([*input_args(source, trim), "-loop", "1", "-i", str(overlay_png), "-filter_complex", graph, "-map", "[out]"],
           stem.with_name(f"{stem.name}-{theme}.mp4"), work)


def is_upright(source: str) -> bool:
    src = probe(source)
    return src["height"] > src["width"]


def screen_size(src_w: int, src_h: int) -> tuple[int, int]:
    """The source scaled to SCREEN_HEIGHT tall, its width rounded to the even number H.264's 4:2:0 needs."""
    return round(src_w * SCREEN_HEIGHT / src_h / 2) * 2, SCREEN_HEIGHT


def bake_screen(clip: dict, stem: Path, work: Path) -> None:
    """The recording alone, trimmed as the box is: what the Lightbox shows on an upright window."""
    source = clip["source"]
    src = probe(source)
    w, h = screen_size(src["width"], src["height"])
    matrix = f":in_color_matrix={src['matrix']}" if src["matrix"] else ""
    graph = f"[0:v]scale={w}:{h}:flags=lanczos{matrix}:out_color_matrix=bt709:out_range=tv,format=yuv420p[out]"
    encode([*input_args(source, clip.get("trim")), "-filter_complex", graph, "-map", "[out]"],
           screen_outputs(stem)[0], work)


def encode(inputs_and_graph: list[str], mp4: Path, work: Path) -> None:
    """H.264 High at H264_LEVEL, tagged bt709, plus a WebP poster of its first frame beside it."""
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", *inputs_and_graph, "-an",
        "-c:v", "libx264", "-profile:v", "high", "-level:v", H264_LEVEL, "-crf", "16", "-preset", "slow",
        "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
        "-movflags", "+faststart", "-metadata", f"comment=Generated by {GENERATOR}", str(mp4),
    ], check=True)

    frame_png = work / f"{mp4.stem}-frame0.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-frames:v", "1",
        "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24", str(frame_png),
    ], check=True)
    exif = Image.Exif()
    exif[0x010E] = f"Generated by {GENERATOR}"  # ImageDescription
    Image.open(frame_png).save(mp4.with_suffix(".webp"), "WEBP", quality=90, exif=exif)


def screen_outputs(stem: Path) -> list[Path]:
    return [stem.with_name(f"{stem.name}-screen.{ext}") for ext in ("mp4", "webp")]


def validate(clip: dict) -> None:
    assert {"source", "out", "crop"} <= clip.keys(), f"clip needs source, out and crop: {clip}"
    assert clip.keys() <= CONFIG_KEYS, f"unknown keys {sorted(clip.keys() - CONFIG_KEYS)}: {clip}"
    assert clip["crop"] in CROPS, f"crop must be one of {CROPS}: {clip}"
    focus = clip.get("focus")
    if focus is not None:
        assert clip["crop"] in ("top", "bottom"), f"focus applies to a top or bottom crop only: {clip}"
        assert 0 <= focus <= 100, f"focus must be 0–100: {clip}"
    trim = clip.get("trim")
    if trim is not None:
        assert len(trim) == 2 and 0 <= trim[0] < trim[1], f"trim must be [start, end]: {clip}"


def validate_fill(source: str) -> None:
    """A fill source is scaled to the box, so it must already have the box's shape; an upright one never can."""
    src = probe(source)
    assert src["width"] > src["height"], f"{source}: an upright recording cannot fill the box; crop it whole, top or bottom"
    aspect, box = Fraction(src["width"], src["height"]), Fraction(GEOMETRY["box"])
    off = abs(float(aspect / box) - 1)
    assert off <= FILL_ASPECT_TOLERANCE, (
        f"{source}: {src['width']}×{src['height']} is {off:.1%} off the box's {GEOMETRY['box']}; fill needs a "
        f"16:10 recording within {FILL_ASPECT_TOLERANCE:.0%} — re-record at that shape or use the whole crop"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("config", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    clips = json.loads(args.config.read_text(encoding="utf-8"))["clips"]
    assert clips, f"{args.config}: no clips"
    for clip in clips:
        validate(clip)
        if clip["crop"] == "fill":
            validate_fill(clip["source"])
    colours = theme_colours()

    for clip in clips:
        stem = out_root() / clip["out"]
        outputs = [stem.with_name(f"{stem.name}-{t}.{ext}") for t in colours for ext in ("mp4", "webp")]
        upright = is_upright(clip["source"])
        if upright:
            outputs += screen_outputs(stem)
        if args.dry_run:
            print("\n".join(str(p) for p in outputs))
            continue
        stem.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as work:
            for theme, theme_colour in colours.items():
                bake(clip, theme, theme_colour, stem, Path(work))
            if upright:
                bake_screen(clip, stem, Path(work))
        print("\n".join(str(p) for p in outputs))


if __name__ == "__main__":
    main()
