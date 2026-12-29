#!/usr/bin/env python3
"""
InkSprout Original E-Ink Vector Illustration Engine
Renders crisp, storybook-style 4-tone grayscale illustrations on a 2x supersampled
canvas for Kindle E-Ink displays. Supports custom PNG overrides from
assets/illustrations/<card_id>.png.
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CUSTOM_ILLUST_DIR = ROOT / "assets" / "illustrations"

# 4-tone E-Ink grayscale palette
INK = 0       # Pure black stroke / primary fill
DARK = 72     # Deep charcoal
MID = 148     # Medium gray
LIGHT = 212   # Soft light gray
PAPER = 255   # Pure white background


def _star_points(cx, cy, r_outer, r_inner, points=5, start_angle=-90):
    pts = []
    for i in range(points * 2):
        ang = math.radians(start_angle + i * (180.0 / points))
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def _gear_points(cx, cy, r_outer, r_inner, teeth=8):
    pts = []
    step = 360.0 / teeth
    for i in range(teeth):
        a0 = math.radians(i * step)
        a1 = math.radians(i * step + step * 0.22)
        a2 = math.radians(i * step + step * 0.50)
        a3 = math.radians(i * step + step * 0.72)
        pts.append((cx + r_inner * math.cos(a0), cy + r_inner * math.sin(a0)))
        pts.append((cx + r_outer * math.cos(a1), cy + r_outer * math.sin(a1)))
        pts.append((cx + r_outer * math.cos(a2), cy + r_outer * math.sin(a2)))
        pts.append((cx + r_inner * math.cos(a3), cy + r_inner * math.sin(a3)))
    return pts


def draw_shape_token(draw, kind, cx, cy, size):
    """Draw a crisp geometric/iconic token for math cards (star/gear/square/plane/wrench/circle)."""
    r = size * 0.44
    sw = max(3, int(size * 0.06))
    if kind == "star":
        pts = _star_points(cx, cy, r, r * 0.46)
        draw.polygon(pts, fill=LIGHT, outline=INK, width=sw)
    elif kind == "gear":
        pts = _gear_points(cx, cy, r, r * 0.76, teeth=8)
        draw.polygon(pts, fill=MID, outline=INK, width=sw)
        draw.ellipse([cx - r * 0.34, cy - r * 0.34, cx + r * 0.34, cy + r * 0.34], fill=PAPER, outline=INK, width=sw)
    elif kind == "square":
        draw.rounded_rectangle([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85], radius=int(size * 0.14), fill=LIGHT, outline=INK, width=sw)
        draw.line([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy - r * 0.45], fill=MID, width=max(2, sw - 1))
    elif kind == "triangle" or kind == "plane":
        if kind == "plane":
            # Cute top-down airplane silhouette
            draw.polygon([
                (cx, cy - r),
                (cx + r * 0.22, cy - r * 0.25),
                (cx + r, cy + r * 0.15),
                (cx + r * 0.22, cy + r * 0.25),
                (cx + r * 0.16, cy + r * 0.72),
                (cx + r * 0.45, cy + r * 0.92),
                (cx, cy + r * 0.82),
                (cx - r * 0.45, cy + r * 0.92),
                (cx - r * 0.16, cy + r * 0.72),
                (cx - r * 0.22, cy + r * 0.25),
                (cx - r, cy + r * 0.15),
                (cx - r * 0.22, cy - r * 0.25),
            ], fill=LIGHT, outline=INK, width=sw)
        else:
            pts = [(cx, cy - r * 0.9), (cx + r * 0.92, cy + r * 0.78), (cx - r * 0.92, cy + r * 0.78)]
            draw.polygon(pts, fill=MID, outline=INK, width=sw)
    elif kind == "circle":
        draw.ellipse([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85], fill=MID, outline=INK, width=sw)
        draw.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32, cy + r * 0.32], fill=PAPER, outline=INK, width=max(2, sw - 1))
    else:
        draw.ellipse([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85], fill=LIGHT, outline=INK, width=sw)


def _draw_sun(d, cx, cy, s):
    r = s * 0.25
    for i in range(12):
        ang = math.radians(i * 30)
        x1, y1 = cx + r * 1.28 * math.cos(ang), cy + r * 1.28 * math.sin(ang)
        x2, y2 = cx + r * 1.72 * math.cos(ang), cy + r * 1.72 * math.sin(ang)
        d.line([x1, y1, x2, y2], fill=INK, width=max(4, int(s * 0.025)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIGHT, outline=INK, width=max(5, int(s * 0.028)))
    # Cute smiling face
    er = r * 0.11
    d.ellipse([cx - r * 0.36 - er, cy - r * 0.16 - er, cx - r * 0.36 + er, cy - r * 0.16 + er], fill=INK)
    d.ellipse([cx + r * 0.36 - er, cy - r * 0.16 - er, cx + r * 0.36 + er, cy - r * 0.16 + er], fill=INK)
    d.arc([cx - r * 0.32, cy - r * 0.08, cx + r * 0.32, cy + r * 0.42], start=15, end=165, fill=INK, width=max(4, int(s * 0.02)))


def _draw_moon(d, cx, cy, s):
    r = s * 0.34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIGHT, outline=INK, width=max(5, int(s * 0.026)))
    d.ellipse([cx - r * 0.35, cy - r * 1.05, cx + r * 1.25, cy + r * 0.65], fill=PAPER, outline=PAPER)
    # Re-draw inner crescent curve
    d.arc([cx - r * 0.35, cy - r * 1.05, cx + r * 1.25, cy + r * 0.65], start=95, end=225, fill=INK, width=max(5, int(s * 0.026)))
    # Small stars around moon
    for sx, sy, sr in [(cx + r * 0.65, cy - r * 0.55, s * 0.08), (cx + r * 0.95, cy - r * 0.05, s * 0.05)]:
        d.polygon(_star_points(sx, sy, sr, sr * 0.42), fill=DARK, outline=INK, width=3)


def _draw_water(d, cx, cy, s):
    sw = max(6, int(s * 0.028))
    # Water droplet + gentle waves
    pts = [(cx, cy - s * 0.34)]
    for i in range(1, 20):
        ang = math.radians(-10 + i * 10)
        pts.append((cx + s * 0.16 * math.cos(ang), cy - s * 0.06 + s * 0.18 * math.sin(ang)))
    d.polygon([
        (cx, cy - s * 0.34),
        (cx + s * 0.16, cy - s * 0.08),
        (cx + s * 0.14, cy + s * 0.04),
        (cx, cy + s * 0.10),
        (cx - s * 0.14, cy + s * 0.04),
        (cx - s * 0.16, cy - s * 0.08),
    ], fill=LIGHT, outline=INK, width=sw)
    for wy in [cy + s * 0.22, cy + s * 0.34]:
        for k in range(-2, 2):
            x0 = cx + k * s * 0.18
            d.arc([x0, wy - s * 0.06, x0 + s * 0.18, wy + s * 0.08], start=180, end=360, fill=INK, width=sw)


def _draw_fire(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    outer = [
        (cx, cy - s * 0.38),
        (cx + s * 0.20, cy - s * 0.10),
        (cx + s * 0.28, cy + s * 0.12),
        (cx + s * 0.18, cy + s * 0.32),
        (cx, cy + s * 0.36),
        (cx - s * 0.18, cy + s * 0.32),
        (cx - s * 0.28, cy + s * 0.12),
        (cx - s * 0.18, cy - s * 0.12),
    ]
    d.polygon(outer, fill=MID, outline=INK, width=sw)
    inner = [
        (cx, cy - s * 0.14),
        (cx + s * 0.12, cy + s * 0.10),
        (cx + s * 0.08, cy + s * 0.26),
        (cx, cy + s * 0.28),
        (cx - s * 0.08, cy + s * 0.26),
        (cx - s * 0.12, cy + s * 0.10),
    ]
    d.polygon(inner, fill=PAPER, outline=INK, width=max(4, sw - 2))


def _draw_mountain(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    base_y = cy + s * 0.30
    d.polygon([(cx - s * 0.42, base_y), (cx - s * 0.16, cy - s * 0.14), (cx + s * 0.08, base_y)], fill=LIGHT, outline=INK, width=sw)
    d.polygon([(cx - s * 0.02, base_y), (cx + s * 0.24, cy - s * 0.10), (cx + s * 0.42, base_y)], fill=LIGHT, outline=INK, width=sw)
    d.polygon([(cx - s * 0.26, base_y), (cx, cy - s * 0.34), (cx + s * 0.26, base_y)], fill=MID, outline=INK, width=sw)
    # Snow cap
    d.polygon([(cx - s * 0.09, cy - s * 0.12), (cx, cy - s * 0.34), (cx + s * 0.09, cy - s * 0.12), (cx, cy - s * 0.16)], fill=PAPER, outline=INK, width=max(3, sw - 2))


def _draw_stone(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    big = [(cx - s * 0.34, cy + s * 0.22), (cx - s * 0.26, cy - s * 0.14), (cx + s * 0.02, cy - s * 0.26),
           (cx + s * 0.28, cy - s * 0.08), (cx + s * 0.32, cy + s * 0.22)]
    d.polygon(big, fill=LIGHT, outline=INK, width=sw)
    small = [(cx + s * 0.06, cy + s * 0.28), (cx + s * 0.14, cy + s * 0.04), (cx + s * 0.36, cy + s * 0.08), (cx + s * 0.40, cy + s * 0.28)]
    d.polygon(small, fill=MID, outline=INK, width=sw)


def _draw_tree(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    d.rounded_rectangle([cx - s * 0.07, cy + s * 0.02, cx + s * 0.07, cy + s * 0.34], radius=6, fill=DARK, outline=INK, width=sw)
    d.ellipse([cx - s * 0.30, cy - s * 0.22, cx + s * 0.02, cy + s * 0.10], fill=LIGHT, outline=INK, width=sw)
    d.ellipse([cx - s * 0.02, cy - s * 0.22, cx + s * 0.30, cy + s * 0.10], fill=LIGHT, outline=INK, width=sw)
    d.ellipse([cx - s * 0.22, cy - s * 0.38, cx + s * 0.22, cy + s * 0.02], fill=LIGHT, outline=INK, width=sw)


def _draw_field(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    r = s * 0.32
    d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=14, fill=LIGHT, outline=INK, width=sw)
    d.line([cx, cy - r, cx, cy + r], fill=INK, width=sw)
    d.line([cx - r, cy, cx + r, cy], fill=INK, width=sw)
    # Little sprouts in quadrants
    for qx, qy in [(cx - r * 0.5, cy - r * 0.45), (cx + r * 0.5, cy + r * 0.55)]:
        d.line([qx, qy + r * 0.18, qx, qy - r * 0.10], fill=DARK, width=max(4, sw - 2))
        d.ellipse([qx - r * 0.16, qy - r * 0.18, qx, qy - r * 0.02], fill=MID, outline=INK, width=3)
        d.ellipse([qx, qy - r * 0.18, qx + r * 0.16, qy - r * 0.02], fill=MID, outline=INK, width=3)


def _draw_cloud(d, cx, cy, s, with_rain=False):
    sw = max(5, int(s * 0.026))
    oy = -s * 0.08 if with_rain else 0
    d.ellipse([cx - s * 0.36, cy + oy - s * 0.12, cx - s * 0.04, cy + oy + s * 0.18], fill=LIGHT, outline=INK, width=sw)
    d.ellipse([cx + s * 0.04, cy + oy - s * 0.12, cx + s * 0.36, cy + oy + s * 0.18], fill=LIGHT, outline=INK, width=sw)
    d.ellipse([cx - s * 0.22, cy + oy - s * 0.28, cx + s * 0.22, cy + oy + s * 0.14], fill=LIGHT, outline=INK, width=sw)
    d.rectangle([cx - s * 0.24, cy + oy - s * 0.02, cx + s * 0.24, cy + oy + s * 0.17], fill=LIGHT)
    d.line([cx - s * 0.24, cy + oy + s * 0.18, cx + s * 0.24, cy + oy + s * 0.18], fill=INK, width=sw)
    if with_rain:
        for rx in [-0.20, 0.0, 0.20]:
            x0 = cx + rx * s
            d.line([x0, cy + s * 0.18, x0 - s * 0.05, cy + s * 0.33], fill=INK, width=max(5, sw - 1))


def _draw_person(d, cx, cy, s, pose="stand"):
    sw = max(5, int(s * 0.028))
    hr = s * 0.13
    hy = cy - s * 0.24 if pose != "jump" else cy - s * 0.30
    d.ellipse([cx - hr, hy - hr, cx + hr, hy + hr], fill=LIGHT, outline=INK, width=sw)
    # Body
    d.line([cx, hy + hr, cx, hy + hr + s * 0.24], fill=INK, width=sw + 2)
    if pose == "jump":
        d.line([cx, hy + hr + s * 0.06, cx - s * 0.22, hy - s * 0.04], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.06, cx + s * 0.22, hy - s * 0.04], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx - s * 0.18, cy + s * 0.28], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx + s * 0.18, cy + s * 0.28], fill=INK, width=sw)
    elif pose == "run":
        d.line([cx, hy + hr + s * 0.06, cx - s * 0.22, hy + hr + s * 0.16], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.06, cx + s * 0.24, hy + hr - s * 0.02], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx - s * 0.22, cy + s * 0.32], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx + s * 0.20, cy + s * 0.22], fill=INK, width=sw)
    elif pose == "big":
        d.line([cx - s * 0.32, hy + hr + s * 0.08, cx + s * 0.32, hy + hr + s * 0.08], fill=INK, width=sw + 2)
        d.line([cx, hy + hr + s * 0.24, cx - s * 0.24, cy + s * 0.34], fill=INK, width=sw + 2)
        d.line([cx, hy + hr + s * 0.24, cx + s * 0.24, cy + s * 0.34], fill=INK, width=sw + 2)
    else:
        d.line([cx, hy + hr + s * 0.06, cx - s * 0.18, hy + hr + s * 0.20], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.06, cx + s * 0.18, hy + hr + s * 0.20], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx - s * 0.14, cy + s * 0.34], fill=INK, width=sw)
        d.line([cx, hy + hr + s * 0.24, cx + s * 0.14, cy + s * 0.34], fill=INK, width=sw)


def _draw_mouth(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    d.pieslice([cx - s * 0.32, cy - s * 0.24, cx + s * 0.32, cy + s * 0.28], start=0, end=180, fill=DARK, outline=INK, width=sw)
    d.chord([cx - s * 0.20, cy + s * 0.08, cx + s * 0.20, cy + s * 0.28], start=0, end=180, fill=LIGHT, outline=INK, width=3)


def _draw_eye(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    d.arc([cx - s * 0.38, cy - s * 0.22, cx + s * 0.38, cy + s * 0.22], start=195, end=345, fill=INK, width=sw)
    d.arc([cx - s * 0.38, cy - s * 0.22, cx + s * 0.38, cy + s * 0.22], start=15, end=165, fill=INK, width=sw)
    r = s * 0.15
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=MID, outline=INK, width=sw)
    d.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill=INK)
    d.ellipse([cx - r * 0.25, cy - r * 0.55, cx + r * 0.05, cy - r * 0.25], fill=PAPER)


def _draw_ear(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    d.arc([cx - s * 0.22, cy - s * 0.34, cx + s * 0.24, cy + s * 0.34], start=240, end=120, fill=INK, width=sw + 2)
    d.arc([cx - s * 0.12, cy - s * 0.18, cx + s * 0.14, cy + s * 0.18], start=250, end=100, fill=DARK, width=sw)
    # Sound waves
    for wr in [0.28, 0.38]:
        d.arc([cx - s * wr, cy - s * wr * 0.7, cx + s * 0.1, cy + s * wr * 0.7], start=130, end=230, fill=MID, width=max(4, sw - 2))


def _draw_hand(d, cx, cy, s):
    sw = max(5, int(s * 0.024))
    # Palm
    d.rounded_rectangle([cx - s * 0.18, cy - s * 0.04, cx + s * 0.18, cy + s * 0.30], radius=22, fill=LIGHT, outline=INK, width=sw)
    # 4 fingers
    for idx, fx in enumerate([-0.14, -0.05, 0.05, 0.14]):
        fh = 0.24 if idx in (1, 2) else 0.19
        d.rounded_rectangle([cx + fx * s - s * 0.036, cy - fh * s, cx + fx * s + s * 0.036, cy + s * 0.02], radius=10, fill=LIGHT, outline=INK, width=sw)
    # Thumb
    d.rounded_rectangle([cx - s * 0.29, cy + s * 0.02, cx - s * 0.14, cy + s * 0.16], radius=10, fill=LIGHT, outline=INK, width=sw)


def _draw_foot(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    d.ellipse([cx - s * 0.14, cy - s * 0.16, cx + s * 0.14, cy + s * 0.30], fill=LIGHT, outline=INK, width=sw)
    for tx, ty, tr in [(-0.11, -0.24, 0.052), (-0.03, -0.27, 0.042), (0.04, -0.25, 0.038), (0.10, -0.21, 0.033), (0.15, -0.15, 0.028)]:
        d.ellipse([cx + (tx - tr) * s, cy + (ty - tr) * s, cx + (tx + tr) * s, cy + (ty + tr) * s], fill=MID, outline=INK, width=max(3, sw - 2))


def _draw_car(d, cx, cy, s, truck=False):
    sw = max(5, int(s * 0.026))
    if truck:
        d.rounded_rectangle([cx - s * 0.38, cy - s * 0.18, cx + s * 0.08, cy + s * 0.16], radius=10, fill=LIGHT, outline=INK, width=sw)
        d.rounded_rectangle([cx + s * 0.08, cy - s * 0.08, cx + s * 0.38, cy + s * 0.16], radius=10, fill=MID, outline=INK, width=sw)
        d.rounded_rectangle([cx + s * 0.14, cy - s * 0.03, cx + s * 0.32, cy + s * 0.07], radius=5, fill=PAPER, outline=INK, width=3)
    else:
        d.rounded_rectangle([cx - s * 0.36, cy - s * 0.04, cx + s * 0.36, cy + s * 0.18], radius=14, fill=LIGHT, outline=INK, width=sw)
        d.polygon([(cx - s * 0.22, cy - s * 0.04), (cx - s * 0.12, cy - s * 0.22), (cx + s * 0.14, cy - s * 0.22), (cx + s * 0.24, cy - s * 0.04)], fill=MID, outline=INK, width=sw)
        d.polygon([(cx - s * 0.14, cy - s * 0.06), (cx - s * 0.08, cy - s * 0.18), (cx + s * 0.10, cy - s * 0.18), (cx + s * 0.16, cy - s * 0.06)], fill=PAPER, outline=INK, width=3)
    wr = s * 0.10
    for wx in [cx - s * 0.20, cx + s * 0.20]:
        d.ellipse([wx - wr, cy + s * 0.18 - wr, wx + wr, cy + s * 0.18 + wr], fill=DARK, outline=INK, width=sw)
        d.ellipse([wx - wr * 0.4, cy + s * 0.18 - wr * 0.4, wx + wr * 0.4, cy + s * 0.18 + wr * 0.4], fill=PAPER)


def _draw_plane(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    # Side-view cute airplane
    d.ellipse([cx - s * 0.36, cy - s * 0.10, cx + s * 0.36, cy + s * 0.12], fill=LIGHT, outline=INK, width=sw)
    d.polygon([(cx - s * 0.34, cy - s * 0.02), (cx - s * 0.42, cy - s * 0.24), (cx - s * 0.20, cy - s * 0.08)], fill=MID, outline=INK, width=sw)
    d.polygon([(cx - s * 0.06, cy + s * 0.02), (cx + s * 0.10, cy + s * 0.02), (cx - s * 0.04, cy + s * 0.28), (cx - s * 0.16, cy + s * 0.24)], fill=MID, outline=INK, width=sw)
    for wx in [-0.10, 0.04, 0.18]:
        d.ellipse([cx + wx * s - s * 0.035, cy - s * 0.04, cx + wx * s + s * 0.035, cy + s * 0.03], fill=PAPER, outline=INK, width=3)


def _draw_boat(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    d.polygon([(cx - s * 0.34, cy + s * 0.08), (cx + s * 0.34, cy + s * 0.08), (cx + s * 0.22, cy + s * 0.26), (cx - s * 0.22, cy + s * 0.26)], fill=MID, outline=INK, width=sw)
    d.line([cx, cy + s * 0.08, cx, cy - s * 0.32], fill=INK, width=sw)
    d.polygon([(cx, cy - s * 0.30), (cx + s * 0.26, cy + s * 0.02), (cx, cy + s * 0.02)], fill=LIGHT, outline=INK, width=sw)
    d.polygon([(cx - s * 0.02, cy - s * 0.22), (cx - s * 0.20, cy + s * 0.02), (cx - s * 0.02, cy + s * 0.02)], fill=PAPER, outline=INK, width=sw)


def _draw_train(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    d.rounded_rectangle([cx - s * 0.34, cy - s * 0.12, cx + s * 0.30, cy + s * 0.18], radius=10, fill=LIGHT, outline=INK, width=sw)
    d.rounded_rectangle([cx - s * 0.34, cy - s * 0.26, cx - s * 0.06, cy + s * 0.18], radius=8, fill=MID, outline=INK, width=sw)
    d.rectangle([cx + s * 0.12, cy - s * 0.28, cx + s * 0.24, cy - s * 0.12], fill=DARK, outline=INK, width=sw)
    d.rectangle([cx - s * 0.28, cy - s * 0.20, cx - s * 0.12, cy - s * 0.06], fill=PAPER, outline=INK, width=3)
    for wx in [-0.22, 0.0, 0.20]:
        wr = s * 0.08
        d.ellipse([cx + wx * s - wr, cy + s * 0.20 - wr, cx + wx * s + wr, cy + s * 0.20 + wr], fill=DARK, outline=INK, width=sw)


def _draw_fish(d, cx, cy, s, whale=False):
    sw = max(5, int(s * 0.025))
    if whale:
        d.ellipse([cx - s * 0.34, cy - s * 0.12, cx + s * 0.24, cy + s * 0.24], fill=MID, outline=INK, width=sw)
        d.polygon([(cx + s * 0.18, cy + s * 0.06), (cx + s * 0.40, cy - s * 0.10), (cx + s * 0.38, cy + s * 0.18)], fill=MID, outline=INK, width=sw)
        # Water spout
        d.line([cx - s * 0.08, cy - s * 0.12, cx - s * 0.08, cy - s * 0.30], fill=INK, width=max(4, sw - 1))
        d.arc([cx - s * 0.22, cy - s * 0.36, cx - s * 0.08, cy - s * 0.20], start=180, end=360, fill=INK, width=max(4, sw - 1))
        d.arc([cx - s * 0.08, cy - s * 0.36, cx + s * 0.06, cy - s * 0.20], start=180, end=360, fill=INK, width=max(4, sw - 1))
        d.ellipse([cx - s * 0.22, cy + s * 0.01, cx - s * 0.16, cy + s * 0.07], fill=INK)
    else:
        d.ellipse([cx - s * 0.30, cy - s * 0.18, cx + s * 0.18, cy + s * 0.18], fill=LIGHT, outline=INK, width=sw)
        d.polygon([(cx + s * 0.14, cy), (cx + s * 0.38, cy - s * 0.18), (cx + s * 0.38, cy + s * 0.18)], fill=MID, outline=INK, width=sw)
        d.ellipse([cx - s * 0.18, cy - s * 0.05, cx - s * 0.11, cy + s * 0.02], fill=INK)


def _draw_door(d, cx, cy, s, opened=False):
    sw = max(5, int(s * 0.025))
    d.rounded_rectangle([cx - s * 0.24, cy - s * 0.34, cx + s * 0.24, cy + s * 0.34], radius=10, fill=LIGHT if not opened else PAPER, outline=INK, width=sw)
    if opened:
        d.polygon([(cx - s * 0.24, cy - s * 0.34), (cx + s * 0.08, cy - s * 0.26), (cx + s * 0.08, cy + s * 0.26), (cx - s * 0.24, cy + s * 0.34)], fill=LIGHT, outline=INK, width=sw)
        d.ellipse([cx - s * 0.02, cy - s * 0.03, cx + s * 0.04, cy + s * 0.03], fill=INK)
    else:
        d.line([cx, cy - s * 0.34, cx, cy + s * 0.34], fill=INK, width=sw)
        d.ellipse([cx - s * 0.08, cy - s * 0.03, cx - s * 0.02, cy + s * 0.03], fill=INK)
        d.ellipse([cx + s * 0.02, cy - s * 0.03, cx + s * 0.08, cy + s * 0.03], fill=INK)


def _draw_box(d, cx, cy, s, opened=False):
    sw = max(5, int(s * 0.025))
    d.rounded_rectangle([cx - s * 0.28, cy - s * 0.12, cx + s * 0.28, cy + s * 0.30], radius=10, fill=LIGHT, outline=INK, width=sw)
    if opened:
        d.polygon([(cx - s * 0.28, cy - s * 0.12), (cx - s * 0.38, cy - s * 0.28), (cx - s * 0.02, cy - s * 0.22), (cx, cy - s * 0.12)], fill=MID, outline=INK, width=sw)
        d.polygon([(cx + s * 0.28, cy - s * 0.12), (cx + s * 0.38, cy - s * 0.28), (cx + s * 0.02, cy - s * 0.22), (cx, cy - s * 0.12)], fill=MID, outline=INK, width=sw)
        d.polygon(_star_points(cx, cy - s * 0.26, s * 0.09, s * 0.04), fill=DARK, outline=INK, width=3)
    else:
        d.rectangle([cx - s * 0.06, cy - s * 0.12, cx + s * 0.06, cy + s * 0.30], fill=MID, outline=INK, width=3)
        d.rectangle([cx - s * 0.32, cy - s * 0.24, cx + s * 0.32, cy - s * 0.10], fill=LIGHT, outline=INK, width=sw)


def _draw_hammer(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    d.rounded_rectangle([cx - s * 0.06, cy - s * 0.12, cx + s * 0.06, cy + s * 0.34], radius=8, fill=LIGHT, outline=INK, width=sw)
    d.rounded_rectangle([cx - s * 0.26, cy - s * 0.28, cx + s * 0.26, cy - s * 0.08], radius=10, fill=DARK, outline=INK, width=sw)


def _draw_wrench(d, cx, cy, s):
    sw = max(5, int(s * 0.025))
    d.rounded_rectangle([cx - s * 0.06, cy - s * 0.10, cx + s * 0.06, cy + s * 0.34], radius=8, fill=MID, outline=INK, width=sw)
    r = s * 0.16
    d.ellipse([cx - r, cy - s * 0.16 - r, cx + r, cy - s * 0.16 + r], fill=MID, outline=INK, width=sw)
    d.rectangle([cx - r * 0.45, cy - s * 0.34, cx + r * 0.45, cy - s * 0.16], fill=PAPER)
    d.line([cx - r * 0.45, cy - s * 0.30, cx - r * 0.45, cy - s * 0.16], fill=INK, width=sw)
    d.line([cx + r * 0.45, cy - s * 0.30, cx + r * 0.45, cy - s * 0.16], fill=INK, width=sw)
    d.line([cx - r * 0.45, cy - s * 0.16, cx + r * 0.45, cy - s * 0.16], fill=INK, width=sw)


def _draw_wheel(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    r = s * 0.32
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DARK, outline=INK, width=sw)
    d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62], fill=LIGHT, outline=INK, width=sw)
    for i in range(6):
        ang = math.radians(i * 60)
        d.line([cx, cy, cx + r * 0.60 * math.cos(ang), cy + r * 0.60 * math.sin(ang)], fill=INK, width=max(4, sw - 1))
    d.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22], fill=PAPER, outline=INK, width=sw)


def _draw_arrow(d, cx, cy, s, direction="up"):
    sw = max(5, int(s * 0.026))
    if direction == "up":
        pts = [(cx, cy - s * 0.34), (cx + s * 0.28, cy - s * 0.02), (cx + s * 0.12, cy - s * 0.02),
               (cx + s * 0.12, cy + s * 0.32), (cx - s * 0.12, cy + s * 0.32), (cx - s * 0.12, cy - s * 0.02), (cx - s * 0.28, cy - s * 0.02)]
    elif direction == "down":
        pts = [(cx, cy + s * 0.34), (cx + s * 0.28, cy + s * 0.02), (cx + s * 0.12, cy + s * 0.02),
               (cx + s * 0.12, cy - s * 0.32), (cx - s * 0.12, cy - s * 0.32), (cx - s * 0.12, cy + s * 0.02), (cx - s * 0.28, cy + s * 0.02)]
    else:
        pts = [(cx + s * 0.34, cy), (cx + s * 0.02, cy - s * 0.26), (cx + s * 0.02, cy - s * 0.11),
               (cx - s * 0.32, cy - s * 0.11), (cx - s * 0.32, cy + s * 0.11), (cx + s * 0.02, cy + s * 0.11), (cx + s * 0.02, cy + s * 0.26)]
    d.polygon(pts, fill=LIGHT, outline=INK, width=sw)


def _draw_happy_face(d, cx, cy, s, glasses=False, bow=False):
    sw = max(5, int(s * 0.026))
    r = s * 0.30
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIGHT, outline=INK, width=sw)
    er = r * 0.11
    d.ellipse([cx - r * 0.35 - er, cy - r * 0.18 - er, cx - r * 0.35 + er, cy - r * 0.18 + er], fill=INK)
    d.ellipse([cx + r * 0.35 - er, cy - r * 0.18 - er, cx + r * 0.35 + er, cy - r * 0.18 + er], fill=INK)
    d.arc([cx - r * 0.42, cy - r * 0.05, cx + r * 0.42, cy + r * 0.50], start=15, end=165, fill=INK, width=sw)
    if glasses:
        gr = r * 0.28
        d.ellipse([cx - r * 0.38 - gr, cy - r * 0.18 - gr, cx - r * 0.38 + gr, cy - r * 0.18 + gr], outline=INK, width=max(4, sw - 1))
        d.ellipse([cx + r * 0.38 - gr, cy - r * 0.18 - gr, cx + r * 0.38 + gr, cy - r * 0.18 + gr], outline=INK, width=max(4, sw - 1))
        d.line([cx - r * 0.10, cy - r * 0.18, cx + r * 0.10, cy - r * 0.18], fill=INK, width=max(4, sw - 1))
    if bow:
        d.polygon([(cx, cy - r), (cx - r * 0.45, cy - r * 1.28), (cx - r * 0.45, cy - r * 0.78)], fill=MID, outline=INK, width=4)
        d.polygon([(cx, cy - r), (cx + r * 0.45, cy - r * 1.28), (cx + r * 0.45, cy - r * 0.78)], fill=MID, outline=INK, width=4)
        d.ellipse([cx - r * 0.12, cy - r * 1.12, cx + r * 0.12, cy - r * 0.88], fill=DARK, outline=INK, width=3)


def _draw_stop_sign(d, cx, cy, s):
    sw = max(5, int(s * 0.026))
    r = s * 0.32
    pts = []
    for i in range(8):
        ang = math.radians(22.5 + i * 45)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=DARK, outline=INK, width=sw)
    r2 = r * 0.82
    pts2 = [(cx + r2 * math.cos(math.radians(22.5 + i * 45)), cy + r2 * math.sin(math.radians(22.5 + i * 45))) for i in range(8)]
    d.polygon(pts2, outline=PAPER, width=max(4, sw - 2))
    # Horizontal bar inside
    d.rounded_rectangle([cx - r * 0.48, cy - r * 0.14, cx + r * 0.48, cy + r * 0.14], radius=6, fill=PAPER)


def _draw_color_badge(d, cx, cy, s, pattern="solid"):
    sw = max(5, int(s * 0.026))
    r = s * 0.28
    # Paint palette / droplet with distinct E-Ink grayscale texture
    fill_map = {"red": DARK, "blue": MID, "yellow": LIGHT, "green": 175, "purple": 115}
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill_map.get(pattern, LIGHT), outline=INK, width=sw)
    # Cute glossy highlight
    d.arc([cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72], start=200, end=260, fill=PAPER, width=max(5, sw))


def _draw_icon(d, key, cx, cy, s):
    """Draw a named icon or illustration centered at (cx, cy) within square size s."""
    sw = max(5, int(s * 0.026))
    if key in ("cn_001", "en_016", "sun"):
        _draw_sun(d, cx, cy, s)
    elif key in ("cn_002", "en_017", "moon"):
        _draw_moon(d, cx, cy, s)
    elif key in ("cn_003", "water"):
        _draw_water(d, cx, cy, s)
    elif key in ("cn_004", "fire"):
        _draw_fire(d, cx, cy, s)
    elif key in ("cn_005", "mountain"):
        _draw_mountain(d, cx, cy, s)
    elif key in ("cn_006", "stone"):
        _draw_stone(d, cx, cy, s)
    elif key in ("cn_007", "tree"):
        _draw_tree(d, cx, cy, s)
    elif key in ("cn_008", "field"):
        _draw_field(d, cx, cy, s)
    elif key in ("cn_009", "cloud"):
        _draw_cloud(d, cx, cy, s, with_rain=False)
    elif key in ("cn_010", "en_018", "rain"):
        _draw_cloud(d, cx, cy, s, with_rain=True)
    elif key in ("cn_011", "person"):
        _draw_person(d, cx, cy, s, "stand")
    elif key in ("cn_012", "mouth"):
        _draw_mouth(d, cx, cy, s)
    elif key in ("cn_013", "eye"):
        _draw_eye(d, cx, cy, s)
    elif key in ("cn_014", "ear"):
        _draw_ear(d, cx, cy, s)
    elif key in ("cn_015", "en_005", "hand"):
        _draw_hand(d, cx, cy, s)
    elif key in ("cn_016", "foot"):
        _draw_foot(d, cx, cy, s)
    elif key == "cn_017":  # 大
        _draw_person(d, cx, cy, s, "big")
    elif key == "cn_018":  # 小
        d.ellipse([cx - s * 0.28, cy - s * 0.14, cx - s * 0.02, cy + s * 0.12], fill=LIGHT, outline=INK, width=sw)
        d.ellipse([cx + s * 0.10, cy + s * 0.02, cx + s * 0.22, cy + s * 0.14], fill=DARK, outline=INK, width=sw)
    elif key == "cn_019":  # 上
        _draw_arrow(d, cx, cy, s, "up")
    elif key == "cn_020":  # 下
        _draw_arrow(d, cx, cy, s, "down")
    elif key == "cn_021":  # 多
        for dx, dy in [(-0.20, -0.14), (0.0, -0.18), (0.20, -0.14), (-0.12, 0.10), (0.12, 0.10)]:
            draw_shape_token(d, "star", cx + dx * s, cy + dy * s, s * 0.26)
    elif key == "cn_022":  # 少
        draw_shape_token(d, "star", cx, cy, s * 0.34)
    elif key == "cn_023":  # 车
        _draw_car(d, cx, cy, s, truck=False)
    elif key in ("cn_024", "en_001", "en_009", "plane"):
        _draw_plane(d, cx, cy, s)
    elif key == "cn_025":  # 门
        _draw_door(d, cx, cy, s, opened=False)
    elif key == "cn_026":  # 工
        _draw_hammer(d, cx - s * 0.12, cy, s * 0.85)
        _draw_wrench(d, cx + s * 0.16, cy, s * 0.85)
    elif key == "cn_027":  # 力 (dumbbell)
        d.rounded_rectangle([cx - s * 0.24, cy - s * 0.04, cx + s * 0.24, cy + s * 0.04], radius=4, fill=MID, outline=INK, width=sw)
        d.rounded_rectangle([cx - s * 0.34, cy - s * 0.18, cx - s * 0.20, cy + s * 0.18], radius=8, fill=DARK, outline=INK, width=sw)
        d.rounded_rectangle([cx + s * 0.20, cy - s * 0.18, cx + s * 0.34, cy + s * 0.18], radius=8, fill=DARK, outline=INK, width=sw)
    elif key in ("cn_028", "en_026"):  # 开 / open
        _draw_door(d, cx, cy, s, opened=True)
    elif key == "cn_029":  # 一
        d.rounded_rectangle([cx - s * 0.32, cy - s * 0.05, cx + s * 0.32, cy + s * 0.05], radius=10, fill=DARK, outline=INK, width=sw)
    elif key == "cn_030":  # 十
        d.rounded_rectangle([cx - s * 0.30, cy - s * 0.05, cx + s * 0.30, cy + s * 0.05], radius=8, fill=DARK, outline=INK, width=sw)
        d.rounded_rectangle([cx - s * 0.05, cy - s * 0.30, cx + s * 0.05, cy + s * 0.30], radius=8, fill=DARK, outline=INK, width=sw)
    elif key == "en_002":  # box
        _draw_box(d, cx, cy, s, opened=False)
    elif key in ("en_003", "en_007"):  # fix / wrench
        _draw_wrench(d, cx, cy, s)
    elif key == "en_004":  # go
        _draw_arrow(d, cx, cy, s, "right")
    elif key == "en_006":  # hammer
        _draw_hammer(d, cx, cy, s)
    elif key == "en_008":  # wheel
        _draw_wheel(d, cx, cy, s)
    elif key == "en_010":  # truck
        _draw_car(d, cx, cy, s, truck=True)
    elif key == "en_011":  # boat
        _draw_boat(d, cx, cy, s)
    elif key == "en_012":  # train
        _draw_train(d, cx, cy, s)
    elif key == "en_013":  # fish
        _draw_fish(d, cx, cy, s, whale=False)
    elif key == "en_014":  # whale
        _draw_fish(d, cx, cy, s, whale=True)
    elif key in ("en_015", "star"):
        draw_shape_token(d, "star", cx, cy, s * 0.85)
    elif key == "en_019":
        _draw_color_badge(d, cx, cy, s, "red")
    elif key == "en_020":
        _draw_color_badge(d, cx, cy, s, "blue")
    elif key == "en_021":
        _draw_color_badge(d, cx, cy, s, "yellow")
    elif key == "en_022":
        _draw_color_badge(d, cx, cy, s, "green")
    elif key == "en_023":
        _draw_color_badge(d, cx, cy, s, "purple")
    elif key == "en_024":  # jump
        _draw_person(d, cx, cy, s, "jump")
    elif key == "en_025":  # run
        _draw_person(d, cx, cy, s, "run")
    elif key == "en_027":  # stop
        _draw_stop_sign(d, cx, cy, s)
    elif key == "en_028":  # dad
        _draw_happy_face(d, cx, cy, s, glasses=True)
    elif key == "en_029":  # mom
        _draw_happy_face(d, cx, cy, s, bow=True)
    elif key == "en_030":  # happy
        _draw_happy_face(d, cx, cy, s)
    # ---- Home UI Icons ----
    elif key == "icon_sprout":
        d.line([cx, cy + s * 0.30, cx, cy - s * 0.06], fill=INK, width=sw + 2)
        d.ellipse([cx - s * 0.34, cy - s * 0.32, cx, cy - s * 0.02], fill=LIGHT, outline=INK, width=sw)
        d.ellipse([cx, cy - s * 0.32, cx + s * 0.34, cy - s * 0.02], fill=MID, outline=INK, width=sw)
        d.arc([cx - s * 0.24, cy + s * 0.22, cx + s * 0.24, cy + s * 0.42], start=180, end=360, fill=INK, width=sw)
    elif key == "icon_cn":  # Open book
        d.polygon([(cx, cy - s * 0.20), (cx - s * 0.34, cy - s * 0.26), (cx - s * 0.34, cy + s * 0.22), (cx, cy + s * 0.28)], fill=LIGHT, outline=INK, width=sw)
        d.polygon([(cx, cy - s * 0.20), (cx + s * 0.34, cy - s * 0.26), (cx + s * 0.34, cy + s * 0.22), (cx, cy + s * 0.28)], fill=PAPER, outline=INK, width=sw)
        for ly in [-0.08, 0.04, 0.14]:
            d.line([cx + s * 0.08, cy + ly * s, cx + s * 0.26, cy + ly * s], fill=DARK, width=max(3, sw - 2))
    elif key == "icon_en":  # Speech globe / Aa bubble
        d.rounded_rectangle([cx - s * 0.34, cy - s * 0.26, cx + s * 0.34, cy + s * 0.18], radius=24, fill=LIGHT, outline=INK, width=sw)
        d.polygon([(cx - s * 0.14, cy + s * 0.18), (cx - s * 0.24, cy + s * 0.34), (cx + s * 0.02, cy + s * 0.18)], fill=LIGHT, outline=INK, width=sw)
        d.line([cx - s * 0.12, cy + s * 0.18, cx, cy + s * 0.18], fill=LIGHT, width=sw + 2)
        # Stylized 'A'
        d.line([cx - s * 0.14, cy + s * 0.08, cx, cy - s * 0.16], fill=INK, width=sw)
        d.line([cx + s * 0.14, cy + s * 0.08, cx, cy - s * 0.16], fill=INK, width=sw)
        d.line([cx - s * 0.08, cy, cx + s * 0.08, cy], fill=INK, width=sw)
    elif key == "icon_math":  # Abacus
        d.rounded_rectangle([cx - s * 0.32, cy - s * 0.30, cx + s * 0.32, cy + s * 0.30], radius=12, fill=PAPER, outline=INK, width=sw)
        for ry in [-0.14, 0.0, 0.14]:
            d.line([cx - s * 0.30, cy + ry * s, cx + s * 0.30, cy + ry * s], fill=DARK, width=max(3, sw - 2))
            for bx in [-0.16, -0.02, 0.14]:
                br = s * 0.055
                d.ellipse([cx + bx * s - br, cy + ry * s - br, cx + bx * s + br, cy + ry * s + br], fill=MID, outline=INK, width=3)
    elif key == "icon_safety":  # Shield
        pts = [(cx, cy - s * 0.32), (cx + s * 0.28, cy - s * 0.20), (cx + s * 0.24, cy + s * 0.10), (cx, cy + s * 0.34), (cx - s * 0.24, cy + s * 0.10), (cx - s * 0.28, cy - s * 0.20)]
        d.polygon(pts, fill=LIGHT, outline=INK, width=sw)
        d.line([cx - s * 0.10, cy, cx - s * 0.02, cy + s * 0.10], fill=INK, width=sw + 1)
        d.line([cx - s * 0.02, cy + s * 0.10, cx + s * 0.14, cy - s * 0.10], fill=INK, width=sw + 1)
    elif key == "icon_science":  # Rocket / planet
        d.ellipse([cx - s * 0.22, cy - s * 0.22, cx + s * 0.22, cy + s * 0.22], fill=LIGHT, outline=INK, width=sw)
        d.arc([cx - s * 0.38, cy - s * 0.10, cx + s * 0.38, cy + s * 0.12], start=340, end=200, fill=INK, width=sw)
    elif key == "icon_stats":  # Bar chart
        d.line([cx - s * 0.32, cy + s * 0.26, cx + s * 0.32, cy + s * 0.26], fill=INK, width=sw)
        d.rounded_rectangle([cx - s * 0.24, cy + s * 0.04, cx - s * 0.10, cy + s * 0.26], radius=4, fill=LIGHT, outline=INK, width=sw)
        d.rounded_rectangle([cx - s * 0.07, cy - s * 0.10, cx + s * 0.07, cy + s * 0.26], radius=4, fill=MID, outline=INK, width=sw)
        d.rounded_rectangle([cx + s * 0.10, cy - s * 0.24, cx + s * 0.24, cy + s * 0.26], radius=4, fill=DARK, outline=INK, width=sw)
    elif key == "icon_explore":  # Compass / Discovery box
        r = s * 0.32
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIGHT, outline=INK, width=sw)
        d.polygon([(cx, cy - r * 0.68), (cx + r * 0.24, cy), (cx, cy + r * 0.68), (cx - r * 0.24, cy)], fill=PAPER, outline=INK, width=sw)
        d.polygon([(cx, cy - r * 0.68), (cx + r * 0.24, cy), (cx - r * 0.24, cy)], fill=DARK, outline=INK, width=sw)
        d.ellipse([cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12], fill=PAPER, outline=INK, width=3)
    elif key == "icon_settings":  # Gear
        draw_shape_token(d, "gear", cx, cy, s * 0.78)
    elif key == "icon_trophy":
        d.rounded_rectangle([cx - s * 0.22, cy - s * 0.26, cx + s * 0.22, cy + s * 0.08], radius=24, fill=LIGHT, outline=INK, width=sw)
        d.line([cx, cy + s * 0.08, cx, cy + s * 0.24], fill=INK, width=sw + 2)
        d.rounded_rectangle([cx - s * 0.18, cy + s * 0.24, cx + s * 0.18, cy + s * 0.32], radius=6, fill=MID, outline=INK, width=sw)
        draw_shape_token(d, "star", cx, cy - s * 0.10, s * 0.26)
    else:
        draw_shape_token(d, "star", cx, cy, s * 0.72)


def render_illustration(key, width, height):
    """Return an 'L' mode PIL Image (width x height) with crisp anti-aliased artwork.
    If assets/illustrations/<key>.png exists, loads and fits it instead.
    """
    custom_path = CUSTOM_ILLUST_DIR / f"{key}.png"
    if custom_path.exists():
        im = Image.open(custom_path).convert("L")
        canvas = Image.new("L", (width, height), PAPER)
        im.thumbnail((width, height), Image.Resampling.LANCZOS)
        canvas.paste(im, ((width - im.width) // 2, (height - im.height) // 2))
        return canvas

    scale = 2
    cw, ch = width * scale, height * scale
    canvas = Image.new("L", (cw, ch), PAPER)
    d = ImageDraw.Draw(canvas)
    s = min(cw, ch) * 0.94
    _draw_icon(d, key, cw // 2, ch // 2, s)
    return canvas.resize((width, height), Image.Resampling.LANCZOS)
