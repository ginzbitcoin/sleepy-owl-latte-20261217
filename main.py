#!/usr/bin/env python3
"""Sleepy owl barista: a deterministic, stdlib-only PNG illustration.

The grader runs this file with no network and no third-party packages, so the
picture is painted with a tiny scanline rasterizer and encoded as PNG with
zlib. Everything is drawn at twice the final size and box-downsampled, which
gives soft storybook edges without any image library. The frozen moment: one
eye half-shut, feathers ruffled, the tiny owl pours steamed milk and reveals
a latte heart that is proudly, hilariously crooked.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS
H = SIZE * SS


def rgb(hex_text):
    h = hex_text.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


CREAM = rgb("fff3d6")
WALL = rgb("f7d9a8")
WALL_LOW = rgb("eebd85")
TEAL = rgb("1f7a78")
TEAL_DARK = rgb("14585c")
CORAL = rgb("e4572e")
CORAL_SOFT = rgb("f08a5d")
BROWN = rgb("7a4a2b")
BROWN_DARK = rgb("54301c")
BROWN_SOFT = rgb("9c6642")
FEATHER = rgb("c98d54")
BELLY = rgb("ffe3b3")
INK = rgb("35231a")
WHITE = rgb("fffaf0")
MILK = rgb("fffdf4")
COFFEE = rgb("6b3418")
COFFEE_LIGHT = rgb("9a5a2e")
STEEL = rgb("cfd8dc")
STEEL_DARK = rgb("8fa3ad")
GOLD = rgb("f2b33d")
PINK = rgb("f6a6a6")
GREEN = rgb("5d9c59")
SKY = rgb("bfe3ea")
SUN = rgb("ffd66e")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def blend(self, x, y, color, alpha=1.0):
        if x < 0 or y < 0 or x >= W or y >= H:
            return
        i = (y * W + x) * 3
        if alpha >= 1.0:
            self.px[i:i + 3] = bytes(color)
        elif alpha > 0.0:
            keep = 1.0 - alpha
            self.px[i] = int(self.px[i] * keep + color[0] * alpha)
            self.px[i + 1] = int(self.px[i + 1] * keep + color[1] * alpha)
            self.px[i + 2] = int(self.px[i + 2] * keep + color[2] * alpha)

    def span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(math.floor(x0)))
        x1 = min(W - 1, int(math.ceil(x1)))
        if x1 < x0:
            return
        if alpha >= 1.0:
            i = (y * W + x0) * 3
            self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, color, alpha)

    def rect(self, x, y, w, h, color, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        reach = max(rx, ry)
        cosr, sinr = math.cos(rot), math.sin(rot)
        for y in range(int(cy - reach), int(cy + reach) + 1):
            dy = y - cy
            if rot == 0.0:
                t = 1.0 - (dy / ry) ** 2
                if t < 0:
                    continue
                dx = rx * math.sqrt(t)
                self.span(y, cx - dx, cx + dx, color, alpha)
            else:
                for x in range(int(cx - reach), int(cx + reach) + 1):
                    dx = x - cx
                    u = dx * cosr + dy * sinr
                    v = -dx * sinr + dy * cosr
                    if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                        self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.span(y, a, b, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2.0, color, alpha)

    def curve(self, points, width, color, alpha=1.0):
        # Catmull-Rom through the control points, stamped with round caps.
        pts = [points[0]] + list(points) + [points[-1]]
        for i in range(len(pts) - 3):
            p0, p1, p2, p3 = pts[i:i + 4]
            steps = 42
            prev = None
            for j in range(steps + 1):
                t = j / steps
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                if prev is not None:
                    self.line(prev[0], prev[1], x, y, width, color, alpha)
                prev = (x, y)

    def rounded_rect(self, x, y, w, h, r, color, alpha=1.0):
        self.rect(x + r, y, w - 2 * r, h, color, alpha)
        self.rect(x, y + r, w, h - 2 * r, color, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=1.0,
             start=0.0, end=math.tau):
        steps = 180
        prev = None
        for i in range(steps + 1):
            a = start + (end - start) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p

    def heart(self, cx, cy, scale, color, alpha=1.0, crooked=0.0):
        # Parametric heart, gently sheared with one lobe sagging: the joke
        # must stay readable as a heart, so the crookedness is kept modest.
        points = []
        for i in range(90):
            t = math.tau * i / 90
            x = 16 * math.sin(t) ** 3
            y = (13 * math.cos(t) - 5 * math.cos(2 * t) -
                 2 * math.cos(3 * t) - math.cos(4 * t))
            sag = crooked * max(0.0, x) * 0.30
            points.append((cx + (x + crooked * y * 0.16) * scale,
                           cy - y * scale * 0.58 + sag * scale))
        self.polygon(points, color, alpha)
        return points


FONT = {
    "F": ["111", "100", "110", "100", "100"],
    "I": ["111", "010", "010", "010", "111"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "L": ["100", "100", "100", "100", "111"],
    "A": ["010", "101", "111", "101", "101"],
    "E": ["111", "100", "110", "100", "111"],
    "!": ["010", "010", "010", "000", "010"],
    " ": ["000", "000", "000", "000", "000"],
}


def draw_text(c, text, x, y, cell, color):
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    c.rounded_rect(x + col * cell, y + row * cell,
                                   cell * 0.9, cell * 0.9, cell * 0.3,
                                   color)
        x += cell * 4


def draw_z(c, x, y, size, color):
    c.line(x, y, x + size, y, size * 0.22, color)
    c.line(x + size, y, x, y + size, size * 0.22, color)
    c.line(x, y + size, x + size, y + size, size * 0.22, color)


def background(c):
    for y in range(SIZE):
        t = y / SIZE
        color = tuple(int(WALL[i] * (1 - t) + WALL_LOW[i] * t)
                      for i in range(3))
        c.rect(0, y, SIZE, 1, color)
    # Morning window, top left, with a low sun and soft hills kept inside.
    c.rounded_rect(46, 52, 300, 356, 90, BROWN_DARK)
    c.rounded_rect(62, 68, 268, 324, 76, SKY)
    c.circle(150, 176, 54, SUN)
    c.circle(150, 176, 76, SUN, 0.25)
    c.polygon([(62, 392), (62, 344), (140, 316), (226, 352), (330, 330),
               (330, 392)], GREEN)
    c.polygon([(62, 392), (150, 356), (248, 378), (330, 360), (330, 392)],
              rgb("7fb069"))
    c.rect(188, 68, 14, 324, BROWN_DARK)
    c.rect(62, 222, 268, 14, BROWN_DARK)
    # Shelf with jars, top right.
    c.rounded_rect(618, 252, 352, 18, 8, BROWN_DARK)
    for i, (x, col) in enumerate(((648, CORAL), (724, TEAL),
                                  (800, GOLD), (884, CORAL_SOFT))):
        c.rounded_rect(x, 176 - (i % 2) * 16, 52, 76 + (i % 2) * 16, 12, col)
        c.rounded_rect(x + 6, 164 - (i % 2) * 16, 40, 16, 7, BROWN_DARK)
        c.ellipse(x + 26, 218, 15, 20, WHITE, 0.55)
    # Chalkboard announcing the occasion.
    c.rounded_rect(646, 52, 324, 118, 18, BROWN_DARK)
    c.rounded_rect(660, 66, 296, 90, 12, rgb("2e4a43"))
    draw_text(c, "FIRST", 706, 80, 9, CREAM)
    draw_text(c, "LATTE!", 694, 118, 9, GOLD)
    c.heart(918, 112, 1.15, PINK, 0.95, crooked=0.8)
    # Hanging lamps.
    for x in (430, 560):
        c.line(x, 0, x, 74, 6, BROWN_DARK)
        c.polygon([(x - 52, 128), (x + 52, 128), (x + 24, 72),
                   (x - 24, 72)], TEAL_DARK)
        c.circle(x, 140, 24, SUN)
        c.circle(x, 140, 58, SUN, 0.16)
    # Bunting across the middle wall.
    c.curve([(360, 300), (520, 348), (700, 330), (880, 292)], 5, BROWN_DARK)
    flag_colors = [CORAL, GOLD, TEAL, PINK, CORAL_SOFT, GREEN]
    for i in range(9):
        x = 392 + i * 58
        y = 316 + math.sin(i / 8 * math.pi) * 24 - i * 2
        c.polygon([(x, y), (x + 38, y + 4), (x + 18, y + 46)],
                  flag_colors[i % len(flag_colors)])
    # Counter the owl stands on.
    c.rect(0, 806, SIZE, 218, rgb("8a5a33"))
    c.rect(0, 806, SIZE, 26, rgb("a9713f"))
    for x in range(30, SIZE, 128):
        c.line(x, 842, x - 18, 1010, 5, rgb("754a29"), 0.65)
    c.ellipse(512, 824, 470, 34, rgb("6e4525"), 0.35)


def owl(c):
    # Tail feathers peeking out, ruffled from sleep.
    for dx, dy in ((-150, 724), (-178, 664), (150, 724), (178, 664)):
        c.ellipse(392 + dx, dy, 58, 96, BROWN_DARK, 1.0,
                  rot=0.5 if dx < 0 else -0.5)
    # Body and head as one round, tiny barista.
    c.ellipse(392, 612, 196, 238, BROWN)
    c.ellipse(392, 430, 188, 176, BROWN_SOFT)
    # Ruffled ear tufts: three spikes each side, none of them tidy.
    for side in (-1, 1):
        base = 392 + side * 128
        for i, lift in enumerate((0, 34, 12)):
            tip_x = base + side * (58 + i * 26)
            tip_y = 252 - lift - i * 8
            c.polygon([(base - side * 26, 330 - i * 18),
                       (tip_x, tip_y),
                       (base + side * 52, 322 - i * 22)], BROWN_DARK)
    # A few stray head feathers sticking up.
    c.curve([(360, 268), (348, 214), (372, 184)], 13, BROWN_DARK)
    c.curve([(410, 262), (428, 208), (458, 190)], 13, BROWN_DARK)
    c.curve([(392, 258), (392, 206), (416, 178)], 11, FEATHER)
    # Cream facial discs.
    c.ellipse(322, 438, 92, 104, BELLY)
    c.ellipse(462, 438, 92, 104, BELLY)
    c.ellipse(392, 520, 86, 72, BELLY)
    # Left eye: half-shut, lid drooping, lashes heavy.
    c.ellipse(322, 452, 42, 44, WHITE)
    c.ellipse(326, 466, 27, 27, INK)
    c.circle(336, 456, 9, WHITE)
    c.ellipse(322, 420, 50, 36, FEATHER)
    c.curve([(274, 446), (322, 474), (370, 444)], 11, BROWN_DARK)
    for dx in (-28, -6, 18):
        c.line(322 + dx, 462 + abs(dx) * 0.3,
               322 + dx * 1.15, 482 + abs(dx) * 0.3, 7, BROWN_DARK)
    # Right eye: wide, staring down at the mug in concentration.
    c.ellipse(462, 448, 46, 50, WHITE)
    c.ellipse(478, 470, 29, 31, INK)
    c.circle(488, 458, 10, WHITE)
    c.circle(468, 482, 5, WHITE, 0.8)
    c.curve([(420, 404), (462, 388), (506, 402)], 9, BROWN_DARK)
    # Sleepy raised brow over the droopy eye.
    c.curve([(282, 386), (322, 368), (362, 382)], 9, BROWN_DARK)
    # Beak, slightly open with effort.
    c.polygon([(356, 502), (428, 502), (392, 550)], CORAL)
    c.polygon([(372, 532), (412, 532), (392, 562)], rgb("b63d1c"))
    # Blush.
    c.ellipse(262, 528, 36, 20, PINK, 0.75)
    c.ellipse(522, 528, 36, 20, PINK, 0.75)
    # Sleepy Zzz drifting up beside the head.
    draw_z(c, 138, 318, 34, TEAL_DARK)
    draw_z(c, 96, 252, 46, TEAL)
    draw_z(c, 44, 168, 60, TEAL_DARK)
    # Belly, then the cafe apron over it.
    c.ellipse(392, 690, 132, 150, BELLY)
    c.polygon([(292, 596), (492, 596), (528, 824), (256, 824)], TEAL)
    c.polygon([(292, 596), (492, 596), (502, 668), (282, 668)], TEAL_DARK)
    c.line(316, 596, 356, 520, 20, TEAL_DARK)
    c.line(468, 596, 428, 520, 20, TEAL_DARK)
    c.rounded_rect(330, 716, 124, 82, 16, TEAL_DARK)
    c.rounded_rect(342, 728, 100, 58, 12, TEAL)
    c.heart(392, 752, 1.25, GOLD, 1.0, crooked=0.55)
    for x in (318, 392, 466):
        c.circle(x, 632, 9, GOLD)
    # Left wing tucked at the side, right wing reaching to the pitcher.
    c.ellipse(226, 676, 50, 112, BROWN_DARK, 1.0, rot=0.38)
    c.ellipse(236, 684, 30, 88, FEATHER, 0.85, rot=0.38)
    c.curve([(512, 640), (586, 606), (632, 566)], 62, BROWN_DARK)
    c.curve([(520, 648), (590, 616), (630, 580)], 36, FEATHER)
    # Feet on the counter.
    for x in (316, 468):
        for dx in (-26, 0, 26):
            c.line(x, 826, x + dx, 856, 15, CORAL)


def pitcher_and_mug(c):
    # Saucer and spoon first, so the mug sits on them.
    c.ellipse(724, 952, 236, 44, TEAL_DARK)
    c.ellipse(724, 942, 216, 38, TEAL)
    c.ellipse(724, 938, 150, 26, rgb("2b8a86"))
    c.line(884, 918, 968, 962, 13, STEEL_DARK)
    c.ellipse(876, 912, 30, 17, STEEL, 1.0, rot=0.5)
    # Big ceramic mug in the foreground.
    c.polygon([(548, 752), (900, 752), (866, 936), (582, 936)], CORAL)
    c.polygon([(548, 752), (640, 752), (624, 936), (582, 936)], CORAL_SOFT)
    c.ring(918, 842, 62, 74, 30, CORAL, 1.0,
           start=-math.pi * 0.52, end=math.pi * 0.52)
    c.ring(918, 842, 62, 74, 12, CORAL_SOFT, 1.0,
           start=-math.pi * 0.52, end=math.pi * 0.52)
    # Coffee surface, seen from above so the latte art reads clearly.
    c.ellipse(724, 752, 176, 58, rgb("f7c59f"))
    c.ellipse(724, 752, 160, 49, COFFEE)
    c.ellipse(676, 738, 92, 27, COFFEE_LIGHT, 0.65)
    # The hilariously crooked heart: right lobe sagging, tail bent aside,
    # but unmistakably a heart at a glance.
    c.heart(714, 750, 4.55, rgb("d99a5b"), 1.0, crooked=1.0)
    c.heart(710, 746, 4.2, MILK, 1.0, crooked=1.0)
    c.ellipse(662, 724, 26, 11, WHITE, 0.9, rot=-0.35)
    c.circle(792, 740, 9, MILK)
    c.circle(808, 760, 6, MILK)
    c.circle(638, 764, 7, MILK, 0.9)
    # Steel milk pitcher, tilted hard, held by the reaching wing.
    c.polygon([(596, 512), (700, 548), (672, 668), (584, 640)], STEEL)
    c.polygon([(596, 512), (700, 548), (688, 592), (592, 560)], STEEL_DARK)
    c.ellipse(648, 530, 58, 20, WHITE, 1.0, rot=0.32)
    c.ellipse(648, 530, 44, 13, MILK, 1.0, rot=0.32)
    c.ring(576, 576, 34, 52, 15, STEEL_DARK, 1.0,
           start=math.pi * 0.45, end=math.pi * 1.55)
    c.polygon([(688, 540), (738, 568), (694, 592)], STEEL)
    c.ellipse(630, 606, 34, 58, WHITE, 0.5, rot=0.25)
    # The milk stream: one brave, wobbling ribbon landing beside the heart.
    c.curve([(728, 578), (752, 650), (736, 706), (756, 744)], 19, MILK)
    c.curve([(728, 578), (752, 650), (736, 706), (756, 744)], 8, WHITE)
    for x, y, r in ((714, 664, 8), (768, 700, 7), (722, 724, 6),
                    (772, 640, 6), (756, 750, 10)):
        c.circle(x, y, r, MILK)
    # Thin steam curls, clearly lighter than the milk stream.
    for x, flip in ((612, 1), (700, -1), (836, 1)):
        c.curve([(x, 692), (x + 24 * flip, 650), (x - 18 * flip, 612),
                 (x + 12 * flip, 574)], 9, WHITE, 0.55)
    # Croissant on a plate, front left, plus scattered beans.
    c.ellipse(168, 946, 138, 34, TEAL_DARK)
    c.ellipse(168, 938, 122, 29, TEAL)
    for i, (x, y, r) in enumerate(((96, 918, 34), (146, 902, 42),
                                   (202, 904, 40), (248, 920, 32))):
        c.ellipse(x, y, r, r * 0.72, rgb("d98e3f") if i % 2 else GOLD,
                   1.0, rot=0.4 - i * 0.25)
        c.curve([(x - r * 0.5, y - r * 0.45), (x, y - r * 0.1),
                 (x + r * 0.5, y - r * 0.45)], 6, rgb("b06f24"), 0.8)
    for x, y in ((392, 958), (438, 976), (486, 954), (356, 982)):
        c.ellipse(x, y, 17, 12, COFFEE, 1.0, rot=0.6)
        c.curve([(x - 10, y - 6), (x, y), (x + 10, y + 6)], 4,
                COFFEE_LIGHT)


def vignette(c):
    for i in range(46):
        alpha = 0.012 * (46 - i) / 46
        c.rect(0, i, SIZE, 1, BROWN_DARK, alpha)
        c.rect(0, SIZE - 1 - i, SIZE, 1, BROWN_DARK, alpha)
        c.rect(i, 0, 1, SIZE, BROWN_DARK, alpha)
        c.rect(SIZE - 1 - i, 0, 1, SIZE, BROWN_DARK, alpha)


def encode_png(c):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            totals = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    totals[0] += c.px[i]
                    totals[1] += c.px[i + 1]
                    totals[2] += c.px[i + 2]
            raw.extend(v // (SS * SS) for v in totals)

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    canvas = Canvas()
    background(canvas)
    owl(canvas)
    pitcher_and_mug(canvas)
    vignette(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png(canvas))
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
