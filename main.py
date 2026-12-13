#!/usr/bin/env python3
"""One Image: The Cat Is Innocent -- a fully procedural picture.

The gag, in one frame and with no caption: an orange cat sits up
perfectly prim and stares at the viewer with wide, blameless eyes --
while the paw it has raised in a friendly little wave is coated in
pink frosting, and the birthday cake beside it carries a paw-shaped
scoop taken out of its top. The paw matches the hole. Case closed.

Everything is drawn with Pillow shapes at 2x and downscaled to a crisp
1024x1024 PNG. No photos, no copied artwork, no network, no files
read. Writes /output/entry.png (override with ENTRY_OUTPUT).
"""

import math
import os

from PIL import Image, ImageDraw

SS = 2  # supersample factor for smooth edges
W = H = 1024
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")

# --- palette -------------------------------------------------------------
INK = (74, 44, 34)            # warm dark-brown outline
WALL_TOP = (255, 241, 214)
WALL_BOT = (255, 224, 188)
TABLE_TOP = (64, 170, 168)
TABLE_FRONT = (43, 140, 140)
FUR = (245, 158, 66)          # orange tabby
FUR_DARK = (222, 122, 40)
FUR_LIGHT = (255, 240, 218)   # muzzle / chest / paw socks
EAR_INNER = (248, 168, 168)
EYE = (46, 30, 22)
NOSE = (238, 110, 130)
BLUSH = (250, 170, 150)
CAKE_DARK = (240, 110, 160)
CAKE_LIGHT = (252, 170, 200)
CAKE_TOP = (255, 226, 238)
FROSTING = (244, 114, 168)    # the incriminating pink
FROSTING_DARK = (214, 72, 132)
CRUMB = (122, 72, 44)         # exposed cake inside the paw scoop
PLATE = (255, 252, 246)
FLAME = (255, 190, 60)
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Draw in 1024-space on a supersampled image."""

    def __init__(self):
        self.img = Image.new("RGB", (W * SS, H * SS), WALL_BOT)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def _box(self, box):
        return [v * SS for v in box]

    def _pts(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self._box(box), fill=fill, outline=outline,
                       width=width * SS)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rrect(self, box, radius, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self._box(box), radius * SS, fill=fill,
                                 outline=outline, width=width * SS)

    def polygon(self, pts, fill=None, outline=None, width=1):
        self.d.polygon(self._pts(pts), fill=fill)
        if outline:
            self.d.line(self._pts(pts + [pts[0]]), fill=outline,
                        width=width * SS, joint="curve")

    def line(self, pts, fill, width=1):
        self.d.line(self._pts(pts), fill=fill, width=width * SS,
                    joint="curve")

    def arc(self, box, start, end, fill, width=1):
        self.d.arc(self._box(box), start, end, fill=fill, width=width * SS)

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        self.d.pieslice(self._box(box), start, end, fill=fill,
                        outline=outline, width=width * SS)


def paw_print(c, cx, cy, scale, fill, outline=None):
    """A paw print: one main pad with four toe beans in an arc above it."""
    c.ellipse([cx - 52 * scale, cy - 30 * scale,
               cx + 52 * scale, cy + 42 * scale], fill, outline, 5)
    for dx, dy, r in [(-58, -52, 20), (-20, -72, 22),
                      (20, -72, 22), (58, -52, 20)]:
        c.circle(cx + dx * scale, cy + dy * scale, r * scale,
                 fill, outline, 5)


def draw_background(c):
    for y in range(H):
        c.d.line([(0, y * SS), (W * SS, y * SS)],
                 fill=lerp(WALL_TOP, WALL_BOT, y / H), width=SS)
    # bunting across the top: birthday, but kept to the frame's edge
    flags = [(240, 110, 160), (64, 170, 168), (255, 190, 60),
             (150, 120, 220), (240, 110, 160), (64, 170, 168),
             (255, 190, 60), (150, 120, 220)]
    pts = []
    for i in range(65):
        t = i / 64
        pts.append((t * W, 18 + 62 * math.sin(math.pi * t)))
    c.line(pts, INK, 4)
    for i, colour in enumerate(flags):
        t0, t1 = i / 8 + 0.012, (i + 1) / 8 - 0.012
        x0, x1 = t0 * W, t1 * W
        y0 = 18 + 62 * math.sin(math.pi * t0)
        y1 = 18 + 62 * math.sin(math.pi * t1)
        c.polygon([(x0, y0), (x1, y1), ((x0 + x1) / 2, max(y0, y1) + 74)],
                  colour, INK, 4)
    # table the cat and cake sit on
    c.d.rectangle([0, 792 * SS, W * SS, H * SS], fill=TABLE_FRONT)
    c.d.rectangle([0, 752 * SS, W * SS, 800 * SS], fill=TABLE_TOP)
    c.line([(0, 800), (W, 800)], INK, 5)
    # soft shadows
    c.ellipse([120, 838, 580, 912], (0, 0, 0, 46))
    c.ellipse([596, 838, 1006, 912], (0, 0, 0, 46))


def draw_cake(c):
    # plate
    c.ellipse([596, 824, 1006, 906], PLATE, INK, 6)
    c.ellipse([640, 840, 962, 892], (238, 232, 222))
    # bottom tier, then top tier
    c.rrect([636, 640, 966, 852], 34, CAKE_DARK, INK, 7)
    c.rrect([676, 492, 926, 668], 30, CAKE_LIGHT, INK, 7)
    # frosting drips down the top tier's front
    for x, length in [(712, 52), (778, 78), (852, 46), (902, 66)]:
        c.rrect([x - 17, 540, x + 17, 540 + length], 17, CAKE_TOP)
    # sprinkles on the bottom tier
    sprinkle_colours = [WHITE, FLAME, TABLE_TOP, (150, 120, 220)]
    spots = [(690, 712), (756, 772), (824, 706), (892, 778), (726, 812),
             (858, 822), (918, 716), (660, 786), (792, 742), (934, 800)]
    for i, (x, y) in enumerate(spots):
        ang = 0.7 * i
        c.line([(x - 13 * math.cos(ang), y - 13 * math.sin(ang)),
                (x + 13 * math.cos(ang), y + 13 * math.sin(ang))],
               sprinkle_colours[i % 4], 9)
    # top surface of the cake
    c.ellipse([676, 438, 926, 556], CAKE_TOP, INK, 7)
    # THE EVIDENCE: a paw-shaped scoop taken out of the top.
    # A pale rim (torn frosting) offset up-left, crumb-brown inside.
    paw_print(c, 796, 502, 1.08, WHITE)
    paw_print(c, 801, 508, 1.08, CRUMB, INK)
    # candles behind the scoop; the middle one leans, recently disturbed
    for x, lean in [(704, 0), (898, 14)]:
        top = 356
        c.line([(x, 470), (x + lean, top)], WHITE, 26)
        c.line([(x, 470), (x + lean, top)], INK, 3)
        for k in range(3):
            t = 0.22 + 0.26 * k
            cx, cy = x + lean * t, 470 + (top - 470) * t
            c.line([(cx - 12, cy + 8), (cx + 12, cy - 8)], FROSTING, 8)
        fx, fy = x + lean, top - 26
        c.polygon([(fx, fy - 34), (fx + 17, fy + 8), (fx, fy + 20),
                   (fx - 17, fy + 8)], FLAME, INK, 4)
        c.circle(fx, fy + 4, 7, (255, 240, 190))


def draw_cat(c):
    cx = 352  # cat centre line
    # tail curled around the base, tip resting in front
    c.arc([96, 700, 560, 940], 8, 196, FUR, 54)
    for ang in (38, 66, 94):
        x = cx - 24 + 232 * math.cos(math.radians(180 - ang))
        y = 820 - 120 * math.sin(math.radians(ang)) + 60
        c.line([(x - 16, y - 18), (x + 10, y + 16)], FUR_DARK, 13)
    # sitting body: wide haunches, upright chest
    c.ellipse([150, 540, 560, 902], FUR, INK, 7)
    c.ellipse([252, 596, 458, 884], FUR_LIGHT)
    # haunch stripes
    for side in (-1, 1):
        for k in range(3):
            x = cx + side * (168 - 12 * k)
            y = 700 + 44 * k
            c.line([(x, y), (x - side * 44, y + 22)], FUR_DARK, 14)
    # the neat front paw, planted innocently on the table
    c.rrect([236, 742, 322, 884], 40, FUR, INK, 7)
    c.ellipse([232, 838, 326, 896], FUR_LIGHT, INK, 6)
    for dx in (-18, 14):
        c.line([(279 + dx, 856), (279 + dx, 884)], INK, 5)
    # hind paw peeking out at the base, toes neat
    c.ellipse([420, 828, 548, 898], FUR_LIGHT, INK, 6)
    for dx in (-24, 8):
        c.line([(484 + dx, 848), (484 + dx, 880)], INK, 5)
    # raised arm, waving -- the paw at its end is the whole joke
    c.line([(486, 640), (566, 520), (606, 446)], FUR, 76)
    # ears (behind the head)
    for side in (-1, 1):
        ex = cx + side * 138
        c.polygon([(ex - 78, 318), (ex + side * 26, 128), (ex + 84, 292)],
                  FUR, INK, 7)
        c.polygon([(ex - 34, 292), (ex + side * 16, 188), (ex + 44, 278)],
                  EAR_INNER)
    # head
    c.circle(cx, 392, 192, FUR, INK, 7)
    # forehead stripes
    for dx, tilt in [(-64, -14), (0, 0), (64, 14)]:
        c.line([(cx + dx, 216), (cx + dx + tilt, 278)], FUR_DARK, 16)
    # cheek stripes
    for side in (-1, 1):
        for k in range(2):
            y = 430 + 42 * k
            c.line([(cx + side * 188, y), (cx + side * 132, y + 12)],
                   FUR_DARK, 13)
    # muzzle
    c.ellipse([cx - 108, 442, cx + 108, 566], FUR_LIGHT)
    # wide, blameless eyes looking straight at the viewer
    for side in (-1, 1):
        ex = cx + side * 84
        c.ellipse([ex - 40, 336, ex + 40, 438], WHITE, INK, 6)
        c.circle(ex, 392, 27, EYE)
        c.circle(ex - 10, 378, 10, WHITE)
        c.circle(ex + 12, 404, 5, WHITE)
        # raised innocent brows
        c.arc([ex - 46, 286, ex + 46, 352], 200, 340, INK, 8)
    # nose and a tiny, composed mouth
    c.polygon([(cx - 20, 472), (cx + 20, 472), (cx, 496)], NOSE, INK, 4)
    c.arc([cx - 44, 478, cx, 524], 20, 160, INK, 6)
    c.arc([cx, 478, cx + 44, 524], 20, 160, INK, 6)
    # blush: butter wouldn't melt
    for side in (-1, 1):
        c.ellipse([cx + side * 118 - 34, 462, cx + side * 118 + 34, 506],
                  BLUSH + (170,))
    # one small frosting smudge on the chin -- same clue, second tell
    c.circle(cx + 58, 532, 15, FROSTING, INK, 4)
    c.circle(cx + 76, 544, 9, FROSTING)
    # whiskers
    for side in (-1, 1):
        for dy, tilt in [(-16, -14), (6, 0), (28, 14)]:
            c.line([(cx + side * 92, 492 + dy),
                    (cx + side * 226, 492 + dy + tilt)], INK, 5)
    # THE PAW: raised in a wave, coated in the cake's pink frosting,
    # toe beans showing, one drip about to fall.
    px, py = 614, 404
    c.circle(px, py, 76, FROSTING, INK, 7)
    for dx, dy, r in [(-46, -44, 21), (-15, -62, 23),
                      (18, -62, 23), (48, -42, 21)]:
        c.circle(px + dx, py + dy, r, FROSTING_DARK, INK, 5)
    c.ellipse([px - 34, py - 6, px + 34, py + 52], FROSTING_DARK, INK, 5)
    c.ellipse([px - 16, py + 52, px + 20, py + 118], FROSTING, INK, 5)
    c.circle(px + 2, py + 142, 13, FROSTING, INK, 5)
    # a short trail of frosting blobs on the table, cake to cat
    for x, y, r in [(640, 858, 17), (592, 876, 13), (548, 862, 10)]:
        c.circle(x, y, r, FROSTING, INK, 4)


def main():
    c = Canvas()
    draw_background(c)
    draw_cake(c)
    draw_cat(c)
    img = c.img.resize((W, H), Image.LANCZOS)
    out_dir = os.path.dirname(os.path.abspath(OUT))
    os.makedirs(out_dir, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)


if __name__ == "__main__":
    main()
