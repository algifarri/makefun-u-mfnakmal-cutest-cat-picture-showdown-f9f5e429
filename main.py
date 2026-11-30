# SPDX-License-Identifier: MIT
"""Cutest Cat Picture Showdown — procedural cat picture generator.

Deterministic, stdlib-only (Python 3.13). Draws one 1024x1024 picture of
Mochi, a cream kitten peeking out of a teal teacup with steam curling into
little hearts, a yarn ball beside the cup, and writes it to
/output/entry.png (or ./output/entry.png when /output is unavailable).

No network, no external files, no randomness beyond a fixed seed.
"""

import math
import os
import random
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- palette
PEACH_TOP = (255, 214, 170)
PEACH_BOTTOM = (255, 240, 214)
SUN = (255, 236, 180)
WOOD = (198, 142, 92)
WOOD_DARK = (172, 116, 70)
TEAL = (72, 164, 168)
TEAL_DARK = (52, 130, 134)
TEAL_LIGHT = (96, 188, 190)
TEA = (146, 96, 52)
CREAM = (255, 236, 205)
CREAM_SHADE = (243, 212, 168)
FUR_STRIPE = (238, 178, 118)
PINK_INNER = (255, 170, 180)
NOSE = (232, 118, 128)
BLUSH = (255, 170, 165)
IRIS = (214, 138, 42)
PUPIL = (40, 26, 18)
BROWN = (90, 60, 40)
CORAL = (232, 110, 110)
CORAL_DARK = (200, 82, 82)
WHITE = (255, 255, 255)
PILL = (255, 251, 240)


class Canvas:
    """Simple RGB canvas with alpha-blended primitives."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.buf = bytearray(width * height * 3)

    def blend(self, x, y, color, alpha=255):
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        if alpha >= 255:
            i = (y * self.width + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]
            return
        i = (y * self.width + x) * 3
        a = alpha / 255.0
        self.buf[i] = int(self.buf[i] * (1 - a) + color[0] * a)
        self.buf[i + 1] = int(self.buf[i + 1] * (1 - a) + color[1] * a)
        self.buf[i + 2] = int(self.buf[i + 2] * (1 - a) + color[2] * a)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(max(0, y0), min(self.height, y1)):
            for x in range(max(0, x0), min(self.width, x1)):
                self.blend(x, y, color, alpha)

    def hline(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= self.height:
            return
        for x in range(max(0, x0), min(self.width, x1 + 1)):
            self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for y in range(max(0, cy - ry), min(self.height, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.hline(cx - dx, cx + dx, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def annulus(self, cx, cy, r_out, r_in, color, alpha=255):
        for y in range(max(0, cy - r_out), min(self.height, cy + r_out + 1)):
            dy = (y - cy) / r_out
            outer = int(r_out * math.sqrt(max(0.0, 1.0 - dy * dy)))
            dy_in = (y - cy) / r_in if r_in else 0
            inner = int(r_in * math.sqrt(max(0.0, 1.0 - dy_in * dy_in))) if abs(y - cy) < r_in else 0
            self.hline(cx - outer, cx - inner, y, color, alpha)
            self.hline(cx + inner, cx + outer, y, color, alpha)

    def polygon(self, points, color, alpha=255):
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.height, max(ys) + 1)):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.hline(int(xs[j]), int(xs[j + 1]), y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist))
        r = max(1, width // 2)
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.circle(x, y, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=255):
        steps = max(8, int(r * abs(a1 - a0) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (int(cx + r * math.cos(a)), int(cy + r * math.sin(a)))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def heart(self, cx, cy, s, color, alpha=255):
        self.circle(cx - s // 2, cy - s // 4, s // 2, color, alpha)
        self.circle(cx + s // 2, cy - s // 4, s // 2, color, alpha)
        self.polygon(
            [(cx - s, cy - s // 6), (cx + s, cy - s // 6), (cx, cy + s)],
            color, alpha,
        )

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.fill_rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.fill_rect(x0, y0 + r, x1, y1 - r, color, alpha)
        self.circle(x0 + r, y0 + r, r, color, alpha)
        self.circle(x1 - r, y0 + r, r, color, alpha)
        self.circle(x0 + r, y1 - r, r, color, alpha)
        self.circle(x1 - r, y1 - r, r, color, alpha)


# ------------------------------------------------------------- tiny 5x7 font
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(canvas, text, x, y, scale, color):
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    canvas.fill_rect(
                        cx + col_i * scale, y + row_i * scale,
                        cx + (col_i + 1) * scale, y + (row_i + 1) * scale,
                        color,
                    )
        cx += 6 * scale


def text_width(text, scale):
    return (6 * len(text) - 1) * scale


# ------------------------------------------------------------------- drawing
def draw(canvas):
    rng = random.Random(20261130)
    w, h = canvas.width, canvas.height

    # Background: warm vertical gradient.
    for y in range(h):
        t = y / (h - 1)
        r = int(PEACH_TOP[0] + (PEACH_BOTTOM[0] - PEACH_TOP[0]) * t)
        g = int(PEACH_TOP[1] + (PEACH_BOTTOM[1] - PEACH_TOP[1]) * t)
        b = int(PEACH_TOP[2] + (PEACH_BOTTOM[2] - PEACH_TOP[2]) * t)
        canvas.hline(0, w - 1, y, (r, g, b))

    # Sun glow, top left.
    for r in range(220, 0, -1):
        canvas.circle(180, 150, r, SUN, alpha=max(0, 46 - r // 6))

    # Soft bokeh dots.
    bokeh = [
        (120, 420, 26, (255, 255, 255), 46), (900, 220, 34, (255, 220, 150), 52),
        (860, 480, 20, (255, 255, 255), 40), (150, 660, 30, (255, 200, 170), 44),
        (940, 640, 24, (255, 255, 255), 38), (60, 250, 18, (255, 230, 180), 48),
        (700, 120, 16, (255, 255, 255), 42), (330, 90, 14, (255, 210, 160), 44),
    ]
    for x, y, r, col, a in bokeh:
        canvas.circle(x, y, r, col, alpha=a)

    # Wooden table.
    canvas.fill_rect(0, 800, w, h, WOOD)
    for y in (838, 884, 936, 982):
        canvas.hline(0, w - 1, y, WOOD_DARK, alpha=120)
        canvas.hline(0, w - 1, y + 1, WOOD_DARK, alpha=70)

    # Kitten tail curling out of the cup (behind the cup).
    canvas.arc(700, 760, 110, -1.2, 0.9, 34, CREAM_SHADE)
    canvas.arc(700, 760, 110, -1.2, 0.9, 26, CREAM)
    canvas.circle(796, 700, 15, CREAM)

    # Saucer.
    canvas.ellipse(512, 884, 305, 52, TEAL_DARK)
    canvas.ellipse(512, 878, 305, 52, TEAL_LIGHT)
    canvas.ellipse(512, 874, 282, 44, TEAL)

    # Teacup handle (right side).
    canvas.annulus(742, 706, 78, 50, TEAL_DARK)
    canvas.annulus(742, 706, 72, 50, TEAL)

    # Teacup body.
    canvas.polygon([(302, 606), (722, 606), (688, 836), (336, 836)], TEAL)
    canvas.ellipse(512, 836, 176, 38, TEAL)
    # Cup shading on the left.
    canvas.polygon([(302, 606), (392, 606), (372, 836), (336, 836)], TEAL_DARK, alpha=90)
    # Cup rim + tea inside.
    canvas.ellipse(512, 606, 212, 34, TEAL_LIGHT)
    canvas.ellipse(512, 606, 198, 28, TEA)

    # Steam rising behind the kitten, curling into hearts.
    for base_x, phase in ((392, 0.0), (512, 1.1), (632, 2.2)):
        prev = None
        for i in range(61):
            t = i / 60
            y = int(600 - t * 380)
            x = int(base_x + 26 * math.sin(t * 5.2 + phase))
            if prev is not None:
                canvas.thick_line(prev[0], prev[1], x, y, 14, WHITE, alpha=78)
            prev = (x, y)
    canvas.heart(392, 196, 26, (255, 178, 186), alpha=210)
    canvas.heart(512, 158, 32, (255, 178, 186), alpha=225)
    canvas.heart(632, 202, 24, (255, 178, 186), alpha=205)

    # Kitten body peeking over the rim.
    canvas.ellipse(512, 600, 150, 74, CREAM)

    # Ears (behind the head).
    canvas.polygon([(386, 318), (332, 176), (478, 262)], CREAM)
    canvas.polygon([(638, 318), (692, 176), (546, 262)], CREAM)
    canvas.polygon([(398, 296), (362, 208), (452, 262)], PINK_INNER)
    canvas.polygon([(626, 296), (662, 208), (572, 262)], PINK_INNER)

    # Head.
    canvas.circle(512, 432, 186, CREAM)
    # Cheek shading at the bottom of the head.
    canvas.ellipse(512, 560, 150, 46, CREAM_SHADE, alpha=70)

    # Forehead tabby stripes.
    for dx in (-58, 0, 58):
        canvas.thick_line(512 + dx - 12, 268, 512 + dx + 12, 296, 12, FUR_STRIPE, alpha=170)
    # Fur speckles (deterministic).
    for _ in range(1500):
        ang = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.uniform(0, 1)) * 178
        x = int(512 + rr * math.cos(ang))
        y = int(432 + rr * math.sin(ang) * 0.96)
        col = CREAM_SHADE if rng.random() < 0.5 else (255, 246, 226)
        canvas.blend(x, y, col, alpha=26)

    # Eyes: big, amber, looking up with hope.
    for ex in (436, 588):
        canvas.ellipse(ex, 428, 56, 62, WHITE)
        canvas.circle(ex, 432, 36, IRIS)
        canvas.ellipse(ex, 436, 17, 30, PUPIL)
        canvas.circle(ex - 12, 414, 11, WHITE)
        canvas.circle(ex + 10, 448, 5, WHITE)
        # Upper lash line.
        canvas.arc(ex, 428, 58, math.pi * 1.08, math.pi * 1.92, 7, (120, 84, 60), alpha=200)

    # Blush.
    canvas.ellipse(372, 520, 34, 20, BLUSH, alpha=130)
    canvas.ellipse(652, 520, 34, 20, BLUSH, alpha=130)

    # Nose + mouth.
    canvas.polygon([(496, 500), (528, 500), (512, 520)], NOSE)
    canvas.arc(500, 524, 16, 0.15, math.pi * 0.85, 5, BROWN, alpha=210)
    canvas.arc(524, 524, 16, math.pi * 0.15, math.pi * 0.85, 5, BROWN, alpha=210)

    # Whiskers.
    for side in (-1, 1):
        for dy, tilt in ((-18, -16), (0, -4), (18, 8)):
            canvas.thick_line(
                512 + side * 96, 500 + dy,
                512 + side * 196, 486 + dy + tilt,
                3, (150, 110, 80), alpha=150,
            )

    # Paws draped over the cup rim.
    for px in (424, 600):
        canvas.ellipse(px, 612, 52, 34, CREAM)
        canvas.ellipse(px, 606, 52, 30, (255, 244, 222))
        for toe in (-18, 0, 18):
            canvas.thick_line(px + toe, 626, px + toe, 642, 3, CREAM_SHADE, alpha=180)

    # Yarn ball with a loose thread.
    canvas.circle(838, 902, 62, CORAL)
    canvas.circle(838, 902, 62, CORAL_DARK, alpha=0)
    canvas.arc(838, 902, 46, 0.2, 2.6, 6, CORAL_DARK, alpha=160)
    canvas.arc(838, 902, 30, 2.8, 5.4, 6, CORAL_DARK, alpha=160)
    canvas.arc(838, 902, 58, 3.4, 5.8, 5, (255, 170, 170), alpha=150)
    canvas.circle(824, 884, 7, (255, 190, 190), alpha=180)
    # Loose thread curving back to the cup.
    prev = None
    for i in range(41):
        t = i / 40
        x = int(790 - t * 130)
        y = int(930 + 26 * math.sin(t * 4.0) - t * 40)
        if prev is not None:
            canvas.thick_line(prev[0], prev[1], x, y, 5, CORAL, alpha=220)
        prev = (x, y)

    # Caption pill: "MOCHI SAYS HI!"
    label = "MOCHI SAYS HI!"
    scale = 4
    tw = text_width(label, scale)
    pill_w = tw + 44
    pill_h = 7 * scale + 30
    px0 = (w - pill_w) // 2
    py0 = 928
    canvas.rounded_rect(px0, py0, px0 + pill_w, py0 + pill_h, 26, PILL, alpha=238)
    draw_text(canvas, label, px0 + 22, py0 + 15, scale, BROWN)


# ------------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)  # filter: None
        start = y * stride
        raw += canvas.buf[start:start + stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = "/output" if os.path.isdir("/output") else "output"
    path = os.path.join(out_dir, "entry.png")
    canvas = Canvas(WIDTH, HEIGHT)
    draw(canvas)
    size = write_png(canvas, path)
    print(f"wrote {path}: {WIDTH}x{HEIGHT}, {size} bytes")


if __name__ == "__main__":
    main()
