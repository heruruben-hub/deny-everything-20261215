#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

A procedural editorial cartoon drawn with a hand-written rasterizer
(polygons / ellipses / thick lines) and a hand-written PNG encoder.
Python standard library only -- no PIL, no third-party packages.

Scene: a golden retriever sits proudly in the middle of an exploded
sofa cushion, white stuffing everywhere, wearing the calm expression
of a dog who is absolutely certain nothing has happened.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for anti-aliased edges

# --- palette -------------------------------------------------------------
INK = (74, 47, 32)          # warm dark-brown outline
WALL = (243, 226, 199)
WALL_STRIPE = (238, 216, 184)
FLOOR = (176, 122, 79)
FLOOR_DARK = (148, 98, 60)
RUG = (46, 125, 123)
RUG_RING = (222, 184, 110)
SOFA = (46, 125, 123)
SOFA_DARK = (33, 95, 94)
SOFA_LIGHT = (72, 155, 150)
CUSHION = (217, 93, 78)     # coral exploded cushion
CUSHION_DARK = (178, 66, 54)
CUSHION_DOT = (247, 213, 160)
FLUFF = (252, 250, 244)
FLUFF_SHADE = (214, 219, 224)
FLUFF_LINE = (178, 188, 198)
GOLD = (227, 168, 59)
GOLD_LIGHT = (240, 186, 82)
GOLD_DARK = (196, 127, 38)
CREAM = (247, 223, 167)
NOSE = (52, 38, 34)
COLLAR = (190, 52, 48)
TAG = (240, 200, 84)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB rasterizer. All coordinates are in final-image pixels;
    internally everything is scaled by SS and box-downsampled."""

    def __init__(self, w, h, bg):
        self.w, self.h = w * SS, h * SS
        self.buf = bytearray(bytes(bg) * (self.w * self.h))

    # -- low level --------------------------------------------------------
    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    # -- shapes -----------------------------------------------------------
    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i] - 0.5)),
                           int(math.floor(xs[i + 1] - 0.5)), color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y_lo = max(0, int(math.floor(cy - ry)))
        y_hi = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y_lo, y_hi + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._span(y, int(math.ceil(cx - dx - 0.5)),
                       int(math.floor(cx + dx - 0.5)), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        pts = []
        for cx, cy, start in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                              (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for i in range(9):
                t = math.radians(start + 90 * i / 8)
                pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        self.polygon(pts, color)

    def rect(self, x0, y0, x1, y1, color):
        self.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)

    def line(self, p1, p2, width, color):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def polyline(self, pts, width, color, closed=False):
        seq = list(pts) + ([pts[0]] if closed else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a, b, width, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color):
        steps = max(8, int(abs(end_deg - start_deg) / 6))
        pts = []
        for i in range(steps + 1):
            t = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.polyline(pts, width, color)

    def dashed(self, pts, width, color, dash=14, gap=10):
        for a, b in zip(pts, pts[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            d = 0.0
            while d < length:
                e = min(length, d + dash)
                p1 = (a[0] + (b[0] - a[0]) * d / length,
                      a[1] + (b[1] - a[1]) * d / length)
                p2 = (a[0] + (b[0] - a[0]) * e / length,
                      a[1] + (b[1] - a[1]) * e / length)
                self.line(p1, p2, width, color)
                d = e + gap

    # -- composite helpers --------------------------------------------------
    def fluff(self, cx, cy, r):
        """One puff of cushion stuffing: shaded cluster of white blobs."""
        blobs = [(0, 0, 1.0), (-0.62, 0.18, 0.62), (0.62, 0.15, 0.66),
                 (-0.3, -0.45, 0.58), (0.34, -0.42, 0.6), (0, 0.42, 0.66)]
        for dx, dy, s in blobs:  # soft shadow underneath
            self.circle(cx + dx * r + r * 0.10, cy + dy * r + r * 0.16,
                        r * s, FLUFF_SHADE)
        for dx, dy, s in blobs:
            self.circle(cx + dx * r, cy + dy * r, r * s, FLUFF)
        if r >= 16:  # a couple of inner curls so it reads as stuffing
            self.arc(cx - r * 0.15, cy + r * 0.05, r * 0.36, r * 0.27,
                     210, 470, max(2.2, r * 0.07), FLUFF_LINE)

    def fluff_pile(self, cx, cy, spread, r):
        """A drift of stuffing: overlapping puffs along a mound."""
        for dx, dy, s in ((-1.0, 0.25, 0.8), (-0.55, -0.1, 1.0),
                          (0.0, -0.3, 1.15), (0.55, -0.08, 1.0),
                          (1.0, 0.28, 0.78), (-0.25, 0.3, 0.9),
                          (0.3, 0.32, 0.88)):
            self.fluff(cx + dx * spread, cy + dy * r, r * s)

    def downsample(self):
        """Box-filter SS x SS blocks down to the final resolution."""
        w, h = self.w // SS, self.h // SS
        out = bytearray(w * h * 3)
        src, sw = self.buf, self.w
        for y in range(h):
            row0 = (y * SS) * sw * 3
            row1 = (y * SS + 1) * sw * 3
            base = y * w * 3
            for x in range(w):
                i0 = row0 + x * SS * 3
                i1 = row1 + x * SS * 3
                o = base + x * 3
                out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
                out[o + 1] = (src[i0 + 1] + src[i0 + 4] +
                              src[i1 + 1] + src[i1 + 4]) >> 2
                out[o + 2] = (src[i0 + 2] + src[i0 + 5] +
                              src[i1 + 2] + src[i1 + 5]) >> 2
        return bytes(out)



def _rot_rect(cx, cy, w, h, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
            for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                           (w / 2, h / 2), (-w / 2, h / 2))]


def draw_room(c):
    c.rect(0, 0, W, 724, WALL)
    for x in range(0, W, 128):  # subtle wallpaper stripes
        c.rect(x, 0, x + 64, 724, WALL_STRIPE)
    c.rect(0, 700, W, 730, (250, 240, 222))       # baseboard
    c.rect(0, 724, W, H, FLOOR)
    for y in (770, 824, 884, 950):                # floor planks
        c.line((0, y), (W, y), 4, FLOOR_DARK)
    for x, y in ((180, 724), (520, 770), (840, 724), (330, 824),
                 (700, 884), (120, 884), (900, 950), (470, 950)):
        c.line((x, y), (x, y + 52), 4, FLOOR_DARK)
    c.ellipse(512, 902, 392, 104, RUG)            # rug
    c.ellipse(512, 902, 356, 88, RUG_RING)
    c.ellipse(512, 902, 326, 74, RUG)

    # Picture frame knocked crooked by the explosion (left).
    c.polygon(_rot_rect(222, 178, 204, 154, -8), INK)
    c.polygon(_rot_rect(222, 178, 178, 128, -8), (214, 232, 238))
    c.circle(168, 138, 24, TAG)                   # sun
    c.polygon([(140, 232), (222, 158), (292, 224), (300, 244),
               (148, 248)], (110, 168, 110))      # hills
    # Portrait frame (right) with a paw print.
    c.polygon(_rot_rect(806, 182, 158, 198, 5), INK)
    c.polygon(_rot_rect(806, 182, 132, 172, 5), (250, 240, 222))
    c.ellipse(806, 214, 34, 27, GOLD_DARK)
    for dx, dy in ((-44, -34), (-16, -52), (16, -52), (44, -34)):
        c.ellipse(806 + dx, 214 + dy, 13, 18, GOLD_DARK)
    # Wall clock, hands stopped at the moment of the incident.
    c.circle(512, 128, 58, INK)
    c.circle(512, 128, 49, WHITE)
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        c.line((512 + 40 * math.cos(t), 128 + 40 * math.sin(t)),
               (512 + 46 * math.cos(t), 128 + 46 * math.sin(t)), 4, INK)
    c.line((512, 128), (512, 94), 7, INK)
    c.line((512, 128), (540, 142), 7, INK)
    c.circle(512, 128, 7, COLLAR)


def draw_sofa(c):
    c.ellipse(512, 856, 430, 52, (140, 92, 56))   # floor shadow
    for x in (215, 770):                          # legs
        c.polygon([(x, 800), (x + 38, 800), (x + 30, 862),
                   (x + 6, 862)], INK)
    c.rounded_rect(128, 322, 896, 688, 64, SOFA)  # backrest
    c.rounded_rect(128, 322, 896, 688, 64, SOFA)
    c.arc(512, 505, 384, 183, 180, 360, 6, SOFA_DARK)
    for x in (320, 512, 704):                     # backrest seams
        c.line((x, 348), (x, 660), 5, SOFA_DARK)
    for x in (224, 416, 608, 800):                # tufting buttons
        for y in (430, 545):
            c.circle(x, y, 9, SOFA_DARK)
            c.circle(x - 3, y - 3, 3, SOFA_LIGHT)
    c.rounded_rect(178, 640, 846, 822, 36, SOFA_DARK)   # seat base
    c.rounded_rect(205, 608, 428, 726, 34, SOFA_LIGHT)  # side cushions
    c.rounded_rect(596, 608, 819, 726, 34, SOFA_LIGHT)
    for x0 in (92, 788):                          # arms
        c.rounded_rect(x0, 492, x0 + 144, 806, 52, (40, 112, 110))
        c.ellipse(x0 + 72, 512, 72, 34, SOFA_LIGHT)
        c.arc(x0 + 72, 512, 72, 34, 180, 360, 5, SOFA_DARK)


def draw_exploded_cushion(c):
    # Stuffing mound bursting out of the split seam, behind the dog.
    c.fluff_pile(512, 648, 168, 56)
    c.fluff(318, 612, 44)
    c.fluff(706, 612, 44)

    left = [(218, 622), (442, 596), (402, 644), (448, 680), (396, 716),
            (442, 756), (310, 798), (232, 716)]
    right = [(806, 622), (582, 596), (622, 644), (576, 680), (628, 716),
             (582, 756), (714, 798), (792, 716)]
    for half in (left, right):
        c.polygon(half, CUSHION)
        c.polyline(half, 6, INK, closed=True)
    for x, y in ((300, 676), (352, 716), (300, 748), (724, 676),
                 (672, 716), (724, 748), (330, 640), (694, 640)):
        c.circle(x, y, 11, CUSHION_DOT)           # cushion pattern
    # Ripped fabric flaps sticking up either side of the dog.
    for flap in ([(442, 596), (396, 536), (360, 616)],
                 [(582, 596), (628, 536), (664, 616)]):
        c.polygon(flap, CUSHION_DARK)
        c.polyline(flap, 5, INK, closed=True)
    # Folded-back torn flaps.
    c.polygon([(268, 752), (176, 812), (330, 806)], CUSHION_DARK)
    c.polyline([(268, 752), (176, 812), (330, 806)], 5, INK, closed=True)
    c.polygon([(756, 752), (848, 812), (694, 806)], CUSHION_DARK)
    c.polyline([(756, 752), (848, 812), (694, 806)], 5, INK, closed=True)
    # Ripped stitching along both jagged seam edges.
    c.dashed([(442, 596), (402, 644), (448, 680), (396, 716),
              (442, 756)], 5, (250, 240, 222))
    c.dashed([(582, 596), (622, 644), (576, 680), (628, 716),
              (582, 756)], 5, (250, 240, 222))
    # Dangling loose threads.
    c.polyline([(402, 644), (368, 692), (384, 738)], 4, INK)
    c.polyline([(622, 644), (656, 692), (640, 738)], 4, INK)
    c.circle(384, 744, 7, TAG)
    c.circle(640, 744, 7, TAG)


def draw_dog(c):
    # Tail curling out to the right, stuffing stuck to the tip.
    c.polyline([(622, 786), (726, 820), (794, 772), (802, 700)],
               48, GOLD_DARK)
    c.rot_ellipse(802, 692, 34, 52, 18, CREAM)
    # Haunches and hind paws.
    c.rot_ellipse(388, 756, 88, 72, -24, GOLD)
    c.rot_ellipse(636, 756, 88, 72, 24, GOLD)
    for cx in (348, 676):
        c.ellipse(cx, 848, 60, 30, GOLD_LIGHT)
        c.arc(cx, 848, 60, 30, 0, 180, 5, INK)
        for dx in (-22, 0, 22):
            c.line((cx + dx, 838), (cx + dx, 862), 4, INK)
    # Upright, proud body with a cream chest.
    c.ellipse(512, 682, 158, 178, GOLD)
    c.arc(512, 682, 158, 178, 0, 360, 6, INK)
    # Straight front legs planted either side, like nothing is wrong.
    for x in (450, 574):
        c.line((x, 660), (x - 2, 822), 62, (219, 155, 50))
    c.ellipse(512, 706, 96, 142, CREAM)
    for x in (450, 574):
        c.line((x - 31, 742), (x - 33, 818), 5, INK)
        c.line((x + 31, 742), (x + 29, 818), 5, INK)
        c.ellipse(x - 2, 842, 50, 29, GOLD_LIGHT)
        c.arc(x - 2, 842, 50, 29, 0, 180, 5, INK)
        for dx in (-18, 2, 22):
            c.line((x - 2 + dx, 834), (x - 2 + dx, 858), 4, INK)
    # Red collar with a gold tag.
    c.arc(512, 516, 112, 78, 18, 162, 28, COLLAR)
    c.circle(512, 598, 21, TAG)
    c.arc(512, 598, 21, 21, 0, 360, 4, INK)
    c.circle(512, 598, 6, COLLAR)

    # Floppy ears behind the head.
    c.rot_ellipse(362, 448, 58, 124, 14, GOLD_DARK)
    c.rot_ellipse(662, 448, 58, 124, -14, GOLD_DARK)
    c.rot_ellipse(372, 462, 30, 88, 14, GOLD)
    c.rot_ellipse(652, 462, 30, 88, -14, GOLD)
    # Head, facing the camera dead-on.
    c.ellipse(512, 422, 168, 148, GOLD_LIGHT)
    c.arc(512, 422, 168, 148, 0, 360, 6, INK)
    c.ellipse(424, 502, 64, 48, CREAM)            # cheeks
    c.ellipse(600, 502, 64, 48, CREAM)
    c.ellipse(398, 484, 26, 16, (238, 170, 130))  # faint blush
    c.ellipse(626, 484, 26, 16, (238, 170, 130))

    # Innocently raised eyebrows.
    c.arc(442, 372, 36, 20, 195, 345, 8, INK)
    c.arc(582, 372, 36, 20, 195, 345, 8, INK)
    # Calm, half-lidded eyes looking straight at the viewer.
    for cx in (442, 582):
        c.ellipse(cx, 412, 31, 28, WHITE)
        c.circle(cx, 418, 15, INK)
        c.circle(cx + 5, 412, 5, WHITE)
        c.ellipse(cx, 396, 33, 20, GOLD_LIGHT)    # lowered eyelid
        c.arc(cx, 404, 32, 24, 195, 345, 6, INK)  # lid line
    # Muzzle, nose, and a small smug closed-mouth smile.
    c.ellipse(512, 492, 90, 64, CREAM)
    c.arc(512, 492, 90, 64, 15, 165, 5, INK)
    c.ellipse(512, 460, 36, 25, NOSE)
    c.polygon([(488, 472), (536, 472), (512, 494)], NOSE)
    c.ellipse(498, 450, 11, 7, (140, 118, 110))
    c.line((512, 492), (512, 510), 5, INK)
    c.arc(512, 492, 46, 34, 28, 152, 6, INK)
    for x, y in ((466, 486), (478, 500), (558, 486), (546, 500)):
        c.circle(x, y, 3, GOLD_DARK)              # whisker dots

    # Incriminating stuffing stuck to the suspect.
    c.fluff(446, 288, 30)                         # on top of the head
    c.fluff(348, 548, 23)                         # on the ear
    c.fluff(634, 524, 19)                         # on the cheek
    c.fluff(574, 806, 20)                         # on a front leg


def draw_fluff_everywhere(c):
    # Drifts piled on the seat, arms and floor.
    c.fluff_pile(268, 762, 56, 32)
    c.fluff_pile(756, 762, 56, 32)
    c.fluff(164, 536, 32)
    c.fluff(862, 530, 36)
    c.fluff_pile(238, 912, 92, 38)
    c.fluff_pile(792, 918, 92, 38)
    c.fluff_pile(512, 928, 118, 30)
    c.fluff(120, 838, 30)
    c.fluff(908, 846, 30)
    # Puffs still airborne all over the room.
    for x, y, r in ((148, 300, 27), (258, 212, 20), (356, 146, 24),
                    (662, 142, 20), (764, 252, 30), (884, 362, 24),
                    (116, 452, 20), (910, 468, 21), (296, 362, 18),
                    (728, 384, 18), (206, 646, 22), (824, 652, 22),
                    (428, 202, 16), (596, 214, 15), (176, 122, 17),
                    (856, 96, 18), (84, 660, 18), (946, 668, 18)):
        c.fluff(x, y, r)
    # Loose strands drifting down.
    for x, y in ((330, 286), (690, 300), (196, 560), (838, 584),
                 (452, 120), (580, 96), (140, 742), (892, 752)):
        c.arc(x, y, 22, 12, 200, 390, 4, FLUFF_LINE)


def render():
    c = Canvas(W, H, WALL)
    draw_room(c)
    draw_sofa(c)
    draw_exploded_cushion(c)
    draw_dog(c)
    draw_fluff_everywhere(c)
    c.polyline([(14, 14), (W - 14, 14), (W - 14, H - 14), (14, H - 14)],
               8, INK, closed=True)               # editorial border
    return c.downsample()


def write_png(path, rgb, w, h):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)                             # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    rgb = render()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, rgb, W, H)
    except OSError:
        path = "./entry.png"
        size = write_png(path, rgb, W, H)
    print(f"Wrote {path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
