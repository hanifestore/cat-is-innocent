#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

One frame, one joke: a cat sits bolt upright in a bow tie, one paw
raised as if swearing an oath -- and the raised paw is red with paint.
A trail of red pawprints leads in a straight line from the tipped-over
paint can to the cat. Perfect alibi, obvious evidence.

Drawn from scratch with the Python standard library only (a tiny
scanline rasteriser + a hand-rolled PNG encoder), so the sandbox needs
no packages and no network. Everything is deterministic: two runs
write byte-identical files.
"""

import math
import os
import struct
import zlib

# Logical canvas is 1024x1024; we rasterise at 2x and box-downscale for
# clean edges, which still lands far under the 1 MiB / 1024px gate.
SIZE = 1024
SS = 2
W = SIZE * SS

# Palette: deep teal room, one loud orange cat, one louder red clue.
# The red is the only saturated accent besides the cat, so the eye goes
# can -> pawprints -> red paw in one sweep, even at thumbnail size.
TEAL_TOP = (16, 74, 82)
TEAL_BOT = (24, 96, 102)
SPOT = (246, 234, 198)
FLOOR = (196, 142, 92)
FLOOR_DARK = (170, 118, 72)
BASEBOARD = (238, 228, 204)
RUG = (244, 236, 216)
RUG_EDGE = (150, 64, 58)
SHADOW = (224, 210, 184)
CAT = (244, 138, 38)
CAT_DARK = (214, 104, 22)
CAT_LINE = (176, 78, 16)
CREAM = (255, 244, 222)
PINK = (248, 150, 152)
NOSE = (232, 92, 108)
INK = (38, 28, 24)
EYE = (64, 160, 96)
WHITE = (255, 255, 252)
RED = (218, 26, 44)
RED_DARK = (176, 16, 34)
SILVER = (198, 206, 212)
SILVER_DARK = (140, 152, 160)
NAVY = (34, 48, 96)


class Canvas:
    """RGB framebuffer with scanline shape fills (slice assignment)."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, colour)

    def gradient(self, x, y, w, h, top, bottom):
        rows = int(h * SS)
        for i in range(rows):
            t = i / max(1, rows - 1)
            colour = tuple(round(top[c] + (bottom[c] - top[c]) * t)
                           for c in range(3))
            self.span(int(y * SS) + i, x * SS, (x + w) * SS - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], colour)

    def line(self, p1, p2, width, colour):
        """Thick line as a capsule: offset quad plus round caps."""
        (x1, y1), (x2, y2) = p1, p2
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -(y2 - y1) / length * width / 2, (x2 - x1) / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], colour)
        self.circle(x1, y1, width / 2, colour)
        self.circle(x2, y2, width / 2, colour)

    def polyline(self, points, width, colour):
        for a, b in zip(points, points[1:]):
            self.line(a, b, width, colour)

    def arc(self, cx, cy, r, start_deg, end_deg, width, colour):
        steps = 28
        points = []
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polyline(points, width, colour)

    def rot_ellipse(self, cx, cy, rx, ry, deg, colour):
        a = math.radians(deg)
        pts = []
        for i in range(40):
            t = 2 * math.pi * i / 40
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * math.cos(a) - y * math.sin(a),
                        cy + x * math.sin(a) + y * math.cos(a)))
        self.polygon(pts, colour)


def pawprint(c, cx, cy, deg, scale, colour):
    """One paint pawprint: main pad plus four toe beans, rotated."""
    a = math.radians(deg)

    def place(dx, dy):
        return (cx + (dx * math.cos(a) - dy * math.sin(a)) * scale,
                cy + (dx * math.sin(a) + dy * math.cos(a)) * scale)

    px, py = place(0, 12)
    c.rot_ellipse(px, py, 25 * scale, 19 * scale, deg, colour)
    for dx, dy, r in [(-27, -10, 10), (-9, -19, 11),
                      (9, -19, 11), (27, -10, 10)]:
        tx, ty = place(dx, dy)
        c.circle(tx, ty, r * scale, colour)


def draw():
    c = Canvas()

    # --- the room: plain teal wall, warm floor, nothing else ---------
    c.gradient(0, 0, SIZE, 712, TEAL_TOP, TEAL_BOT)
    c.rect(0, 700, SIZE, 324, FLOOR)
    for x in range(64, SIZE, 128):          # floorboard seams
        c.rect(x, 712, 5, 312, FLOOR_DARK)
    c.rect(0, 688, SIZE, 24, BASEBOARD)
    # a pale disc of light behind the cat so its silhouette pops
    c.circle(648, 452, 348, SPOT)

    # --- rug the evidence crosses ------------------------------------
    c.ellipse(590, 914, 452, 102, RUG_EDGE)
    c.ellipse(590, 908, 436, 96, RUG)
    c.ellipse(670, 926, 290, 48, SHADOW)    # cat's shadow on the rug

    # --- the crime scene: tipped paint can, puddle, pawprint trail --
    # puddle first, spilling right toward the cat
    for cx, cy, rx, ry in [(252, 920, 86, 26), (314, 936, 56, 18),
                           (208, 902, 46, 15)]:
        c.ellipse(cx, cy, rx, ry, RED)
    c.ellipse(262, 914, 52, 14, RED_DARK)
    # a short, fat can lying on its side, mouth facing the puddle
    c.rect(66, 850, 140, 102, SILVER)
    c.rect(66, 850, 140, 48, RED)
    c.rect(66, 898, 140, 14, WHITE)
    c.ellipse(206, 901, 22, 51, SILVER_DARK)
    c.ellipse(206, 901, 14, 40, RED_DARK)
    c.ellipse(66, 901, 18, 51, SILVER_DARK)
    c.ellipse(66, 901, 10, 40, SILVER)
    c.line((214, 938), (254, 926), 18, RED)     # paint still pouring out
    # the trail crosses the rug in the open, toes pointing at the cat,
    # ending right at its planted red paw
    pawprint(c, 396, 942, 30, 1.05, RED)
    pawprint(c, 472, 964, 40, 1.08, RED)
    pawprint(c, 548, 940, 32, 1.05, RED)

    # --- the cat: bolt upright, bow tie, oath paw raised -------------
    # haunches and body
    c.ellipse(486, 828, 112, 98, CAT)
    c.ellipse(812, 828, 112, 98, CAT)
    c.ellipse(648, 656, 208, 262, CAT)
    c.ellipse(648, 712, 128, 188, CREAM)    # cream chest
    for sx, sy, deg in [(468, 620, -24), (460, 692, -14),
                        (828, 620, 24), (836, 692, 14)]:
        c.rot_ellipse(sx, sy, 34, 12, deg, CAT_DARK)
    # tail curled neatly around the front, tip tucked by the red paw
    tail = [(842, 862), (836, 940), (726, 972), (618, 960)]
    c.polyline(tail, 54, CAT)
    for tx, ty in [(828, 922), (752, 960), (664, 966)]:
        c.line((tx - 4, ty - 25), (tx + 10, ty + 25), 13, CAT_DARK)
    # front leg planted straight down, paw dipped in red
    c.line((588, 612), (588, 884), 80, CAT)
    c.line((550, 700), (550, 884), 7, CAT_DARK)
    c.line((626, 700), (626, 884), 7, CAT_DARK)
    c.ellipse(588, 902, 58, 34, CAT)
    c.ellipse(588, 914, 52, 22, RED)
    for tx in (562, 588, 614):
        c.line((tx, 896), (tx, 920), 6, RED_DARK)
    # raised oath arm, paw pad facing the viewer, painted red
    c.line((736, 648), (842, 506), 74, CAT)
    c.line((796, 574), (820, 542), 14, CAT_DARK)
    c.circle(872, 448, 66, CAT)
    c.ellipse(872, 470, 33, 27, RED)        # main pad
    for dx, dy in [(-38, -26), (-14, -40), (14, -40), (38, -26)]:
        c.circle(872 + dx, 448 + dy, 13, RED)   # toe beans
    # ears
    c.polygon([(506, 262), (452, 92), (616, 172)], CAT)
    c.polygon([(790, 262), (844, 92), (680, 172)], CAT)
    c.polygon([(512, 232), (484, 132), (578, 182)], PINK)
    c.polygon([(784, 232), (812, 132), (718, 182)], PINK)
    # head
    c.circle(648, 348, 182, CAT)
    for sx in (596, 648, 700):              # forehead stripes
        c.line((sx, 182), (sx, 224), 13, CAT_DARK)
    c.ellipse(648, 432, 108, 72, CREAM)     # muzzle
    c.ellipse(502, 438, 30, 15, PINK)       # blush: butter wouldn't melt
    c.ellipse(794, 438, 30, 15, PINK)
    # huge round innocent eyes, staring straight at the viewer
    for ex in (566, 730):
        c.ellipse(ex, 348, 44, 54, WHITE)
        c.ellipse(ex, 352, 36, 46, EYE)
        c.ellipse(ex, 354, 20, 30, INK)
        c.circle(ex - 12, 332, 11, WHITE)
        c.circle(ex + 12, 374, 6, WHITE)
        c.arc(ex, 292, 40, 215, 325, 8, CAT_LINE)   # raised brow
    # nose and a small, blameless mouth
    c.polygon([(624, 414), (672, 414), (648, 438)], NOSE)
    c.arc(630, 442, 18, 15, 165, 7, INK)
    c.arc(666, 442, 18, 15, 165, 7, INK)
    # whiskers, perfectly tidy
    for wy, tilt in [(420, -14), (442, 0), (464, 14)]:
        c.line((566, wy), (452, wy + tilt), 6, WHITE)
        c.line((730, wy), (798, wy + tilt), 6, WHITE)
    # bow tie: dressed for court
    c.polygon([(648, 548), (572, 516), (572, 580)], NAVY)
    c.polygon([(648, 548), (724, 516), (724, 580)], NAVY)
    c.circle(648, 548, 19, NAVY)
    c.circle(648, 548, 8, RED)

    return c


def encode_png(c):
    """Box-downscale the 2x raster and write a deterministic PNG."""
    raw = bytearray()
    px = c.px
    row_bytes = W * 3
    for y in range(SIZE):
        raw.append(0)  # filter: none, every row, every run
        top = (2 * y) * row_bytes
        bot = top + row_bytes
        for x in range(SIZE):
            i = top + x * 6
            j = bot + x * 6
            raw.append((px[i] + px[i + 3] + px[j] + px[j + 3]) >> 2)
            raw.append((px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) >> 2)
            raw.append((px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) >> 2)

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    png = encode_png(draw())
    # Self-check the gate before writing: a whole PNG, 1024x1024, <= 1 MiB.
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(png) <= 1024 * 1024, f"image is {len(png)} bytes, over 1 MiB"
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(png)
    except OSError:
        # Local test runs where /output is not writable.
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        with open(path, "wb") as fh:
            fh.write(png)
    print(f"wrote {SIZE}x{SIZE} PNG, {len(png)} bytes, to {path}")


if __name__ == "__main__":
    main()
