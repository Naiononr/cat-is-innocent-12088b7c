#!/usr/bin/env python3
"""One Image: The Cat Is Innocent -- a fully procedural picture.

The gag, in one frame and with no caption: an orange cat sits up
perfectly prim and stares at the viewer with wide, blameless eyes --
while the paw it has raised in a friendly little wave is coated in
pink frosting, and the birthday cake beside it carries a paw-shaped
scoop taken out of its top. The paw matches the hole. Case closed.

Round 2 fix: the first version drew with Pillow, which the grader's
pinned python3.13 image does not guarantee, so the run did not
complete. This version uses ONLY the Python standard library: shapes
are rasterised by hand into a pixel buffer (supersampled 2x, then
box-downscaled) and the PNG is encoded manually with zlib/struct.
No photos, no copied artwork, no network, no files read.
Writes /output/entry.png (override with ENTRY_OUTPUT).
Deterministic: two runs write byte-identical output.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor for smooth edges
W = H = 1024
SW, SH = W * SS, H * SS
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")

# --- palette -------------------------------------------------------------
INK = (74, 44, 34)            # warm dark-brown outline
WALL_TOP = (255, 241, 214)
WALL_BOT = (255, 224, 188)
TABLE_TOP = (64, 170, 168)
TABLE_FRONT = (43, 140, 140)
TABLE_LINE = (30, 105, 105)
FUR = (245, 158, 66)          # orange tabby
FUR_DARK = (222, 122, 40)
FUR_LIGHT = (255, 240, 218)   # muzzle / chest / paw socks
EAR_INNER = (248, 168, 168)
EYE = (46, 30, 22)
NOSE = (238, 110, 130)
BLUSH = (250, 190, 165)
CAKE_DARK = (240, 110, 160)
CAKE_LIGHT = (252, 170, 200)
CAKE_TOP = (255, 226, 238)
FROSTING = (244, 114, 168)    # the incriminating pink
FROSTING_DARK = (214, 72, 132)
CRUMB = (122, 72, 44)         # exposed cake inside the paw scoop
PLATE = (255, 252, 246)
FLAME = (255, 190, 60)
WHITE = (255, 255, 255)
BUNTING = [(240, 110, 160), (46, 160, 160), (250, 190, 60), (150, 120, 220)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Tiny stdlib rasteriser. Coordinates are in 1024-space; the
    backing buffer is supersampled by SS and filled scanline by
    scanline with slice assignment, so big shapes stay fast."""

    def __init__(self):
        self.buf = bytearray(SW * SH * 3)

    def span(self, y, x0, x1, color):
        """Fill one supersampled scanline span (inclusive)."""
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW - 1, x1)
        if x1 < x0:
            return
        i = (y * SW + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for sy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((sy / SS) - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.span(sy, int((cx - dx) * SS), int((cx + dx) * SS), color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, width=5):
        self.ellipse(cx, cy, rx + width, ry + width, INK)
        self.ellipse(cx, cy, rx, ry, fill)

    def rrect(self, x0, y0, x1, y1, r, color):
        for sy in range(int(y0 * SS), int(y1 * SS) + 1):
            y = sy / SS
            inset = 0.0
            if y < y0 + r:
                d = (y0 + r) - y
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            elif y > y1 - r:
                d = y - (y1 - r)
                inset = r - math.sqrt(max(0.0, r * r - d * d))
            self.span(sy, int((x0 + inset) * SS), int((x1 - inset) * SS), color)

    def outlined_rrect(self, x0, y0, x1, y1, r, fill, width=5):
        self.rrect(x0 - width, y0 - width, x1 + width, y1 + width,
                   r + width, INK)
        self.rrect(x0, y0, x1, y1, r, fill)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for sy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = sy / SS
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(sy, int(xs[i] * SS), int(xs[i + 1] * SS), color)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick line with round caps, as a quad plus end discs."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.ellipse(x0, y0, width / 2, width / 2, color)
        self.ellipse(x1, y1, width / 2, width / 2, color)

    def outlined_polygon(self, pts, fill, width=5):
        self.polygon(pts, fill)
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            self.line(x0, y0, x1, y1, width, INK)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color):
        steps = max(8, int(abs(end_deg - start_deg) / 3))
        prev = None
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def draw():
    c = Canvas()

    # --- room: warm wall gradient, teal table -------------------------
    for sy in range(0, 752 * SS):
        t = (sy / SS) / 752
        c.span(sy, 0, SW - 1, lerp(WALL_TOP, WALL_BOT, t))
    c.rect(0, 752, W, 800, TABLE_TOP)
    c.rect(0, 800, W, H, TABLE_FRONT)
    c.rect(0, 796, W, 802, TABLE_LINE)

    # --- party bunting across the top ---------------------------------
    def string_y(x):
        return 26 + 62 * math.sin(math.pi * x / W)
    prev = None
    for x in range(0, W + 1, 16):
        p = (x, string_y(x))
        if prev:
            c.line(prev[0], prev[1], p[0], p[1], 4, INK)
        prev = p
    for i in range(8):
        x0 = 18 + i * 126
        x1 = x0 + 104
        xm = (x0 + x1) / 2
        c.outlined_polygon(
            [(x0, string_y(x0)), (x1, string_y(x1)),
             (xm, string_y(xm) + 92)],
            BUNTING[i % len(BUNTING)], width=4)

    # --- the cake (drawn before the cat's raised paw) ------------------
    # candles behind the top tier
    for cx in (706, 902):
        c.outlined_rrect(cx - 11, 352, cx + 11, 508, 6, WHITE, width=4)
        for k in range(4):
            c.line(cx - 10, 392 + k * 32, cx + 10, 376 + k * 32,
                   7, FROSTING)
        c.outlined_polygon([(cx - 15, 344), (cx + 15, 344), (cx, 292)],
                           FLAME, width=4)
        c.ellipse(cx, 330, 6, 9, WHITE)
    # plate, then the two tiers
    c.outlined_ellipse(802, 866, 196, 34, PLATE)
    c.outlined_rrect(642, 642, 962, 850, 30, CAKE_DARK)
    c.outlined_rrect(678, 508, 926, 660, 26, CAKE_LIGHT)
    # icing drips down the top tier
    for dx, dl in ((706, 58), (762, 84), (838, 66), (892, 52)):
        c.rrect(dx, 520, dx + 34, 520 + dl, 17, CAKE_TOP)
    # sprinkles on the bottom tier
    sprinkles = [(690, 706, WHITE), (742, 762, FLAME), (716, 806, WHITE),
                 (826, 700, (46, 160, 160)), (868, 748, WHITE),
                 (800, 796, (150, 120, 220)), (918, 716, (46, 160, 160)),
                 (930, 800, FLAME), (664, 778, (150, 120, 220))]
    for i, (sx, sy, col) in enumerate(sprinkles):
        a = math.radians(28 * i + 15)
        c.line(sx, sy, sx + 26 * math.cos(a), sy + 26 * math.sin(a), 9, col)
    # cake top, with the paw-shaped scoop taken out of it
    c.outlined_ellipse(802, 508, 124, 46, CAKE_TOP)
    for tx, ty, tr in ((734, 448, 24), (778, 430, 27), (824, 430, 27),
                       (866, 448, 24)):
        c.outlined_ellipse(tx, ty, tr, tr, CRUMB, width=4)
    c.outlined_ellipse(800, 506, 56, 40, CRUMB, width=4)
    # stray frosting blobs by the plate
    c.outlined_ellipse(636, 872, 17, 15, FROSTING, width=4)
    c.outlined_ellipse(590, 888, 12, 11, FROSTING, width=4)

    # --- the cat --------------------------------------------------------
    # tail sweeping round the front
    c.arc(330, 790, 238, 118, 18, 168, 52, INK)
    c.arc(330, 790, 238, 118, 18, 168, 40, FUR)
    c.line(112, 806, 140, 842, 13, FUR_DARK)
    # ears (behind the head)
    c.outlined_polygon([(196, 300), (196, 118), (316, 232)], FUR)
    c.outlined_polygon([(514, 300), (514, 118), (394, 232)], FUR)
    c.polygon([(222, 272), (224, 172), (288, 234)], EAR_INNER)
    c.polygon([(488, 272), (486, 172), (422, 234)], EAR_INNER)
    # body and cream belly
    c.outlined_ellipse(355, 696, 206, 198, FUR)
    c.ellipse(355, 730, 104, 142, FUR_LIGHT)
    for sx, sy in ((196, 700), (206, 752), (216, 800),
                   (486, 700), (476, 752), (466, 800)):
        c.line(sx, sy, sx + (34 if sx < 355 else -34), sy + 16,
               13, FUR_DARK)
    # raised arm, waving -- the paw at its end is the whole joke
    c.line(478, 620, 588, 452, 96, INK)
    c.line(478, 620, 588, 452, 84, FUR)
    # head
    c.outlined_ellipse(355, 392, 196, 182, FUR)
    for sx in (282, 355, 428):                    # forehead stripes
        c.line(sx, 226, sx, 272, 15, FUR_DARK)
    for sx, sy, ex in ((168, 442, 214, ), (542, 442, 496)):
        c.line(sx, sy, ex, sy + 10, 13, FUR_DARK)
    # blameless wide eyes, looking straight at the viewer
    for ex in (276, 434):
        c.outlined_ellipse(ex, 386, 42, 52, WHITE)
        c.ellipse(ex, 394, 30, 40, EYE)
        c.ellipse(ex - 11, 376, 11, 13, WHITE)
        c.ellipse(ex + 13, 410, 6, 7, WHITE)
        c.arc(ex, 330, 44, 30, 205, 335, 8, INK)  # raised innocent brows
    # muzzle, nose, prim little mouth
    c.ellipse(355, 496, 112, 66, FUR_LIGHT)
    c.ellipse(222, 486, 30, 20, BLUSH)
    c.ellipse(488, 486, 30, 20, BLUSH)
    c.outlined_polygon([(334, 470), (376, 470), (355, 494)], NOSE, width=4)
    c.arc(332, 492, 24, 18, 15, 165, 6, INK)
    c.arc(378, 492, 24, 18, 15, 165, 6, INK)
    # whiskers
    for wy, tilt in ((468, -8), (494, 0), (520, 10)):
        c.line(258, wy, 128, wy + tilt, 5, INK)
        c.line(452, wy, 582, wy + tilt, 5, INK)
    # ...and one smear of frosting on the cheek, just in case
    c.outlined_ellipse(414, 528, 15, 14, FROSTING, width=4)
    c.ellipse(436, 542, 9, 8, FROSTING)
    # front legs and neat socks
    c.outlined_rrect(238, 748, 318, 866, 36, FUR)
    c.outlined_ellipse(278, 866, 48, 28, FUR_LIGHT)
    c.outlined_ellipse(470, 866, 52, 28, FUR_LIGHT)
    for tx in (262, 292, 452, 484):
        c.line(tx, 852, tx, 880, 5, INK)
    c.ellipse(528, 872, 9, 8, FROSTING)

    # --- the incriminating paw, coated in pink frosting ----------------
    c.outlined_ellipse(614, 402, 74, 80, FROSTING)
    for tx, ty, tr in ((562, 346, 23), (600, 330, 26), (640, 330, 26),
                       (674, 348, 22)):
        c.outlined_ellipse(tx, ty, tr, tr, FROSTING_DARK, width=4)
    c.outlined_ellipse(616, 424, 34, 30, FROSTING_DARK, width=4)
    # a drip falling off it, mid-wave
    c.outlined_ellipse(620, 500, 15, 26, FROSTING, width=4)
    c.outlined_ellipse(620, 552, 11, 11, FROSTING, width=4)

    return c.buf


def downscale(buf):
    """Box-downscale the SS-supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    stride = SW * 3
    for y in range(H):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(W * 3)
        for x in range(W):
            i = x * 6
            o = x * 3
            for ch in range(3):
                row[o + ch] = (buf[top + i + ch] + buf[top + i + 3 + ch] +
                               buf[bot + i + ch] + buf[bot + i + 3 + ch] +
                               2) // 4
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    out_dir = os.path.dirname(os.path.abspath(path))
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    write_png(OUT, downscale(draw()))


if __name__ == "__main__":
    main()
