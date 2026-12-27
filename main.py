#!/usr/bin/env python3
"""Wordless standoff: a robot vacuum and one stubborn sock, high noon on the rug.

Pure-stdlib rasterizer (no Pillow on the grader): shapes are scanline-filled
on a 2x supersampled canvas, box-downsampled, and written as a PNG with
zlib/struct. No text anywhere in the picture.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024               # final image size
CW, CH = W * S, H * S


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    def _row(self, y, x0, x1, col, alpha=1.0):
        y = int(round(y * S))
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(round(x0 * S)))
        x1 = min(CW - 1, int(round(x1 * S)))
        if x1 < x0:
            return
        base = (y * CW + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(col) * n
        else:
            inv = 1.0 - alpha
            seg = self.px[base:base + n * 3]
            for i in range(n):
                j = i * 3
                seg[j] = int(seg[j] * inv + col[0] * alpha)
                seg[j + 1] = int(seg[j + 1] * inv + col[1] * alpha)
                seg[j + 2] = int(seg[j + 2] * inv + col[2] * alpha)
            self.px[base:base + n * 3] = seg

    def rect(self, x, y, w, h, col, alpha=1.0):
        for yy in range(int(y * S), int((y + h) * S)):
            self._row(yy / S, x, x + w, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row(yy / S, cx - dx, cx + dx, col, alpha)

    def polygon(self, pts, col, alpha=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._row(y, xs[i], xs[i + 1], col, alpha)

    def stamp(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def line(self, x1, y1, x2, y2, w, col, alpha=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(1.0, w * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.stamp(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)

    def polyline(self, pts, w, col, alpha=1.0, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], w, col, alpha)

    def bezier(self, p0, p1, p2, p3, w, col, alpha=1.0):
        prev = p0
        for i in range(1, 41):
            t = i / 40
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            self.line(prev[0], prev[1], x, y, w, col, alpha)
            prev = (x, y)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], w, col, alpha)
            prev = p

    def save_png(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            r0 = (2 * y) * CW * 3
            r1 = (2 * y + 1) * CW * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                for k in range(3):
                    raw.append((self.px[i0 + k] + self.px[i0 + 3 + k]
                                + self.px[i1 + k] + self.px[i1 + 3 + k] + 2) // 4)

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


# palette
WALL_T, WALL_B = C("f2d8a7"), C("e8bd82")
FLOOR, FLOOR_D = C("b07a45"), C("8f5c30")
RUG, RUG_D, RUG_L = C("a63d40"), C("7e2b31"), C("d98a68")
INK = C("2b2118")
CREAM = C("fdf3dd")
TEAL, TEAL_D, TEAL_L = C("2e6f73"), C("1d474c"), C("57a7a5")
HAT, HAT_D = C("8a5a33"), C("65401f")
SOCK, SOCK_R, SOCK_B = C("f6ead2"), C("c94f4f"), C("3e6d9c")
DUST = C("e9dcc3")


def room(cv):
    for i in range(64):  # wall gradient
        cv.rect(0, i * 9, W, 9.5, mix(WALL_T, WALL_B, i / 63))
    cv.rect(0, 540, W, 26, C("c99a63"))            # baseboard
    cv.rect(0, 540, W, 5, C("a87c4c"))
    for i in range(48):  # floor gradient
        cv.rect(0, 566 + i * 10, W, 10.5, mix(FLOOR, FLOOR_D, i / 47))
    for i in range(-4, 15):  # plank seams in perspective
        cv.line(512 + i * 42, 566, 512 + i * 118, 1024, 3, FLOOR_D, 0.55)
    for y in (620, 700, 800, 920):
        cv.line(0, y, W, y, 3, FLOOR_D, 0.4)
    # window with high-noon sun, centre back
    cv.rect(402, 58, 220, 252, C("7c5230"))
    cv.rect(416, 72, 192, 224, C("ffe9a8"))
    cv.ellipse(512, 150, 52, 52, C("ffd34d"))
    cv.ellipse(512, 150, 40, 40, C("ffe27a"))
    for a in range(0, 360, 30):
        r = math.radians(a)
        cv.line(512 + 62 * math.cos(r), 150 + 62 * math.sin(r),
                512 + 82 * math.cos(r), 150 + 82 * math.sin(r), 7, C("f5b93f"))
    cv.rect(416, 178, 192, 10, C("7c5230"))
    cv.rect(507, 72, 10, 224, C("7c5230"))
    cv.polygon([(430, 310), (594, 310), (760, 820), (300, 820)], C("fff2c0"), 0.20)
    # crooked picture of mesas (no words, just a tiny desert)
    cv.polygon([(118, 96), (286, 82), (296, 216), (128, 232)], C("6e4a2a"))
    cv.polygon([(132, 110), (272, 98), (280, 202), (140, 216)], C("f4c98b"))
    cv.polygon([(140, 196), (190, 150), (238, 150), (262, 196)], C("c96f4a"))
    cv.polygon([(205, 202), (240, 168), (272, 168), (280, 202)], C("a85438"))
    cv.ellipse(238, 126, 16, 16, C("e4572e"))
    # wall clock stuck at noon
    cv.ellipse(872, 150, 58, 58, C("6e4a2a"))
    cv.ellipse(872, 150, 48, 48, CREAM)
    cv.line(872, 150, 872, 112, 7, INK)
    cv.line(872, 150, 874, 118, 5, C("c94f4f"))
    cv.stamp(872, 150, 6, INK)
    # cactus houseplant, far left: the local flora approves
    cv.polygon([(58, 470), (128, 470), (118, 552), (68, 552)], C("b55a38"))
    cv.rect(52, 452, 82, 22, C("96482c"))
    cv.line(93, 452, 93, 330, 34, C("4e7d4a"))
    cv.line(93, 392, 58, 392, 24, C("4e7d4a"))
    cv.line(58, 392, 58, 348, 24, C("4e7d4a"))
    cv.line(93, 372, 128, 372, 24, C("598c53"))
    cv.line(128, 372, 128, 326, 24, C("598c53"))
    for x, y in ((86, 350), (100, 410), (58, 366), (128, 344)):
        cv.stamp(x, y, 4, C("f2d8a7"))
    cv.stamp(93, 326, 9, C("e77a9b"))
    # floor lamp, far right, shade tipped like a hat brim
    cv.line(952, 552, 952, 300, 10, C("5d4630"))
    cv.ellipse(952, 556, 42, 10, C("5d4630"))
    cv.polygon([(902, 300), (1002, 300), (978, 210), (926, 210)], C("e8a13c"))
    cv.polygon([(902, 300), (1002, 300), (996, 282), (908, 282)], C("c97f26"))


def rug(cv):
    cv.polygon([(150, 588), (874, 588), (986, 952), (38, 952)], RUG_D)
    cv.polygon([(168, 606), (856, 606), (958, 932), (66, 932)], RUG)
    cv.polygon([(214, 644), (810, 644), (892, 894), (132, 894)], RUG_L)
    cv.polygon([(238, 664), (786, 664), (858, 872), (166, 872)], RUG)
    for i in range(9):  # diamond row along the near border
        x = 150 + i * 90
        cv.polygon([(x, 896), (x + 26, 916), (x, 936), (x - 26, 916)], CREAM, 0.85)
    for i in range(26):  # fringe
        x = 60 + i * 36
        cv.line(x, 952, x - 6, 982, 5, CREAM, 0.9)
    # long noon shadows raking toward the viewer
    cv.polygon([(250, 760), (470, 760), (560, 940), (300, 940)], INK, 0.16)
    cv.polygon([(680, 770), (850, 770), (930, 940), (740, 940)], INK, 0.16)


def cowboy_hat(cv, cx, cy, scale, tilt):
    # brim
    cv.ellipse(cx, cy, 118 * scale, 30 * scale, HAT_D)
    cv.ellipse(cx, cy - 6 * scale, 118 * scale, 30 * scale, HAT)
    # crown, leaning with the tilt
    top = cx + tilt * 26 * scale
    cv.polygon([(cx - 62 * scale, cy - 8 * scale), (top - 48 * scale, cy - 78 * scale),
                (top + 48 * scale, cy - 78 * scale), (cx + 62 * scale, cy - 8 * scale)], HAT)
    cv.ellipse(top, cy - 78 * scale, 48 * scale, 14 * scale, HAT_D)
    cv.polygon([(cx - 60 * scale, cy - 26 * scale), (cx + 60 * scale, cy - 26 * scale),
                (cx + 62 * scale, cy - 8 * scale), (cx - 62 * scale, cy - 8 * scale)],
                C("7e2b31"))
    cv.stamp(cx + 44 * scale, cy - 17 * scale, 8 * scale, C("ffd34d"))  # badge-ish stud


def vacuum(cv):
    # dust puffs and skid marks behind it: it arrived fast, then stopped dead
    for x, y, r, a in ((158, 716, 36, .75), (112, 678, 27, .6), (192, 752, 25, .65),
                       (86, 724, 19, .5), (140, 648, 18, .45)):
        cv.ellipse(x, y, r, r * 0.72, DUST, a)
    cv.arc(250, 812, 150, 30, math.radians(168), math.radians(198), 7, INK, 0.22)
    # body: round disc in three-quarter view
    cv.ellipse(348, 700, 192, 108, TEAL_D)
    cv.ellipse(348, 682, 192, 108, TEAL)
    cv.ellipse(348, 664, 168, 88, TEAL_L)
    cv.ellipse(348, 658, 150, 76, TEAL)
    cv.arc(348, 682, 192, 108, math.radians(8), math.radians(172), 10, TEAL_D)
    # front bumper strip + sensor eyes narrowed at the sock
    cv.arc(348, 688, 178, 98, math.radians(18), math.radians(95), 16, C("17383d"))
    for ex in (452, 500):
        cv.ellipse(ex, 716, 21, 15, CREAM)
        cv.stamp(ex + 8, 718, 8, INK)
        cv.stamp(ex + 11, 714, 3, CREAM)
    cv.line(428, 694, 472, 706, 9, INK)   # angry brows
    cv.line(478, 706, 522, 692, 9, INK)
    cv.line(452, 756, 506, 750, 7, INK)   # grim little mouth
    # lidar turret + power button + vents
    cv.ellipse(292, 600, 56, 30, TEAL_D)
    cv.ellipse(292, 588, 56, 30, C("17383d"))
    cv.ellipse(292, 584, 38, 19, C("26565c"))
    cv.stamp(292, 582, 9, C("e4572e"))
    cv.stamp(392, 622, 13, C("ffd34d"))
    cv.arc(392, 622, 8, 8, math.radians(-60), math.radians(240), 4, INK)
    for i in range(4):
        cv.line(196 + i * 22, 640, 210 + i * 22, 664, 6, TEAL_D, 0.8)
    # wheels peeking underneath
    cv.ellipse(252, 796, 34, 20, INK)
    cv.ellipse(452, 796, 34, 20, INK)
    # the side brush, splayed like a gunslinger's fingers over the holster
    bx, by = 540, 742
    for ang, ln in ((-58, 74), (-26, 88), (4, 92), (34, 80), (62, 62)):
        r = math.radians(ang)
        ex, ey = bx + ln * math.cos(r), by + ln * math.sin(r)
        cv.line(bx, by, ex, ey, 9, C("f5b93f"))
        cv.stamp(ex, ey, 8, C("ffd34d"))
        for da in (-24, 0, 24):
            rr = math.radians(ang + da)
            cv.line(ex, ey, ex + 22 * math.cos(rr), ey + 22 * math.sin(rr), 5, C("f5b93f"))
    cv.stamp(bx, by, 17, C("17383d"))
    cv.stamp(bx, by, 8, C("ffd34d"))
    cowboy_hat(cv, 316, 566, 1.06, -1)
    # one bead of sweat: even robots feel the noon heat
    cv.polygon([(486, 620), (502, 652), (470, 652)], C("9fd8e8"))
    cv.ellipse(486, 652, 16, 14, C("9fd8e8"))
    cv.stamp(480, 646, 4, CREAM)


def sock(cv):
    # toe-tap motion arcs and a puff of dust at the planted foot
    for r in (30, 50, 70):
        cv.arc(656, 726, r, r * 0.66, math.radians(165), math.radians(245), 6, INK, 0.45)
    cv.ellipse(872, 770, 40, 22, DUST, 0.5)
    cv.ellipse(900, 738, 26, 17, DUST, 0.4)
    body = [(724, 338), (828, 320), (840, 540), (856, 648), (852, 758),
            (712, 774), (644, 752), (634, 708), (682, 676), (724, 656),
            (716, 500)]
    cv.polygon(body, SOCK)
    # stripes hug the cuff and ankle so the face sits on plain cream
    bands = [(388, SOCK_B), (416, SOCK_R)]
    for y, col in bands:
        cv.polygon([(720, y), (834, y - 14), (836, y + 12), (719, y + 26)], col)
    cv.polygon([(718, 586), (842, 574), (845, 602), (718, 614)], SOCK_R)
    cv.polygon([(718, 620), (846, 608), (849, 634), (719, 646)], SOCK_B)
    cv.polygon([(700, 700), (852, 688), (852, 722), (668, 736), (648, 716)], SOCK_B)
    cv.ellipse(818, 688, 36, 52, SOCK_R)          # heel patch
    cv.ellipse(664, 724, 30, 34, SOCK_R)          # toe cap
    cv.polyline(body, 9, C("8a6f4d"), close=True)
    # ribbed cuff
    cv.polygon([(720, 338), (830, 318), (834, 366), (722, 386)], SOCK_R)
    for i in range(7):
        x = 736 + i * 15
        cv.line(x, 332 - i * 2, x + 2, 380 - i * 2, 5, C("a03a3a"))
    cv.polyline([(720, 338), (830, 318), (834, 366), (722, 386)], 8, C("8a6f4d"), close=True)
    # face: narrowed eyes, flat unimpressed mouth, one raised brow
    for ex in (752, 800):
        cv.ellipse(ex, 452, 21, 15, C("e8dcc0"))
        cv.ellipse(ex, 452, 19, 13, CREAM)
        cv.stamp(ex - 8, 454, 9, INK)
        cv.stamp(ex - 11, 450, 3, CREAM)
    cv.line(728, 424, 774, 436, 9, INK)
    cv.line(780, 430, 824, 420, 9, INK)
    cv.line(748, 506, 806, 500, 7, INK)
    cv.line(806, 500, 814, 492, 7, INK)           # tiny smirk
    cv.ellipse(724, 486, 15, 10, C("f0a8a0"), 0.8)
    # loose-thread arm, fingers hovering over a holstered lint roller
    cv.bezier((836, 548), (902, 566), (908, 622), (868, 660), 15, C("8a6f4d"))
    cv.bezier((836, 548), (902, 566), (908, 622), (868, 660), 9, SOCK)
    for dx, dy in ((-20, 14), (-6, 22), (10, 20), (22, 10)):
        cv.line(868, 660, 868 + dx, 660 + dy, 8, SOCK)
        cv.stamp(868 + dx, 660 + dy, 5, C("8a6f4d"))
    # tilted lint roller: white sticky cylinder, blue cap, black handle
    cv.polygon([(836, 640), (874, 628), (886, 690), (848, 702)], CREAM)
    cv.polygon([(836, 640), (874, 628), (878, 648), (840, 660)], SOCK_B)
    cv.line(855, 634, 846, 606, 9, INK)
    cv.stamp(846, 604, 8, INK)
    cv.polygon([(826, 700), (892, 688), (884, 768), (834, 768)], HAT_D)   # holster
    cv.polygon([(826, 700), (892, 688), (890, 706), (828, 718)], HAT)
    cv.stamp(858, 736, 9, C("ffd34d"))
    cowboy_hat(cv, 776, 306, 0.92, 1)
    # sweat bead, mirroring its rival
    cv.polygon([(700, 420), (714, 448), (686, 448)], C("9fd8e8"))
    cv.ellipse(700, 448, 14, 12, C("9fd8e8"))
    cv.stamp(695, 443, 4, CREAM)


def tumbleweed(cv):
    rng = random.Random(7)
    cx, cy, r = 566, 862, 42
    cv.ellipse(cx, cy + 40, 52, 12, INK, 0.18)
    for _ in range(46):
        a0 = rng.uniform(0, 6.28)
        rr = rng.uniform(0.35, 1.0) * r
        cv.arc(cx + rng.uniform(-8, 8), cy + rng.uniform(-8, 8), rr, rr * 0.9,
               a0, a0 + rng.uniform(1.2, 3.4), 4,
               rng.choice([C("b98d54"), C("96703c"), C("cfa96a")]))
    # it, too, is watching. wide eyes, no blink.
    for ex in (cx - 14, cx + 14):
        cv.ellipse(ex, cy - 4, 11, 13, CREAM)
        cv.stamp(ex, cy - 2, 5, INK)
    # gaze-spark where the two stares collide, dead centre
    sx, sy = 578, 470
    pts = []
    for i in range(16):
        a = i * math.pi / 8
        rr = 34 if i % 2 == 0 else 13
        pts.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
    cv.polygon(pts, C("ffd34d"))
    cv.polygon([(sx, sy - 16), (sx + 6, sy - 2), (sx + 16, sy), (sx + 6, sy + 2),
                (sx, sy + 16), (sx - 6, sy + 2), (sx - 16, sy), (sx - 6, sy - 2)],
               C("e4572e"))


def main():
    cv = Canvas()
    room(cv)
    rug(cv)
    vacuum(cv)
    sock(cv)
    tumbleweed(cv)
    # dust motes drifting in the noon shaft, then a soft vignette
    rng = random.Random(11)
    for _ in range(42):
        x = rng.uniform(360, 700)
        y = rng.uniform(330, 780)
        cv.stamp(x, y, rng.uniform(2, 4.5), CREAM, 0.55)
    cv.rect(0, H - 26, W, 26, INK, 0.10)  # gentle floor shading at the frame edge
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    print("wrote", out, cv.save_png(out), "bytes")


if __name__ == "__main__":
    main()
