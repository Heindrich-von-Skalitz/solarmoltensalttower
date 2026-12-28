"""Original procedural artwork for the Solar Molten Salt Power Tower mod.

All geometry is drawn from scratch with Pillow and NumPy.  No third-party
artwork, game textures, or reference assets are used.  Run from any directory:

    python Source/Art/generate_art.py
"""

from __future__ import annotations

import math
import random
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[2]
FINAL = 1664
SS = 2
SIZE = FINAL * SS
TILE = 1664 / 13
U = TILE * SS
TEMP = ROOT / "Source" / "Art" / "_render"

OUTLINE = (14, 24, 33, 255)
SHADOW = (7, 18, 27, 255)

random.seed(1707)
rng = np.random.default_rng(1707)


def px(x: float) -> int:
    return int(round(x * U))


def pt(x: float, y: float) -> tuple[float, float]:
    return (x * U, y * U)


def box_px(box: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    return tuple(v * U for v in box)  # type: ignore[return-value]


def rgb(color: tuple[int, int, int], alpha: int = 255) -> tuple[int, int, int, int]:
    return (color[0], color[1], color[2], alpha)


def new_layer() -> Image.Image:
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def apply_mask(img: Image.Image, mask: Image.Image, color: tuple[int, int, int, int]) -> None:
    layer = Image.new("RGBA", img.size, color)
    a = ImageChops.multiply(layer.getchannel("A"), mask)
    layer.putalpha(a)
    img.alpha_composite(layer)


def gradient_array(c1: tuple[int, int, int], c2: tuple[int, int, int], direction: str) -> np.ndarray:
    n = 192
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1)
    if direction == "v":
        t = yy
    elif direction == "h":
        t = xx
    elif direction == "diag2":
        t = (xx + (1.0 - yy)) * 0.5
    else:
        t = (xx + yy) * 0.5
    a = np.array(c1, dtype=np.float32)[None, None, :]
    b = np.array(c2, dtype=np.float32)[None, None, :]
    arr = a + (b - a) * t[:, :, None]
    return np.clip(arr, 0, 255).astype(np.uint8)


def gradient(fill1: tuple[int, int, int], fill2: tuple[int, int, int], direction: str = "diag") -> Image.Image:
    arr = gradient_array(fill1, fill2, direction)
    return Image.fromarray(arr, "RGB").resize((SIZE, SIZE), Image.Resampling.BILINEAR).convert("RGBA")


GRADIENT_CACHE: dict[tuple[tuple[int, int, int], tuple[int, int, int], str], Image.Image] = {}


def fill_mask(img: Image.Image, mask: Image.Image, color: tuple[int, int, int, int]) -> None:
    apply_mask(img, mask, color)


def fill_gradient(
    img: Image.Image,
    mask: Image.Image,
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    direction: str = "diag",
) -> None:
    key = (c1, c2, direction)
    g = GRADIENT_CACHE.get(key)
    if g is None:
        g = gradient(c1, c2, direction)
        GRADIENT_CACHE[key] = g
    layer = g.copy()
    layer.putalpha(mask)
    img.alpha_composite(layer)


def poly_mask(points: list[tuple[float, float]]) -> Image.Image:
    m = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(m).polygon([pt(x, y) for x, y in points], fill=255)
    return m


def ellipse_mask(cx: float, cy: float, rx: float, ry: float | None = None) -> Image.Image:
    ry = rx if ry is None else ry
    m = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(m).ellipse([px(cx - rx), px(cy - ry), px(cx + rx), px(cy + ry)], fill=255)
    return m


def rrect_mask(box: tuple[float, float, float, float], radius: float) -> Image.Image:
    m = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(m).rounded_rectangle(box_px(box), radius=px(radius), fill=255)
    return m


def stroke_layer(fn) -> Image.Image:
    layer = new_layer()
    fn(ImageDraw.Draw(layer))
    return layer


def outline_polygon(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], color=OUTLINE, width: float = 0.052) -> None:
    w = max(1, px(width))
    p = [pt(x, y) for x, y in points]
    draw.line(p + [p[0]], fill=color, width=w, joint="curve")
    r = w / 2
    for x, y in p:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def outline_rrect(draw: ImageDraw.ImageDraw, box: tuple[float, float, float, float], radius: float, color=OUTLINE, width: float = 0.045) -> None:
    draw.rounded_rectangle(box_px(box), radius=px(radius), outline=color, width=max(1, px(width)))


def outline_ellipse(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float | None, color=OUTLINE, width: float = 0.045) -> None:
    ry = rx if ry is None else ry
    draw.ellipse([px(cx - rx), px(cy - ry), px(cx + rx), px(cy + ry)], outline=color, width=max(1, px(width)))


def shifted(points: list[tuple[float, float]], dx: float, dy: float) -> list[tuple[float, float]]:
    return [(x + dx, y + dy) for x, y in points]


def add_shadow_poly(layer: Image.Image, points: list[tuple[float, float]], dx: float, dy: float) -> None:
    m = poly_mask(shifted(points, dx, dy))
    fill_mask(layer, m, SHADOW)


def add_shadow_ellipse(layer: Image.Image, cx: float, cy: float, rx: float, ry: float, dx: float, dy: float) -> None:
    m = ellipse_mask(cx + dx, cy + dy, rx, ry)
    fill_mask(layer, m, SHADOW)


def add_shadow_rrect(layer: Image.Image, box: tuple[float, float, float, float], radius: float, dx: float, dy: float) -> None:
    b = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
    fill_mask(layer, rrect_mask(b, radius), SHADOW)


def blur_shadow(layer: Image.Image, radius: float, opacity: float) -> Image.Image:
    blurred = layer.filter(ImageFilter.GaussianBlur(px(radius)))
    a = blurred.getchannel("A").point(lambda v: int(v * opacity))
    blurred.putalpha(a)
    return blurred


def rotate_pt(x: float, y: float, ang: float) -> tuple[float, float]:
    c, s = math.cos(ang), math.sin(ang)
    return (x * c - y * s, x * s + y * c)


def point_to_polyline_distance(px_: float, py_: float, pts: list[tuple[float, float]]) -> float:
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        if l2 == 0:
            d = math.hypot(px_ - ax, py_ - ay)
        else:
            t = max(0.0, min(1.0, ((px_ - ax) * dx + (py_ - ay) * dy) / l2))
            d = math.hypot(px_ - (ax + t * dx), py_ - (ay + t * dy))
        best = min(best, d)
    return best


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

TOWER = (6.45, 5.30)
CAP = (6.22, 5.02)
PAD_TOP = (0.45, 0.52, 12.55, 12.47)
PAD_RADIUS = 0.48

# Dynamic overlay atlas crop, in the same tile coordinates as the master art.
# 256x512 keeps the two glow areas at ~65.6 px/tile while the base stays 128.
OVERLAY_BOX = (3.55, 3.95, 7.45, 11.75)
OVERLAY_W = 256
OVERLAY_H = 512
OVERLAY_Q = 4
STATE_COUNT = 64

COLD_TANK = (1.98, 10.92, 1.02)
HOT_TANK = (4.58, 10.92, 1.05)
HALL = (6.05, 10.22, 12.38, 12.36)
YARD = (0.72, 0.72, 2.28, 2.52)
CONTROL = (10.55, 0.80, 12.36, 2.52)

COLD_PIPE = [(1.98, 9.88), (1.98, 9.43), (5.02, 9.43), (5.45, 8.98), (5.45, 6.27), (5.70, 6.15)]
HOT_PIPE = [(6.82, 6.15), (6.82, 8.94), (6.42, 9.35), (5.10, 9.35), (4.66, 9.77), (4.66, 9.88)]
HOT_TO_HALL = [(5.28, 11.05), (6.22, 11.05)]
HALL_TO_COLD = [(6.12, 12.08), (5.86, 12.36), (1.98, 12.36), (1.98, 12.02)]


def main() -> None:
    TEMP.mkdir(parents=True, exist_ok=True)
    (ROOT / "Textures" / "SMST" / "Things" / "Building").mkdir(parents=True, exist_ok=True)
    (ROOT / "Textures" / "SMST" / "UI").mkdir(parents=True, exist_ok=True)
    (ROOT / "About").mkdir(parents=True, exist_ok=True)

    canvas = new_layer()

    # Soft cast shadow of the whole concrete foundation.
    pad_shadow = new_layer()
    add_shadow_rrect(pad_shadow, PAD_TOP, PAD_RADIUS, 0.14, 0.26)
    canvas.alpha_composite(blur_shadow(pad_shadow, 0.16, 0.52))

    # Padded slab: an extruded dark side and a cool, weathered concrete top.
    side_box = (PAD_TOP[0], PAD_TOP[1] + 0.14, PAD_TOP[2], PAD_TOP[3] + 0.14)
    fill_gradient(canvas, rrect_mask(side_box, PAD_RADIUS), (34, 47, 58), (19, 29, 39), "v")
    outline_rrect(ImageDraw.Draw(canvas), side_box, PAD_RADIUS, OUTLINE, 0.06)
    top_mask = rrect_mask(PAD_TOP, PAD_RADIUS)
    fill_gradient(canvas, top_mask, (96, 114, 125), (62, 80, 93), "diag")
    # Broad, very soft slab wear: a couple of large color clouds.
    wear = new_layer()
    wd = ImageDraw.Draw(wear)
    wd.ellipse(box_px((1.5, 1.2, 8.2, 7.5)), fill=(151, 171, 179, 22))
    wd.ellipse(box_px((7.0, 6.4, 12.1, 12.0)), fill=(28, 46, 58, 28))
    wear = wear.filter(ImageFilter.GaussianBlur(px(0.7)))
    wear.putalpha(ImageChops.multiply(wear.getchannel("A"), top_mask))
    canvas.alpha_composite(wear)

    # Concrete expansion joints, clipped to the slab.
    seams = new_layer()
    sd = ImageDraw.Draw(seams)
    for v in (1.78, 3.12, 4.46, 5.80, 7.14, 8.48, 9.82, 11.16):
        sd.line([pt(v, 0.55), pt(v, 12.43)], fill=(20, 35, 46, 42), width=max(1, px(0.018)))
        sd.line([pt(0.58, v), pt(12.42, v)], fill=(20, 35, 46, 42), width=max(1, px(0.018)))
    seams.putalpha(ImageChops.multiply(seams.getchannel("A"), top_mask))
    canvas.alpha_composite(seams)

    # Concrete aggregate flecks give the hand-daubed feel of the vanilla art.
    flecks = new_layer()
    fd = ImageDraw.Draw(flecks)
    for _ in range(1500):
        x = random.uniform(0.6, 12.4)
        y = random.uniform(0.65, 12.35)
        r = random.uniform(0.007, 0.024)
        val = random.choice([(193, 211, 216, 26), (27, 43, 55, 32), (115, 137, 146, 26)])
        fd.ellipse([px(x - r), px(y - r * 0.65), px(x + r), px(y + r * 0.65)], fill=val)
    flecks.putalpha(ImageChops.multiply(flecks.getchannel("A"), top_mask))
    canvas.alpha_composite(flecks)

    # A light bevel inside the edge of the foundation.
    bevel = stroke_layer(
        lambda d: d.rounded_rectangle(
            box_px((0.63, 0.70, 12.37, 12.29)),
            radius=px(0.34),
            outline=(179, 205, 214, 72),
            width=max(1, px(0.025)),
        )
    )
    canvas.alpha_composite(bevel)
    outline_rrect(ImageDraw.Draw(canvas), PAD_TOP, PAD_RADIUS, OUTLINE, 0.06)

    # Ground-level heliostat field: a dark circular service apron with thin rings.
    cx, cy = TOWER
    fill_mask(canvas, ellipse_mask(cx, cy, 4.76), (32, 47, 59, 255))
    fill_mask(canvas, ellipse_mask(cx, cy, 4.49), (39, 55, 67, 255))
    ring_layer = new_layer()
    rd = ImageDraw.Draw(ring_layer)
    rd.ellipse([px(cx - 4.62), px(cy - 4.62), px(cx + 4.62), px(cy + 4.62)], outline=(178, 210, 219, 86), width=max(1, px(0.028)))
    rd.ellipse([px(cx - 4.49), px(cy - 4.49), px(cx + 4.49), px(cy + 4.49)], outline=(17, 29, 40, 190), width=max(1, px(0.038)))
    # Dashed outer safety circle.
    for deg in range(0, 360, 10):
        a0, a1 = math.radians(deg + 2), math.radians(deg + 7)
        if 72 < deg < 117:
            continue
        rd.arc(
            [px(cx - 4.67), px(cy - 4.67), px(cx + 4.67), px(cy + 4.67)],
            start=deg + 2,
            end=deg + 7,
            fill=(232, 190, 80, 180),
            width=max(1, px(0.05)),
        )
    canvas.alpha_composite(ring_layer)

    # Painted safety chevrons near the service corridor entrance.
    chev = new_layer()
    cd = ImageDraw.Draw(chev)
    for yy in (10.038,):
        for k in range(6):
            x0 = 5.77 + k * 0.27
            cd.polygon(
                [pt(x0, yy), pt(x0 + 0.15, yy), pt(x0 + 0.27, yy + 0.105), pt(x0 + 0.12, yy + 0.105)],
                fill=(228, 184, 71, 185),
            )
    chev.putalpha(ImageChops.multiply(chev.getchannel("A"), ellipse_mask(cx, cy, 4.54)))
    canvas.alpha_composite(chev)

    # ------------------------------------------------------------------
    # Shared cast-shadow layer for everything standing above the slab.
    # ------------------------------------------------------------------
    shadow = new_layer()

    # Heliostats: three rings, opened into corridors where the salt pipes run.
    corridors = [COLD_PIPE, HOT_PIPE]
    heliostats: list[tuple[float, float, float, float, float, int]] = []
    ring_specs = [(1.84, 9, 0.79, 0.47, 4.0), (2.80, 14, 0.87, 0.51, 12.0), (3.76, 21, 0.97, 0.55, 2.0)]
    for ring_i, (radius, count, length, width, phase) in enumerate(ring_specs):
        for i in range(count):
            theta = 2 * math.pi * i / count + math.radians(phase)
            x = cx + radius * math.cos(theta)
            y = cy + radius * math.sin(theta)
            if min(point_to_polyline_distance(x, y, path) for path in corridors) < 0.54:
                continue
            if point_to_polyline_distance(x, y, HALL_TO_COLD) < 0.38:
                continue
            heliostats.append((x, y, theta, length, width, ring_i))

    # Small pedestal feet and panel cast shadows.
    for x, y, theta, length, width, ring_i in heliostats:
        u = (math.cos(theta), math.sin(theta))
        v = (-math.sin(theta), math.cos(theta))
        corners = []
        for a, b in [(-length / 2, -width / 2), (length / 2, -width / 2), (length / 2, width / 2), (-length / 2, width / 2)]:
            corners.append((x + a * v[0] + b * u[0], y + a * v[1] + b * u[1]))
        add_shadow_poly(shadow, corners, 0.12, 0.17)

    add_shadow_poly(shadow, [(CAP[0] + 0.50 * math.cos(a), CAP[1] + 0.50 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 0.27, 0.36)
    add_shadow_ellipse(shadow, TOWER[0], TOWER[1], 1.10, 1.10, 0.25, 0.30)
    add_shadow_ellipse(shadow, HOT_TANK[0], HOT_TANK[1], HOT_TANK[2], HOT_TANK[2], 0.22, 0.27)
    add_shadow_ellipse(shadow, COLD_TANK[0], COLD_TANK[1], COLD_TANK[2], COLD_TANK[2], 0.22, 0.27)
    add_shadow_rrect(shadow, HALL, 0.17, 0.22, 0.28)
    add_shadow_rrect(shadow, YARD, 0.12, 0.15, 0.22)
    add_shadow_rrect(shadow, CONTROL, 0.16, 0.17, 0.24)
    canvas.alpha_composite(blur_shadow(shadow, 0.085, 0.62))

    # ------------------------------------------------------------------
    # Salt pipelines (under the vessels, on top of the slab).
    # ------------------------------------------------------------------
    def draw_pipe(path: list[tuple[float, float]], base: tuple[int, int, int], hi: tuple[int, int, int], width: float = 0.135) -> None:
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        pts = [pt(x, y) for x, y in path]
        d.line(pts, fill=OUTLINE, width=px(width + 0.075), joint="curve")
        for x, y in pts:
            r = px((width + 0.075) / 2)
            d.ellipse((x - r, y - r, x + r, y + r), fill=OUTLINE)
        d.line(pts, fill=rgb(base), width=px(width), joint="curve")
        for x, y in pts:
            r = px(width / 2)
            d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(base))
        # light travelling along the upper-left edge of the pipe
        d.line([(x, y - px(width * 0.22)) for x, y in pts], fill=rgb(hi, 220), width=max(1, px(width * 0.24)), joint="curve")
        # joints / flanges
        for i in range(1, len(path)):
            ax, ay = path[i - 1]
            bx, by = path[i]
            seg = math.hypot(bx - ax, by - ay)
            n = max(1, int(seg / 1.15))
            for j in range(1, n + 1):
                t = j / (n + 1)
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                lx, ly = bx - ax, by - ay
                ln = math.hypot(lx, ly) or 1
                nx, ny = -ly / ln, lx / ln
                p1 = pt(x + nx * (width * 0.52), y + ny * (width * 0.52))
                p2 = pt(x - nx * (width * 0.52), y - ny * (width * 0.52))
                d.line([p1, p2], fill=(15, 26, 35, 230), width=px(0.04))
                d.line([(p1[0], p1[1] - px(width * 0.22)), (p2[0], p2[1] - px(width * 0.22))], fill=rgb(hi, 150), width=max(1, px(0.018)))
        canvas.alpha_composite(ov)

    # cooler return (under tanks/hall), hot-to-turbine link, then two main lines
    draw_pipe(HALL_TO_COLD, (64, 116, 144), (164, 224, 240))
    draw_pipe(HOT_TO_HALL, (174, 73, 38), (255, 183, 85))
    draw_pipe(COLD_PIPE, (69, 130, 161), (193, 240, 250))
    draw_pipe(HOT_PIPE, (188, 77, 39), (255, 199, 104))

    # Pump stations at the service corridor junction.
    for px_, py_, base in ((5.44, 9.43, (80, 146, 175)), (6.82, 8.98, (216, 105, 48))):
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        d.ellipse([px(px_ - 0.25), px(py_ - 0.25), px(px_ + 0.25), px(py_ + 0.25)], fill=OUTLINE)
        d.ellipse([px(px_ - 0.19), px(py_ - 0.19), px(px_ + 0.19), px(py_ + 0.19)], fill=(70, 88, 98, 255))
        d.ellipse([px(px_ - 0.105), px(py_ - 0.105), px(px_ + 0.105), px(py_ + 0.105)], fill=rgb(base))
        d.ellipse([px(px_ - 0.039), px(py_ - 0.039), px(px_ + 0.039), px(py_ + 0.039)], fill=(235, 225, 200, 255))
        canvas.alpha_composite(ov)

    # ------------------------------------------------------------------
    # Heliostats.
    # ------------------------------------------------------------------
    glass_mixed = [
        ((222, 245, 250), (92, 142, 164)),
        ((184, 226, 238), (70, 121, 148)),
        ((246, 242, 213), (165, 138, 91)),
        ((205, 237, 244), (77, 128, 151)),
        ((233, 246, 240), (105, 150, 157)),
    ]
    for idx, (x, y, theta, length, width, ring_i) in enumerate(heliostats):
        u = (math.cos(theta), math.sin(theta))
        v = (-math.sin(theta), math.cos(theta))

        def corner(a: float, b: float) -> tuple[float, float]:
            return (x + a * v[0] + b * u[0], y + a * v[1] + b * u[1])

        # pedestal ring peeking out toward lower-right
        base_cx, base_cy = corner(0.08, 0.08)
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        d.ellipse([px(base_cx - 0.20), px(base_cy - 0.20), px(base_cx + 0.20), px(base_cy + 0.20)], fill=OUTLINE)
        d.ellipse([px(base_cx - 0.14), px(base_cy - 0.14), px(base_cx + 0.14), px(base_cy + 0.14)], fill=(64, 86, 96, 255))
        d.ellipse([px(base_cx - 0.075), px(base_cy - 0.075), px(base_cx + 0.075), px(base_cy + 0.075)], fill=(162, 183, 184, 255))
        canvas.alpha_composite(ov)

        # dark steel frame
        frame = poly_mask([corner(-length / 2 - 0.04, -width / 2 - 0.04), corner(length / 2 + 0.04, -width / 2 - 0.04), corner(length / 2 + 0.04, width / 2 + 0.04), corner(-length / 2 - 0.04, width / 2 + 0.04)])
        fill_mask(canvas, frame, (19, 31, 41, 255))
        ol = stroke_layer(lambda d: outline_polygon(d, [corner(-length / 2 - 0.04, -width / 2 - 0.04), corner(length / 2 + 0.04, -width / 2 - 0.04), corner(length / 2 + 0.04, width / 2 + 0.04), corner(-length / 2 - 0.04, width / 2 + 0.04)], OUTLINE, 0.043))
        canvas.alpha_composite(ol)
        # slightly lighter frame lip
        lip = stroke_layer(lambda d: outline_polygon(d, [corner(-length / 2, -width / 2), corner(length / 2, -width / 2), corner(length / 2, width / 2), corner(-length / 2, width / 2)], (98, 124, 134, 255), 0.025))
        canvas.alpha_composite(lip)

        # glass pane
        inset_l, inset_w = length / 2 - 0.036, width / 2 - 0.082
        pane = [corner(-inset_l, -inset_w), corner(inset_l, -inset_w), corner(inset_l, inset_w), corner(-inset_l, inset_w)]
        # choose a mix of cool sky-reflecting and occasional warm mirrors
        pick = idx % 11
        c1, c2 = glass_mixed[0] if pick not in (3, 8) else glass_mixed[2]
        if ring_i == 0 and pick % 2:
            c1, c2 = glass_mixed[1]
        fill_gradient(canvas, poly_mask(pane), c1, c2, "diag")

        # bright diagonal sparkle + a narrow top-edge reflection
        glint_pts = [corner(-inset_l * 0.72, -inset_w * 0.58), corner(-inset_l * 0.42, -inset_w * 0.58), corner(inset_l * 0.30, inset_w * 0.10), corner(inset_l * 0.08, inset_w * 0.10)]
        fill_mask(canvas, poly_mask(glint_pts), (255, 255, 255, 72))
        gl2 = [corner(inset_l * 0.38, -inset_w * 0.58), corner(inset_l * 0.52, -inset_w * 0.58), corner(inset_l * 0.82, -inset_w * 0.27), corner(inset_l * 0.68, -inset_w * 0.27)]
        fill_mask(canvas, poly_mask(gl2), (255, 255, 255, 54))
        top_edge = stroke_layer(lambda d: d.line([pt(*corner(-inset_l * 0.88, -inset_w * 0.80)), pt(*corner(inset_l * 0.88, -inset_w * 0.80))], fill=(248, 254, 255, 150), width=max(1, px(0.027))))
        bottom_edge = stroke_layer(lambda d: d.line([pt(*corner(-inset_l * 0.88, inset_w * 0.82)), pt(*corner(inset_l * 0.88, inset_w * 0.82))], fill=(24, 46, 61, 150), width=max(1, px(0.036))))
        canvas.alpha_composite(top_edge)
        canvas.alpha_composite(bottom_edge)

        # central support rib and two clamp bolts
        rib = stroke_layer(lambda d: d.line([pt(*corner(0, -width / 2 + 0.06)), pt(*corner(0, width / 2 - 0.06))], fill=(25, 43, 55, 235), width=max(1, px(0.048))))
        canvas.alpha_composite(rib)
        def draw_panel_bolts(d: ImageDraw.ImageDraw) -> None:
            for b in (-width / 2 + 0.035, width / 2 - 0.035):
                ex, ey = pt(*corner(-0.036, b))
                rr = px(0.034)
                d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=(209, 219, 215, 255))

        canvas.alpha_composite(stroke_layer(draw_panel_bolts))

    # Faint warm light paths from several mirrors toward the receiver.
    rays = new_layer()
    rd = ImageDraw.Draw(rays)
    ray_picks = [h for i, h in enumerate(heliostats) if i % 5 == 1][:7]
    for x, y, theta, length, width, ring_i in ray_picks:
        dx, dy = CAP[0] - x, CAP[1] - y
        dist = math.hypot(dx, dy)
        if dist < 1.5:
            continue
        nx, ny = -dy / dist, dx / dist
        w0, w1 = 0.065, 0.022
        quad = [(x + nx * w0, y + ny * w0), (CAP[0] + nx * w1, CAP[1] + ny * w1), (CAP[0] - nx * w1, CAP[1] - ny * w1), (x - nx * w0, y - ny * w0)]
        rd.polygon([pt(*p) for p in quad], fill=(255, 199, 98, 38))
    rays = rays.filter(ImageFilter.GaussianBlur(px(0.025)))
    canvas.alpha_composite(rays)

    # ------------------------------------------------------------------
    # Central receiver tower.
    # ------------------------------------------------------------------
    # base plinth
    fill_mask(canvas, ellipse_mask(TOWER[0], TOWER[1], 1.12), OUTLINE)
    fill_gradient(canvas, ellipse_mask(TOWER[0], TOWER[1], 1.05), (139, 160, 166), (52, 70, 81), "diag")
    # outer ring and buttresses
    ov = new_layer()
    d = ImageDraw.Draw(ov)
    d.ellipse([px(TOWER[0] - 0.92), px(TOWER[1] - 0.92), px(TOWER[0] + 0.92), px(TOWER[1] + 0.92)], outline=(225, 205, 167, 235), width=px(0.06))
    d.ellipse([px(TOWER[0] - 0.85), px(TOWER[1] - 0.85), px(TOWER[0] + 0.85), px(TOWER[1] + 0.85)], outline=(26, 41, 52, 240), width=px(0.035))
    canvas.alpha_composite(ov)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.radians(22.5)
        i0 = (TOWER[0] + 0.84 * math.cos(a - 0.09), TOWER[1] + 0.84 * math.sin(a - 0.09))
        i1 = (TOWER[0] + 0.84 * math.cos(a + 0.09), TOWER[1] + 0.84 * math.sin(a + 0.09))
        o0 = (TOWER[0] + 1.03 * math.cos(a - 0.11), TOWER[1] + 1.03 * math.sin(a - 0.11))
        o1 = (TOWER[0] + 1.03 * math.cos(a + 0.11), TOWER[1] + 1.03 * math.sin(a + 0.11))
        pm = poly_mask([i0, o0, o1, i1])
        fill_gradient(canvas, pm, (190, 207, 208), (80, 104, 114), "diag")
        canvas.alpha_composite(stroke_layer(lambda d, p=[i0, o0, o1, i1]: outline_polygon(d, p, OUTLINE, 0.034)))

    # inner plinth crater
    fill_mask(canvas, ellipse_mask(TOWER[0], TOWER[1], 0.74), OUTLINE)
    fill_gradient(canvas, ellipse_mask(TOWER[0], TOWER[1], 0.67), (34, 51, 63), (66, 88, 98), "diag")

    # shaft: draw the sides as thick, slightly tapered strokes toward the cap
    shaft = new_layer()
    sd = ImageDraw.Draw(shaft)
    sd.line([pt(*TOWER), pt(*CAP)], fill=OUTLINE, width=px(0.69))
    sd.line([pt(*TOWER), pt(*CAP)], fill=(113, 134, 143, 255), width=px(0.57))
    sd.line([pt(TOWER[0] - 0.12, TOWER[1] - 0.13), pt(CAP[0] - 0.12, CAP[1] - 0.13)], fill=(192, 211, 213, 220), width=px(0.10))
    sd.line([pt(TOWER[0] + 0.15, TOWER[1] + 0.05), pt(CAP[0] + 0.15, CAP[1] + 0.05)], fill=(50, 72, 85, 230), width=px(0.12))
    canvas.alpha_composite(shaft)

    # receiver cap
    fill_mask(canvas, ellipse_mask(CAP[0], CAP[1], 0.69), OUTLINE)
    fill_gradient(canvas, ellipse_mask(CAP[0], CAP[1], 0.625), (238, 242, 226), (112, 136, 146), "diag")
    ov = new_layer()
    d = ImageDraw.Draw(ov)
    for r, col, w in ((0.57, (30, 47, 59, 255), 0.035), (0.51, (247, 193, 95, 255), 0.085), (0.45, (255, 231, 160, 255), 0.10), (0.33, (255, 245, 208, 255), 0.13)):
        d.ellipse([px(CAP[0] - r), px(CAP[1] - r), px(CAP[0] + r), px(CAP[1] + r)], fill=col)
    # Dormant (empty-storage) receiver: the animated overlay lights these
    # dark rings with one of 16 states.  All of the bright molten-salt colour
    # now lives in the overlay textures, not in the base art.
    for r, col in ((0.51, (24, 32, 38, 255)), (0.45, (21, 25, 29, 255)), (0.33, (16, 20, 24, 255)), (0.21, (10, 13, 16, 255))):
        d.ellipse([px(CAP[0] - r), px(CAP[1] - r), px(CAP[0] + r), px(CAP[1] + r)], fill=col)
    d.ellipse([px(CAP[0] - 0.42), px(CAP[1] - 0.42), px(CAP[0] + 0.42), px(CAP[1] + 0.42)], outline=(50, 66, 77, 255), width=px(0.035))
    d.arc([px(CAP[0] - 0.37), px(CAP[1] - 0.38), px(CAP[0] - 0.17), px(CAP[1] - 0.20)], start=195, end=286, fill=(115, 140, 150, 120), width=px(0.03))
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        p0 = (CAP[0] + 0.455 * math.cos(a), CAP[1] + 0.455 * math.sin(a))
        p1 = (CAP[0] + 0.605 * math.cos(a), CAP[1] + 0.605 * math.sin(a))
        d.line([pt(*p0), pt(*p1)], fill=(35, 50, 58, 245), width=px(0.05))
        d.line([pt(p0[0], p0[1] - 0.018), pt(p1[0], p1[1] - 0.018)], fill=(211, 221, 213, 150), width=px(0.018))
    d.ellipse([px(CAP[0] - 0.43), px(CAP[1] - 0.43), px(CAP[0] + 0.43), px(CAP[1] + 0.43)], outline=(35, 49, 58, 230), width=px(0.036))
    canvas.alpha_composite(ov)

    # ------------------------------------------------------------------
    # Hot and cold molten-salt storage tanks.
    # ------------------------------------------------------------------
    def draw_tank(center: tuple[float, float, float], hot: bool) -> None:
        tx, ty, r = center
        # cast shadow was already added to the shared shadow layer
        fill_mask(canvas, ellipse_mask(tx, ty, r + 0.005), OUTLINE)
        if hot:
            fill_gradient(canvas, ellipse_mask(tx, ty, r - 0.055), (194, 205, 199), (74, 88, 93), "diag")
        else:
            fill_gradient(canvas, ellipse_mask(tx, ty, r - 0.055), (207, 228, 232), (71, 98, 111), "diag")

        # outer rim glints and dark inner lip
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        d.arc([px(tx - r + 0.095), px(ty - r + 0.095), px(tx + r - 0.095), px(ty + r - 0.095)], start=188, end=280, fill=(240, 249, 245, 150), width=px(0.055))
        d.arc([px(tx - r + 0.095), px(ty - r + 0.095), px(tx + r - 0.095), px(ty + r - 0.095)], start=12, end=104, fill=(25, 43, 55, 170), width=px(0.065))
        d.ellipse([px(tx - 0.79), px(ty - 0.79), px(tx + 0.79), px(ty + 0.79)], fill=(22, 35, 44, 255))
        d.ellipse([px(tx - 0.75), px(ty - 0.75), px(tx + 0.75), px(ty + 0.75)], fill=(224, 207, 173, 255) if hot else (177, 203, 211, 255))
        color_outer = (222, 107, 51, 255) if hot else (70, 139, 168, 255)
        color_mid = (255, 170, 68, 255) if hot else (122, 193, 215, 255)
        color_core = (255, 232, 161, 255) if hot else (188, 235, 245, 255)
        d.ellipse([px(tx - 0.67), px(ty - 0.67), px(tx + 0.67), px(ty + 0.67)], fill=color_outer)
        d.ellipse([px(tx - 0.56), px(ty - 0.56), px(tx + 0.56), px(ty + 0.56)], fill=color_mid)
        d.ellipse([px(tx - 0.33), px(ty - 0.33), px(tx + 0.33), px(ty + 0.33)], fill=color_core)
        if hot:
            # molten swirls: a few curved orange brush marks and bubbles
            d.arc([px(tx - 0.52), px(ty - 0.43), px(tx + 0.38), px(ty + 0.54)], start=205, end=315, fill=(255, 244, 197, 220), width=px(0.055))
            d.arc([px(tx - 0.37), px(ty - 0.46), px(tx + 0.48), px(ty + 0.52)], start=26, end=132, fill=(204, 82, 37, 210), width=px(0.065))
            d.ellipse([px(tx - 0.06), px(ty - 0.20), px(tx + 0.12), px(ty - 0.02)], fill=(255, 250, 218, 235))
            d.ellipse([px(tx + 0.19), px(ty + 0.15), px(tx + 0.31), px(ty + 0.27)], fill=(255, 250, 218, 210))
            d.ellipse([px(tx - 0.32), px(ty + 0.18), px(tx - 0.21), px(ty + 0.29)], fill=(255, 238, 178, 205))
        else:
            # cold salts: concentric ripples with an icy snow-star mark
            for rr, col in ((0.51, (222, 246, 250, 150)), (0.43, (53, 120, 146, 175)), (0.28, (235, 250, 252, 200))):
                d.ellipse([px(tx - rr), px(ty - rr), px(tx + rr), px(ty + rr)], outline=col, width=px(0.032))
            for k in range(6):
                a = 2 * math.pi * k / 6 + math.pi / 6
                d.line([pt(tx, ty), pt(tx + 0.32 * math.cos(a), ty + 0.32 * math.sin(a))], fill=(233, 251, 253, 190), width=px(0.032))
            d.ellipse([px(tx - 0.09), px(ty - 0.09), px(tx + 0.09), px(ty + 0.09)], fill=(243, 253, 255, 240))
        # tank hatch
        hx, hy = tx + 0.47, ty - 0.53
        d.ellipse([px(hx - 0.155), px(hy - 0.155), px(hx + 0.155), px(hy + 0.155)], fill=OUTLINE)
        d.ellipse([px(hx - 0.11), px(hy - 0.11), px(hx + 0.11), px(hy + 0.11)], fill=(164, 183, 188, 255))
        d.arc([px(hx - 0.10), px(hy - 0.10), px(hx + 0.10), px(hy + 0.10)], start=198, end=290, fill=(238, 246, 243, 220), width=px(0.03))
        d.ellipse([px(hx - 0.035), px(hy - 0.035), px(hx + 0.035), px(hy + 0.035)], fill=(36, 55, 67, 255))
        # rim bolts
        for k in range(10):
            a = 2 * math.pi * k / 10 + 0.15
            bx, by = tx + 0.87 * math.cos(a), ty + 0.87 * math.sin(a)
            d.ellipse([px(bx - 0.036), px(by - 0.036), px(bx + 0.036), px(by + 0.036)], fill=(28, 45, 55, 255))
            d.ellipse([px(bx - 0.022), px(by - 0.028), px(bx + 0.012), px(by - 0.002)], fill=(216, 229, 224, 170))
        # a short ladder at the lower-right side of the rim
        for off in (-0.095, 0.095):
            d.line([pt(tx + 0.59 + off, ty + 0.68), pt(tx + 0.73 + off, ty + 0.50)], fill=(21, 37, 48, 235), width=px(0.036))
        for k in range(3):
            t = (k + 0.7) / 3.5
            lx, ly = tx + 0.66 + 0.14 * t, ty + 0.59 - 0.18 * t
            d.line([pt(lx - 0.095, ly - 0.012), pt(lx + 0.095, ly + 0.012)], fill=(211, 221, 213, 220), width=px(0.024))
        canvas.alpha_composite(ov)

    # Both tanks sit in the cold blue-white state in the base texture.  The
    # 16 hot-source overlay states recolour only the hot tank's lid.
    draw_tank(COLD_TANK, hot=False)
    draw_tank(HOT_TANK, hot=False)

    # ------------------------------------------------------------------
    # Turbine hall.
    # ------------------------------------------------------------------
    def extruded_roof(box: tuple[float, float, float, float], radius: float, c1: tuple[int, int, int], c2: tuple[int, int, int], thickness: float = 0.11) -> None:
        side = (box[0], box[1] + thickness, box[2], box[3] + thickness)
        fill_gradient(canvas, rrect_mask(side, radius), (32, 48, 59), (17, 28, 39), "v")
        outline_rrect(ImageDraw.Draw(canvas), side, radius, OUTLINE, 0.05)
        fill_gradient(canvas, rrect_mask(box, radius), c1, c2, "diag")
        outline_rrect(ImageDraw.Draw(canvas), box, radius, OUTLINE, 0.055)

    extruded_roof(HALL, 0.15, (119, 141, 147), (67, 88, 99), 0.10)
    # roof panel seams
    roofmask = rrect_mask(HALL, 0.15)
    seams2 = stroke_layer(
        lambda d: (
            [d.line([pt(x, HALL[1] + 0.06), pt(x, HALL[3] - 0.05)], fill=(22, 42, 54, 90), width=px(0.025)) for x in (7.3, 8.2, 9.0, 9.95, 10.95, 11.85)],
            d.rounded_rectangle(box_px((HALL[0] + 0.075, HALL[1] + 0.075, HALL[2] - 0.075, HALL[3] - 0.075)), radius=px(0.10), outline=(200, 220, 220, 68), width=px(0.025)),
        )
    )
    seams2.putalpha(ImageChops.multiply(seams2.getchannel("A"), roofmask))
    canvas.alpha_composite(seams2)
    # roof highlight strip
    canvas.alpha_composite(
        stroke_layer(
            lambda d: (
                d.line([pt(HALL[0] + 0.25, HALL[1] + 0.10), pt(HALL[2] - 0.25, HALL[1] + 0.10)], fill=(203, 226, 226, 120), width=px(0.035)),
            )
        )
    )

    # skid / turbine platform
    skid = (6.32, 10.52, 9.75, 12.08)
    fill_mask(canvas, rrect_mask(skid, 0.12), OUTLINE)
    fill_gradient(canvas, rrect_mask((skid[0] + 0.045, skid[1] + 0.045, skid[2] - 0.045, skid[3] - 0.045), 0.09), (45, 64, 76), (24, 39, 50), "diag")
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((skid[0] + 0.08, skid[1] + 0.08, skid[2] - 0.08, skid[3] - 0.08)), radius=px(0.07), outline=(115, 143, 153, 95), width=px(0.022))))

    # steam turbine drum
    drum = (6.58, 10.81, 8.42, 11.72)
    fill_mask(canvas, rrect_mask(drum, 0.44), OUTLINE)
    fill_gradient(canvas, rrect_mask((drum[0] + 0.04, drum[1] + 0.04, drum[2] - 0.04, drum[3] - 0.04), 0.40), (223, 234, 232), (71, 96, 108), "v")
    # cylinder highlight bar
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((6.77, 10.94, 8.20, 11.05)), radius=px(0.055), fill=(245, 252, 246, 125))))
    for xb in (6.90, 8.12):
        band = (xb - 0.075, drum[1] + 0.015, xb + 0.075, drum[3] - 0.015)
        fill_gradient(canvas, rrect_mask(band, 0.065), (237, 206, 143), (116, 89, 58), "v")
        outline_rrect(ImageDraw.Draw(canvas), band, 0.065, OUTLINE, 0.03)
        for by in (drum[1] + 0.16, drum[3] - 0.14, (drum[1] + drum[3]) / 2):
            ov = new_layer()
            d = ImageDraw.Draw(ov)
            d.ellipse([px(xb - 0.026), px(by - 0.026), px(xb + 0.026), px(by + 0.026)], fill=(46, 55, 59, 255))
            canvas.alpha_composite(ov)
    # longitudinal turbine ribs
    riblayer = new_layer()
    rd = ImageDraw.Draw(riblayer)
    for yy in (11.23, 11.39, 11.54):
        rd.line([pt(7.05, yy), pt(7.96, yy)], fill=(38, 62, 76, 135), width=px(0.027))
        rd.line([pt(7.05, yy - 0.026), pt(7.96, yy - 0.026)], fill=(225, 241, 238, 105), width=px(0.018))
    riblayer.putalpha(ImageChops.multiply(riblayer.getchannel("A"), rrect_mask((7.02, 10.86, 8.0, 11.68), 0.34)))
    canvas.alpha_composite(riblayer)

    # drive shaft and generator
    fill_mask(canvas, rrect_mask((8.36, 11.13, 8.66, 11.37), 0.06), OUTLINE)
    fill_gradient(canvas, rrect_mask((8.40, 11.17, 8.64, 11.33), 0.03), (231, 224, 195), (95, 105, 105), "v")
    gen = (8.60, 10.79, 9.56, 11.73)
    fill_mask(canvas, rrect_mask(gen, 0.27), OUTLINE)
    fill_gradient(canvas, rrect_mask((gen[0] + 0.04, gen[1] + 0.04, gen[2] - 0.04, gen[3] - 0.04), 0.23), (180, 210, 196), (55, 97, 94), "v")
    # generator cooling fins
    ov = new_layer()
    d = ImageDraw.Draw(ov)
    for i in range(7):
        xx = 8.95 + i * 0.066
        d.line([pt(xx, 10.93), pt(xx, 11.57)], fill=(28, 53, 59, 150), width=px(0.03))
        d.line([pt(xx - 0.018, 10.94), pt(xx - 0.018, 11.55)], fill=(230, 245, 233, 87), width=px(0.017))
    # golden terminal box on generator
    d.rounded_rectangle(box_px((8.68, 11.04, 8.88, 11.43)), radius=px(0.04), fill=(216, 164, 78, 255), outline=OUTLINE, width=px(0.035))
    for i, col in enumerate(((116, 220, 168, 255), (247, 194, 92, 255), (96, 125, 134, 255))):
        cx_, cy_ = 8.73 + i * 0.048, 11.51
        d.ellipse([px(cx_ - 0.021), px(cy_ - 0.021), px(cx_ + 0.021), px(cy_ + 0.021)], fill=col, outline=OUTLINE, width=px(0.016))
    canvas.alpha_composite(ov)
    # tiny brass plate and bolts
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((8.92, 11.64, 9.31, 11.72)), radius=px(0.025), fill=(211, 166, 94, 235), outline=OUTLINE, width=px(0.024))))

    # hazard strip on skid left
    hazard = new_layer()
    hd2 = ImageDraw.Draw(hazard)
    for k in range(5):
        y0 = 10.65 + k * 0.22
        hd2.polygon([pt(6.38, y0), pt(6.50, y0), pt(6.50, y0 - 0.18), pt(6.38, y0 - 0.0)], fill=(232, 185, 68, 235))
    hazard.putalpha(ImageChops.multiply(hazard.getchannel("A"), rrect_mask((6.38, 10.56, 6.52, 12.00), 0.03)))
    canvas.alpha_composite(hazard)

    # cooling fan bank
    bank = (9.94, 10.53, 12.13, 12.07)
    fill_mask(canvas, rrect_mask(bank, 0.13), OUTLINE)
    fill_gradient(canvas, rrect_mask((bank[0] + 0.045, bank[1] + 0.045, bank[2] - 0.045, bank[3] - 0.045), 0.10), (54, 78, 90), (27, 45, 57), "diag")
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((bank[0] + 0.085, bank[1] + 0.085, bank[2] - 0.085, bank[3] - 0.085)), radius=px(0.06), outline=(139, 174, 179, 92), width=px(0.024))))
    # divider rail
    canvas.alpha_composite(stroke_layer(lambda d: d.line([pt(11.035, 10.64), pt(11.035, 11.96)], fill=(14, 29, 40, 240), width=px(0.06))))

    def draw_fan(fx: float, fy: float, rr: float, phase: float, tint: int) -> None:
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        d.ellipse([px(fx - rr), px(fy - rr), px(fx + rr), px(fy + rr)], fill=(12, 27, 37, 255))
        d.ellipse([px(fx - rr + 0.045), px(fy - rr + 0.045), px(fx + rr - 0.045), px(fy + rr - 0.045)], fill=(29, 52, 65, 255))
        # four swept fan blades
        for k in range(4):
            a = phase + k * math.pi / 2
            pts = []
            for da, rad in ((0.08, 0.12), (0.42, 0.78), (0.92, 0.84), (0.78, 0.40)):
                pts.append(pt(fx + rr * rad * math.cos(a + da), fy + rr * rad * math.sin(a + da)))
            d.polygon(pts, fill=((124, 178, 190) if tint % 2 else (152, 198, 202)) + (255,))
            d.line([pts[0], pts[1]], fill=(224, 243, 241, 140), width=px(0.022))
        d.ellipse([px(fx - rr * 0.20), px(fy - rr * 0.20), px(fx + rr * 0.20), px(fy + rr * 0.20)], fill=(218, 195, 137, 255), outline=OUTLINE, width=px(0.026))
        d.ellipse([px(fx - rr * 0.07), px(fy - rr * 0.07), px(fx + rr * 0.07), px(fy + rr * 0.07)], fill=(44, 61, 67, 255))
        d.ellipse([px(fx - rr), px(fy - rr), px(fx + rr), px(fy + rr)], outline=OUTLINE, width=px(0.042))
        d.arc([px(fx - rr + 0.06), px(fy - rr + 0.06), px(fx + rr - 0.06), px(fy + rr - 0.06)], start=190, end=270, fill=(225, 242, 238, 135), width=px(0.028))
        canvas.alpha_composite(ov)

    fan_centers = [(10.48, 10.84), (11.59, 10.84), (10.48, 11.30), (11.59, 11.30), (10.48, 11.76), (11.59, 11.76)]
    for i, (fx, fy) in enumerate(fan_centers):
        draw_fan(fx, fy, 0.205, 0.45 + i * 0.63, i)

    # little dark stencil plate above cooling bank and roof vent
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((12.16, 10.55, 12.33, 11.02)), radius=px(0.035), fill=(27, 43, 53, 255), outline=OUTLINE, width=px(0.03))))
    # yellow lightning mark
    canvas.alpha_composite(stroke_layer(lambda d: d.polygon([pt(12.22, 10.63), pt(12.30, 10.63), pt(12.25, 10.77), pt(12.31, 10.77), pt(12.20, 10.95), pt(12.24, 10.80), pt(12.18, 10.80)], fill=(248, 196, 73, 255))))

    # ------------------------------------------------------------------
    # Top-left transformer yard.
    # ------------------------------------------------------------------
    extruded_roof(YARD, 0.12, (133, 142, 132), (72, 89, 91), 0.085)
    # yard floor inset
    fill_mask(canvas, rrect_mask((YARD[0] + 0.11, YARD[1] + 0.11, YARD[2] - 0.11, YARD[3] - 0.11), 0.065), (53, 68, 68, 255))
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((YARD[0] + 0.14, YARD[1] + 0.14, YARD[2] - 0.14, YARD[3] - 0.14)), radius=px(0.055), outline=(182, 205, 201, 95), width=px(0.023))))

    # ground conduit from yard toward the field
    canvas.alpha_composite(stroke_layer(lambda d: (d.line([pt(1.42, 2.49), pt(1.42, 2.83), pt(1.18, 3.07)], fill=OUTLINE, width=px(0.10), joint="curve"), d.line([pt(1.42, 2.49), pt(1.42, 2.83), pt(1.18, 3.07)], fill=(116, 154, 172, 255), width=px(0.045), joint="curve"))))

    for x0 in (0.94, 1.60):
        tb = (x0, 1.20, x0 + 0.49, 2.15)
        fill_mask(canvas, rrect_mask(tb, 0.075), OUTLINE)
        fill_gradient(canvas, rrect_mask((tb[0] + 0.04, tb[1] + 0.04, tb[2] - 0.04, tb[3] - 0.04), 0.055), (139, 165, 156), (51, 79, 81), "diag")
        # cooling fins
        ov = new_layer()
        d = ImageDraw.Draw(ov)
        for k in range(5):
            yy = 1.48 + k * 0.115
            d.line([pt(tb[0] + 0.10, yy), pt(tb[2] - 0.10, yy)], fill=(26, 45, 53, 200), width=px(0.03))
            d.line([pt(tb[0] + 0.10, yy - 0.023), pt(tb[2] - 0.10, yy - 0.023)], fill=(205, 227, 217, 85), width=px(0.016))
        # small high-voltage bushings along the top
        for bx in (tb[0] + 0.115, tb[0] + 0.245, tb[0] + 0.375):
            by = 1.12
            d.ellipse([px(bx - 0.058), px(by - 0.075), px(bx + 0.058), px(by + 0.075)], fill=OUTLINE)
            d.ellipse([px(bx - 0.038), px(by - 0.052), px(bx + 0.038), px(by + 0.052)], fill=(220, 203, 166, 255))
            d.ellipse([px(bx - 0.022), px(by - 0.032), px(bx + 0.014), px(by + 0.002)], fill=(250, 240, 207, 180))
        canvas.alpha_composite(ov)
    # copper busbar
    canvas.alpha_composite(stroke_layer(lambda d: (d.line([pt(1.43, 1.31), pt(1.60, 1.31)], fill=OUTLINE, width=px(0.085)), d.line([pt(1.43, 1.31), pt(1.60, 1.31)], fill=(221, 165, 83, 255), width=px(0.042)))))
    # hazard sign on center of yard
    canvas.alpha_composite(stroke_layer(lambda d: d.rounded_rectangle(box_px((1.43, 2.18, 1.60, 2.37)), radius=px(0.035), fill=(244, 190, 70, 255), outline=OUTLINE, width=px(0.032))))
    canvas.alpha_composite(stroke_layer(lambda d: d.polygon([pt(1.525, 2.21), pt(1.58, 2.31), pt(1.55, 2.31), pt(1.57, 2.366), pt(1.48, 2.27), pt(1.515, 2.27), pt(1.50, 2.21)], fill=(24, 38, 44, 255))))

    # ------------------------------------------------------------------
    # Top-right operations / control house.
    # ------------------------------------------------------------------
    extruded_roof(CONTROL, 0.16, (142, 161, 164), (77, 103, 114), 0.10)
    cv = stroke_layer(
        lambda d: (
            d.rounded_rectangle(box_px((CONTROL[0] + 0.105, CONTROL[1] + 0.105, CONTROL[2] - 0.105, CONTROL[3] - 0.105)), radius=px(0.10), outline=(216, 235, 230, 85), width=px(0.025)),
        )
    )
    canvas.alpha_composite(cv)
    # roof skylight
    sky = (10.80, 1.17, 11.57, 1.67)
    fill_mask(canvas, rrect_mask(sky, 0.075), OUTLINE)
    fill_gradient(canvas, rrect_mask((sky[0] + 0.042, sky[1] + 0.042, sky[2] - 0.042, sky[3] - 0.042), 0.05), (188, 231, 236), (58, 114, 142), "diag")
    def draw_skylight_glints(d: ImageDraw.ImageDraw) -> None:
        d.line([pt(11.185, sky[1] + 0.05), pt(11.185, sky[3] - 0.05)], fill=OUTLINE, width=px(0.04))
        d.line([pt(sky[0] + 0.11, sky[1] + 0.13), pt(sky[0] + 0.57, sky[1] + 0.13)], fill=(242, 252, 250, 132), width=px(0.035))
        d.line([pt(sky[0] + 0.38, sky[1] + 0.24), pt(sky[0] + 0.58, sky[1] + 0.24)], fill=(242, 252, 250, 94), width=px(0.032))

    canvas.alpha_composite(stroke_layer(draw_skylight_glints))

    # air-conditioning condenser with tiny top fan
    ac = (11.81, 1.26, 12.17, 1.95)
    fill_mask(canvas, rrect_mask(ac, 0.075), OUTLINE)
    fill_gradient(canvas, rrect_mask((ac[0] + 0.035, ac[1] + 0.035, ac[2] - 0.035, ac[3] - 0.035), 0.052), (186, 203, 198), (92, 118, 121), "diag")
    draw_fan(11.99, 1.48, 0.125, 0.5, 2)
    def draw_ac_fins(d: ImageDraw.ImageDraw) -> None:
        for k in range(4):
            yy = 1.66 + k * 0.055
            d.line([pt(11.86, yy), pt(12.12, yy)], fill=(31, 53, 61, 180), width=px(0.025))

    canvas.alpha_composite(stroke_layer(draw_ac_fins))

    # roof hatch and vents
    def draw_hatch(d: ImageDraw.ImageDraw) -> None:
        d.rounded_rectangle(box_px((10.78, 1.93, 11.22, 2.25)), radius=px(0.045), fill=(80, 104, 113, 255), outline=OUTLINE, width=px(0.035))
        d.arc([px(11.17), px(2.02), px(11.25), px(2.10)], start=290, end=90, fill=(216, 228, 216, 200), width=px(0.03))

    canvas.alpha_composite(stroke_layer(draw_hatch))
    for cx_, cy_ in ((11.52, 2.04), (11.79, 2.08)):
        def draw_vent(d: ImageDraw.ImageDraw, cx_: float = cx_, cy_: float = cy_) -> None:
            d.ellipse([px(cx_ - 0.085), px(cy_ - 0.085), px(cx_ + 0.085), px(cy_ + 0.085)], fill=(27, 46, 57, 255), outline=OUTLINE, width=px(0.03))
            d.ellipse([px(cx_ - 0.045), px(cy_ - 0.045), px(cx_ + 0.045), px(cy_ + 0.045)], fill=(128, 157, 162, 255))

        canvas.alpha_composite(stroke_layer(draw_vent))

    # antenna + warning beacon at upper-left roof corner
    def draw_antenna(d: ImageDraw.ImageDraw) -> None:
        d.line([pt(10.73, 1.98), pt(10.73, 1.03)], fill=OUTLINE, width=px(0.08))
        d.line([pt(10.73, 1.98), pt(10.73, 1.03)], fill=(151, 173, 174, 255), width=px(0.032))
        d.line([pt(10.73, 1.30), pt(10.84, 1.18)], fill=OUTLINE, width=px(0.06))
        d.line([pt(10.73, 1.30), pt(10.84, 1.18)], fill=(160, 180, 180, 255), width=px(0.024))

    canvas.alpha_composite(stroke_layer(draw_antenna))
    beacon = new_layer()
    bd = ImageDraw.Draw(beacon)
    bd.ellipse([px(10.73 - 0.15), px(0.99 - 0.15), px(10.73 + 0.15), px(0.99 + 0.15)], fill=(255, 134, 66, 180))
    beacon = beacon.filter(ImageFilter.GaussianBlur(px(0.08)))
    canvas.alpha_composite(beacon)
    def draw_beacon(d: ImageDraw.ImageDraw) -> None:
        d.ellipse([px(10.73 - 0.085), px(0.99 - 0.085), px(10.73 + 0.085), px(0.99 + 0.085)], fill=OUTLINE)
        d.ellipse([px(10.73 - 0.055), px(0.99 - 0.055), px(10.73 + 0.055), px(0.99 + 0.055)], fill=(255, 151, 79, 255))
        d.ellipse([px(10.73 - 0.032), px(0.99 - 0.040), px(10.73 - 0.006), px(0.99 - 0.014)], fill=(255, 233, 184, 240))

    canvas.alpha_composite(stroke_layer(draw_beacon))

    # corner bollard lights on the slab
    for bx, by in ((0.83, 12.13), (12.16, 12.13), (12.16, 3.03), (3.05, 0.91), (9.32, 0.92)):
        # skip positions that collide with objects / circles
        if math.hypot(bx - TOWER[0], by - TOWER[1]) < 4.85:
            continue
        def draw_bollard(d: ImageDraw.ImageDraw, bx: float = bx, by: float = by) -> None:
            d.rounded_rectangle(box_px((bx - 0.10, by - 0.10, bx + 0.10, by + 0.10)), radius=px(0.05), fill=(37, 57, 67, 255), outline=OUTLINE, width=px(0.035))
            d.ellipse([px(bx - 0.048), px(by - 0.048), px(bx + 0.048), px(by + 0.048)], fill=(250, 203, 112, 255))
            d.arc([px(bx - 0.047), px(by - 0.047), px(bx + 0.047), px(by + 0.047)], start=200, end=270, fill=(255, 247, 210, 220), width=px(0.023))

        canvas.alpha_composite(stroke_layer(draw_bollard))

    # Painted model plate on the lower-left slab corner: model 114 / improved 514.
    plate = stroke_layer(lambda d: (d.rounded_rectangle(box_px((0.54, 11.10, 1.06, 12.00)), radius=px(0.045), fill=(38, 54, 63, 255), outline=(183, 205, 204, 125), width=px(0.024))))
    canvas.alpha_composite(plate)
    font = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", px(0.20))
    canvas.alpha_composite(stroke_layer(lambda d: d.text(pt(0.80, 11.34), "114", font=font, fill=(225, 191, 108, 255), anchor="mm")))
    canvas.alpha_composite(stroke_layer(lambda d: d.text(pt(0.80, 11.74), "514", font=font, fill=(225, 191, 108, 255), anchor="mm")))

    # Save full-resolution master and downsample with Lanczos.
    canvas.save(TEMP / "tower_master.png")
    final = canvas.resize((FINAL, FINAL), Image.Resampling.LANCZOS)
    # Trim tiny semi-transparent fringe to fully clean alpha at borders only.
    final.save(ROOT / "Textures" / "SMST" / "Things" / "Building" / "SolarMoltenSaltTower.png", optimize=True)

    # 64 transparent overlay textures.  The tower top and the lower-left hot
    # tank share one thermodynamic-storage state (single index 0..63).
    hero = write_state_overlays(final)
    make_state_contact_sheet(hero)
    make_icon(hero)
    make_preview(hero)
    final.save(TEMP / "tower_preview_flat.png")
    print("Wrote art to", ROOT)


def _mix_color(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(a[k] + (b[k] - a[k]) * t)) for k in range(3))  # type: ignore[return-value]


HOT_PALETTE_STOPS: list[tuple[float, dict[str, tuple[int, int, int]]]] = [
    (0.00, {"outer": (70, 139, 168), "mid": (122, 193, 215), "core": (188, 235, 245)}),
    (0.25, {"outer": (72, 149, 162), "mid": (151, 211, 214), "core": (226, 245, 244)}),
    (0.50, {"outer": (171, 164, 121), "mid": (233, 210, 156), "core": (255, 241, 211)}),
    (0.75, {"outer": (225, 134, 64), "mid": (255, 190, 94), "core": (255, 238, 184)}),
    (1.00, {"outer": (222, 107, 51), "mid": (255, 170, 68), "core": (255, 232, 161)}),
]


def _hot_palette(t: float) -> dict[str, tuple[int, int, int]]:
    for (t0, p0), (t1, p1) in zip(HOT_PALETTE_STOPS, HOT_PALETTE_STOPS[1:]):
        if t <= t1:
            f = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
            return {key: _mix_color(p0[key], p1[key], f) for key in ("outer", "mid", "core")}
    return dict(HOT_PALETTE_STOPS[-1][1])


_OV_PPT = (OVERLAY_W * OVERLAY_Q) / (OVERLAY_BOX[2] - OVERLAY_BOX[0])  # hi-res px per tile (x == y)
OV_W_HI = OVERLAY_W * OVERLAY_Q
OV_H_HI = OVERLAY_H * OVERLAY_Q


def _oh(x: float, y: float) -> tuple[float, float]:
    return ((x - OVERLAY_BOX[0]) * _OV_PPT, (y - OVERLAY_BOX[1]) * _OV_PPT)


def _or(r: float) -> int:
    return max(1, int(round(r * _OV_PPT)))


def _oh_ellipse(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float, **kwargs) -> None:
    x, y = _oh(cx, cy)
    rx_p, ry_p = rx * _OV_PPT, ry * _OV_PPT
    draw.ellipse([x - rx_p, y - ry_p, x + rx_p, y + ry_p], **kwargs)


def _oh_oval_box(cx: float, cy: float, x0: float, y0: float, x1: float, y1: float) -> list[float]:
    # Arcs in the original tank palette are specified as boxes relative to the tank centre.
    px0, py0 = _oh(cx + x0, cy + y0)
    px1, py1 = _oh(cx + x1, cy + y1)
    return [px0, py0, px1, py1]


def _scale_layer_alpha(layer: Image.Image, factor: float) -> Image.Image:
    if factor >= 0.9999:
        return layer
    if factor <= 0.0001:
        return Image.new("RGBA", layer.size, (0, 0, 0, 0))
    layer.putalpha(layer.getchannel("A").point(lambda v: int(round(v * factor))))
    return layer


def _make_top_overlay(state: int) -> Image.Image:
    """One of 64 receiver states: 0 = cold/empty, 63 = 1000 K red-white.
    The same thermodynamic-storage index drives the lower-left hot tank."""
    w, h = OV_W_HI, OV_H_HI
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    t = state / (STATE_COUNT - 1)
    pal = _hot_palette(t)
    # Cold blue-white at empty; warm halo at stored heat.
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    halo_draw = ImageDraw.Draw(halo)
    halo_rgb = _mix_color((104, 181, 206), (255, 148, 72), t)
    halo_alpha = int(round(22 + 132 * (t ** 1.35)))
    _oh_ellipse(halo_draw, CAP[0], CAP[1], 0.94, 0.94, fill=halo_rgb + (halo_alpha,))
    halo = halo.filter(ImageFilter.GaussianBlur(_or(0.25)))
    layer.alpha_composite(halo)

    disc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(disc)
    c_outer = pal["outer"]
    c_mid = pal["mid"]
    c_inner = pal["core"]
    c_core = _mix_color(pal["core"], (255, 248, 224), 0.55)
    _oh_ellipse(d, CAP[0], CAP[1], 0.51, 0.51, fill=c_outer + (255,))
    _oh_ellipse(d, CAP[0], CAP[1], 0.45, 0.45, fill=c_mid + (255,))
    _oh_ellipse(d, CAP[0], CAP[1], 0.33, 0.33, fill=c_inner + (255,))
    _oh_ellipse(d, CAP[0], CAP[1], 0.21, 0.21, fill=c_core + (255,))
    ring_color = _mix_color((54, 104, 127), (212, 119, 47), t)
    _oh_ellipse(d, CAP[0], CAP[1], 0.42, 0.42, outline=ring_color + (255,), width=_or(0.032))
    # Glossy patch built from blended, opaque colours (64 states).
    highlight_color = _mix_color(c_core, (255, 255, 246), 0.20 + 0.38 * t)
    hx0, hy0 = _oh(CAP[0] - 0.365, CAP[1] - 0.375)
    hx1, hy1 = _oh(CAP[0] - 0.195, CAP[1] - 0.225)
    d.ellipse([hx0, hy0, hx1, hy1], fill=highlight_color + (255,))
    layer.alpha_composite(disc)
    return layer.resize((OVERLAY_W, OVERLAY_H), Image.Resampling.LANCZOS)


def _make_hot_overlay(state: int) -> Image.Image:
    """One of 16 left-bottom hot-tank states: 0 = zero power (cold blue-white), 15 = full power (red-white)."""
    w, h = OV_W_HI, OV_H_HI
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if state <= 0:
        return layer.resize((OVERLAY_W, OVERLAY_H), Image.Resampling.LANCZOS)
    t = state / (STATE_COUNT - 1)
    tx, ty, _ = HOT_TANK
    pal = _hot_palette(t)

    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    _oh_ellipse(d, tx, ty, 0.67, 0.67, fill=pal["outer"] + (255,))
    _oh_ellipse(d, tx, ty, 0.56, 0.56, fill=pal["mid"] + (255,))
    _oh_ellipse(d, tx, ty, 0.33, 0.33, fill=pal["core"] + (255,))

    # Cold-salt ripples and six-point snow mark fade out as the operating
    # power (and therefore the hot-tank colour state) rises.
    cold = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cold)
    for rr, col in ((0.51, (222, 246, 250, 150)), (0.43, (53, 120, 146, 175)), (0.28, (235, 250, 252, 200))):
        _oh_ellipse(cd, tx, ty, rr, rr, outline=col, width=_or(0.032))
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        cd.line([_oh(tx, ty), _oh(tx + 0.32 * math.cos(a), ty + 0.32 * math.sin(a))], fill=(233, 251, 253, 190), width=_or(0.032))
    _oh_ellipse(cd, tx, ty, 0.09, 0.09, fill=(243, 253, 255, 240))
    layer.alpha_composite(base)
    layer.alpha_composite(_scale_layer_alpha(cold, 1.0 - t))

    # Molten-salt swirls and bubbles from the original hot-tank artwork fade
    # in with t.  At state 15 they reproduce the red-white/orange look.
    hot = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hot)
    hd.arc(_oh_oval_box(tx, ty, -0.52, -0.43, 0.38, 0.54), start=205, end=315, fill=(255, 244, 197, 220), width=_or(0.055))
    hd.arc(_oh_oval_box(tx, ty, -0.37, -0.46, 0.48, 0.52), start=26, end=132, fill=(204, 82, 37, 210), width=_or(0.065))
    for bx, by, br, ba in ((-0.06, -0.20, 0.09, 235), (0.19, 0.15, 0.06, 210), (-0.32, 0.18, 0.055, 205)):
        _oh_ellipse(hd, tx + bx, ty + by, br, br, fill=(255, 250, 218, ba))
    layer.alpha_composite(_scale_layer_alpha(hot, t))
    return layer.resize((OVERLAY_W, OVERLAY_H), Image.Resampling.LANCZOS)


def _overlay_on_final(final: Image.Image, ov: Image.Image) -> Image.Image:
    out = final.copy()
    x0 = int(round(OVERLAY_BOX[0] * TILE))
    y0 = int(round(OVERLAY_BOX[1] * TILE))
    x1 = int(round(OVERLAY_BOX[2] * TILE))
    y1 = int(round(OVERLAY_BOX[3] * TILE))
    scaled = ov.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    out.alpha_composite(scaled, (x0, y0))
    return out


def write_state_overlays(final: Image.Image) -> Image.Image:
    """Write all 64 thermal-storage overlays (single shared state index)
    and return the full-power hero composite."""
    states_dir = ROOT / "Textures" / "SMST" / "Things" / "Building" / "States"
    if states_dir.exists():
        shutil.rmtree(states_dir)
    states_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs").mkdir(parents=True, exist_ok=True)

    top_layers = [_make_top_overlay(i) for i in range(STATE_COUNT)]
    hot_layers = [_make_hot_overlay(i) for i in range(STATE_COUNT)]
    hashes: set[str] = set()
    overlays: dict[int, Image.Image] = {}
    for i in range(STATE_COUNT):
        ov = Image.alpha_composite(top_layers[i], hot_layers[i])
        overlays[i] = ov
        path = states_dir / f"SMST_S{i:02d}.png"
        ov.save(path, optimize=True)
        import hashlib
        hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
    if len(hashes) != STATE_COUNT:
        raise RuntimeError(f"Expected {STATE_COUNT} distinct thermal state textures, got {len(hashes)}")
    print(f"Wrote {STATE_COUNT} distinct thermal state overlays to {states_dir}")
    return _overlay_on_final(final, overlays[STATE_COUNT - 1])


def make_cooled_stone_overlay() -> None:
    """Grayscale cooled receiver surface, tinted at runtime by the chosen stone."""
    stone_dir = ROOT / "Textures" / "SMST" / "Things" / "Building" / "StoneTops"
    stone_dir.mkdir(parents=True, exist_ok=True)
    w, h = OV_W_HI, OV_H_HI
    art = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    _oh_ellipse(d, CAP[0], CAP[1], 0.51, 0.51, fill=(204, 204, 204, 255))
    # Sawn-stone concentric bands and a beveled edge.
    _oh_ellipse(d, CAP[0], CAP[1], 0.475, 0.475, fill=(215, 215, 215, 255))
    _oh_ellipse(d, CAP[0], CAP[1], 0.425, 0.425, fill=(177, 177, 177, 255))
    _oh_ellipse(d, CAP[0], CAP[1], 0.345, 0.345, fill=(204, 204, 204, 255))
    _oh_ellipse(d, CAP[0], CAP[1], 0.245, 0.245, fill=(182, 182, 182, 255))
    _oh_ellipse(d, CAP[0], CAP[1], 0.160, 0.160, fill=(212, 212, 212, 255))
    _oh_ellipse(d, CAP[0], CAP[1], 0.445, 0.445, outline=(126, 126, 126, 255), width=_or(0.020))
    _oh_ellipse(d, CAP[0], CAP[1], 0.300, 0.300, outline=(126, 126, 126, 255), width=_or(0.017))
    _oh_ellipse(d, CAP[0], CAP[1], 0.190, 0.190, outline=(130, 130, 130, 255), width=_or(0.014))
    # Mineral flecks; they inherit the material colour through runtime tinting.
    speck = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(speck)
    rnd = random.Random(5501)
    for _ in range(260):
        ang = rnd.uniform(0, math.tau)
        rad = 0.46 * math.sqrt(rnd.random())
        sx, sy = CAP[0] + rad * math.cos(ang), CAP[1] + rad * math.sin(ang)
        rr = rnd.uniform(0.007, 0.027)
        tone = rnd.choice((75, 98, 119, 143, 230, 244))
        alpha = rnd.randint(30, 125)
        _oh_ellipse(sd, sx, sy, rr, rr * rnd.uniform(0.55, 1.0), fill=(tone, tone, tone, alpha))
    art.alpha_composite(speck)
    # A few chips/cracks for a hand-cut stone look.
    crack = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crack)
    for pts in (
        [(CAP[0] - 0.27, CAP[1] - 0.20), (CAP[0] - 0.16, CAP[1] - 0.14), (CAP[0] - 0.08, CAP[1] - 0.04)],
        [(CAP[0] + 0.13, CAP[1] + 0.07), (CAP[0] + 0.23, CAP[1] + 0.13), (CAP[0] + 0.34, CAP[1] + 0.11)],
        [(CAP[0] - 0.07, CAP[1] + 0.29), (CAP[0] + 0.03, CAP[1] + 0.22), (CAP[0] + 0.10, CAP[1] + 0.24)],
    ):
        cd.line([_oh(*p) for p in pts], fill=(74, 74, 74, 155), width=_or(0.018), joint="curve")
    art.alpha_composite(crack)
    # Mask everything to the receiver disc.
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    cx, cy = _oh(*CAP)
    cx0, cy0 = _oh(CAP[0] - 0.51, CAP[1] - 0.51)
    cx1, cy1 = _oh(CAP[0] + 0.51, CAP[1] + 0.51)
    md.ellipse([cx0, cy0, cx1, cy1], fill=255)
    art.putalpha(ImageChops.multiply(art.getchannel("A"), mask))
    art.resize((OVERLAY_W, OVERLAY_H), Image.Resampling.LANCZOS).save(stone_dir / "CooledReceiver.png", optimize=True)


def make_cooled_stone_sheet(final: Image.Image) -> None:
    """Documentation sheet: the same cooled receiver tinted by each Core raw stone chunk material."""
    stones = [
        ("砂岩块 / Sandstone chunk", (126, 104, 94)),
        ("花岗岩块 / Granite chunk", (105, 95, 97)),
        ("石灰岩块 / Limestone chunk", (158, 153, 135)),
        ("板岩块 / Slate chunk", (90, 90, 90)),
        ("大理石块 / Marble chunk", (132, 135, 132)),
    ]
    stone_ov = Image.open(ROOT / "Textures" / "SMST" / "Things" / "Building" / "StoneTops" / "CooledReceiver.png").convert("RGBA")
    x0, y0 = int(round(OVERLAY_BOX[0] * TILE)), int(round(OVERLAY_BOX[1] * TILE))
    x1, y1 = int(round(OVERLAY_BOX[2] * TILE)), int(round(OVERLAY_BOX[3] * TILE))
    crop = (int(4.95 * TILE), int(3.75 * TILE), int(7.50 * TILE), int(6.30 * TILE))
    cell_w, cell_h, img_size = 330, 430, 300
    sheet = Image.new("RGB", (cell_w * len(stones), cell_h), (16, 28, 37))
    font = get_font(["msyh.ttc", "simhei.ttf"], 20)
    for idx, (label, color) in enumerate(stones):
        full = final.copy()
        tint = Image.new("RGBA", stone_ov.size, color + (255,))
        tinted = ImageChops.multiply(stone_ov, tint)
        full.alpha_composite(tinted.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS), (x0, y0))
        piece = full.crop(crop).convert("RGB").resize((img_size, img_size), Image.Resampling.LANCZOS)
        col, row = idx, 0
        ox, oy = col * cell_w + (cell_w - img_size) // 2, row * cell_h + 16
        sheet.paste(piece, (ox, oy))
        d = ImageDraw.Draw(sheet)
        d.text((ox + img_size // 2, oy + img_size + 17), label, font=font, fill=(227, 235, 225), anchor="mm")
    sheet.save(ROOT / "docs" / "cooled_stone_materials.png", optimize=True)


def make_state_contact_sheet(hero: Image.Image) -> None:
    """64 thumbnails in an 8x8 grid; each uses one shared thermal state."""
    cell = 256
    cols = 8
    rows = (STATE_COUNT + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), (16, 27, 35))
    small = hero.resize((cell, cell), Image.Resampling.LANCZOS).convert("RGB")
    # Use each composited full-building thumbnail so every one of the 64
    # thermal states can be inspected at a glance.
    base = small.copy()
    states_dir = ROOT / "Textures" / "SMST" / "Things" / "Building" / "States"
    for i in range(STATE_COUNT):
        ov = Image.open(states_dir / f"SMST_S{i:02d}.png").convert("RGBA")
        thumb = base.convert("RGBA")
        # OVERLAY_BOX is in tile coordinates; the thumbnail is a 13-tile view.
        x0 = int(round(OVERLAY_BOX[0] / 13 * cell))
        y0 = int(round(OVERLAY_BOX[1] / 13 * cell))
        x1 = int(round(OVERLAY_BOX[2] / 13 * cell))
        y1 = int(round(OVERLAY_BOX[3] / 13 * cell))
        thumb.alpha_composite(ov.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS), (x0, y0))
        sheet.paste(thumb.convert("RGB"), ((i % cols) * cell, (i // cols) * cell))
    sheet.save(ROOT / "docs" / "state_grid_64.png", optimize=True)


def make_icon(final: Image.Image) -> None:
    """A compact crop of the field and receiver, readable in the build menu."""
    # Fit the whole facility inside a compact badge so the icon matches what is placed.
    icon = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    crop_box = (0, 0, FINAL, FINAL)
    piece = final.crop(crop_box)
    # soft dark translucent halo behind crop so it pops on either UI background
    halo = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(halo).rounded_rectangle((20, 20, 492, 492), radius=102, fill=(20, 35, 45, 195))
    icon.alpha_composite(halo)
    mask = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(mask).rounded_rectangle((22, 22, 490, 490), radius=98, fill=255)
    piece = piece.resize((472, 472), Image.Resampling.LANCZOS)
    icon.paste(piece, (20, 20), mask.resize((472, 472)))
    # bright rim
    rim = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle((20, 20, 492, 492), radius=102, outline=(228, 189, 103, 235), width=8)
    icon.alpha_composite(rim)
    icon.save(ROOT / "Textures" / "SMST" / "UI" / "SolarMoltenSaltTower_Icon.png", optimize=True)
    icon.resize((128, 128), Image.Resampling.LANCZOS).save(ROOT / "About" / "ModIcon.png", optimize=True)


def get_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        for base in ("C:/Windows/Fonts", str(Path.home() / "AppData/Local/Microsoft/Windows/Fonts")):
            path = Path(base) / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def make_preview(final: Image.Image) -> None:
    W = H = 1024
    bg = Image.new("RGBA", (W, H), (16, 29, 39, 255))
    arr = gradient_array((24, 43, 56), (11, 21, 30), "v")
    bg = Image.fromarray(arr, "RGB").resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")
    d = ImageDraw.Draw(bg)

    # soft warm horizon glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((420, 70, 1220, 850), fill=(236, 141, 61, 50))
    gd.ellipse((560, 33, 1080, 560), fill=(255, 194, 96, 42))
    glow = glow.filter(ImageFilter.GaussianBlur(85))
    bg.alpha_composite(glow)

    # subtle radial rays from the hero
    rays = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for deg in range(-80, 100, 19):
        a = math.radians(deg)
        x1, y1 = 760, 460
        x2, y2 = x1 + math.cos(a) * 1300, y1 + math.sin(a) * 1300
        rd.line([(x1, y1), (x2, y2)], fill=(245, 186, 95, 15), width=3)
    bg.alpha_composite(rays)

    # hero panel
    panel = (58, 132, 958, 1002)
    ps = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(ps)
    pd.rounded_rectangle(panel, radius=48, fill=(17, 29, 39, 215), outline=(174, 197, 196, 68), width=2)
    bg.alpha_composite(ps)

    # Rotate the textured tile slightly for a dynamic hero, kept as a clean square slab.
    art_size = 500
    art = final.resize((art_size, art_size), Image.Resampling.LANCZOS)
    rot = art.rotate(-4, resample=Image.Resampling.BICUBIC, expand=True)
    shadow = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    shadow.putalpha(rot.getchannel("A").point(lambda v: int(v * 0.65)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    bg.alpha_composite(shadow, (500, 385))
    bg.alpha_composite(rot, (486, 356))

    # Labels.  The preview is rebuilt around the current temperature-difference
    # and lookup-table design; retired feature text is intentionally omitted.
    f_cn_title = get_font(["msyhbd.ttc", "msyh.ttc", "simhei.ttf"], 36)
    f_en = get_font(["bahnschrift.ttf", "segoeui.ttf"], 20)
    f_small = get_font(["bahnschrift.ttf", "segoeui.ttf"], 16)
    f_stat_l = get_font(["msyh.ttc", "simhei.ttf"], 18)
    f_num = get_font(["bahnschrift.ttf", "segoeuib.ttf"], 60)
    f_range = get_font(["bahnschrift.ttf", "segoeuib.ttf"], 47)
    f_body = get_font(["msyh.ttc", "simhei.ttf"], 18)
    f_tiny = get_font(["msyh.ttc", "simhei.ttf"], 15)
    d = ImageDraw.Draw(bg)
    # Gold corner badge, matching the 1.7-era catalogue thumbnail style.
    d.polygon([(0, 0), (150, 0), (0, 150)], fill=(228, 189, 103, 255))
    d.text((27, 22), "1.7", font=get_font(["bahnschrift.ttf", "segoeuib.ttf"], 58), fill=(17, 29, 39, 255))
    d.text((166, 68), "SKALITZ HEINRICH INDUSTRIAL GROUP  /  POWER", font=f_en, fill=(228, 189, 103, 255))
    d.text((88, 154), "熔盐核聚变戴森发电堆", font=f_cn_title, fill=(242, 245, 234, 255))
    d.text((92, 208), "MOLTEN-SALT FUSION DYSON POWER STACK", font=f_small, fill=(157, 187, 193, 255))
    d.line((94, 260, 440, 260), fill=(228, 189, 103, 180), width=2)

    # Peak power.
    d.text((92, 296), "163", font=f_num, fill=(249, 213, 131, 255))
    d.text((208, 314), "kW", font=get_font(["bahnschrift.ttf", "segoeuib.ttf"], 38), fill=(249, 213, 131, 255))
    d.text((94, 376), "满功率输出", font=f_stat_l, fill=(210, 224, 220, 255))

    # Current temperature-difference range.
    d.text((92, 424), "0–1000 K", font=f_range, fill=(168, 218, 231, 255))
    d.text((94, 490), "熔盐温差 · 0 K 冷态 → 1000 K 满功率", font=f_stat_l, fill=(210, 224, 220, 255))

    # Temperature -> power curve panel (100 K = 0 W; 1000 K = 163 kW).
    chart = (90, 544, 478, 724)
    cs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cs)
    cd.rounded_rectangle(chart, radius=18, fill=(20, 39, 50, 225), outline=(115, 164, 177, 105), width=1)
    # plot box
    x0, x1, y0, y1 = 120, 452, 676, 592
    cd.line((x0, y0, x1, y0), fill=(142, 171, 179, 110), width=1)
    cd.line((x0, y0, x0, y1), fill=(142, 171, 179, 110), width=1)
    for frac in (0.25, 0.5, 0.75):
        gy = int(round(y0 + (y1 - y0) * frac))
        cd.line((x0, gy, x1, gy), fill=(142, 171, 179, 32), width=1)
    x100 = int(round(x0 + (x1 - x0) * 0.10))
    pts = [(x0, y0), (x100, y0), (x1, y1), (x1, y0)]
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(overlay).polygon(pts, fill=(74, 174, 207, 38))
    bg.alpha_composite(cs)
    bg.alpha_composite(overlay)
    d = ImageDraw.Draw(bg)
    d.line([(x100, y0), (x1, y1)], fill=(116, 209, 232, 245), width=4)
    d.line([(x0, y0), (x100, y0)], fill=(116, 209, 232, 245), width=4)
    d.ellipse((x1 - 5, y1 - 5, x1 + 5, y1 + 5), fill=(250, 218, 143, 255))
    d.text((104, 556), "温差 → 功率", font=f_body, fill=(236, 243, 227, 255))
    d.text((348, 558), "100 K 起发电", font=f_tiny, fill=(156, 208, 220, 255))
    d.text((x100 - 21, 684), "100 K", font=get_font(["bahnschrift.ttf", "segoeui.ttf"], 13), fill=(156, 208, 220, 255))
    d.text((x1 - 46, 684), "1000 K", font=get_font(["bahnschrift.ttf", "segoeui.ttf"], 13), fill=(249, 213, 131, 255))
    d.text((392, y1 - 12), "163 kW", font=get_font(["bahnschrift.ttf", "segoeuib.ttf"], 13), fill=(249, 213, 131, 255))

    # New feature lines (only current mechanics).
    d.text((94, 745), "100 K 起发电  ·  1000 K 满功率  ·  0–100 K 输出 0 W", font=f_body, fill=(228, 236, 222, 255))
    d.text((94, 780), "核聚变驱动  ·  先进外燃热机", font=f_body, fill=(228, 189, 103, 255))
    d.text((94, 815), "全干式，无需用水，沙漠可部署", font=f_body, fill=(210, 224, 220, 255))
    # Company/model signature and a compact new footer rule.
    d.text((92, 882), "斯卡里茨海因里希工业集团  ·  114.514 型熔盐核聚变发电堆", font=get_font(["msyh.ttc", "simhei.ttf"], 17), fill=(228, 189, 103, 255))
    d.line((88, 916, 936, 916), fill=(121, 151, 158, 95), width=1)
    d.text((92, 930), "核聚变驱动  ·  先进外燃热机  ·  干式沙漠部署", font=get_font(["msyh.ttc", "simhei.ttf"], 19), fill=(189, 211, 211, 255))
    d.text((92, 968), "FUSION DRIVEN  /  ADVANCED EXTERNAL-COMBUSTION HEAT ENGINE  /  DRY DEPLOYMENT", font=get_font(["bahnschrift.ttf", "segoeui.ttf"], 13), fill=(119, 150, 160, 255))

    bg.convert("RGB").save(ROOT / "About" / "Preview.png", optimize=True)
    bg.convert("RGB").save(TEMP / "preview_1024.png", optimize=True)


if __name__ == "__main__":
    main()
