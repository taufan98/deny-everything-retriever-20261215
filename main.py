#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, total innocence.

Deterministic editorial cartoon drawn with the Python standard library only.
Rendered at 2x supersampling with scanline raster shapes, then box-downsampled
to 1024x1024 and written as a PNG via zlib/struct.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2
RW, RH = W * SS, H * SS

# Palette
INK = (74, 46, 31)          # warm dark-brown outline
WALL_TOP = (246, 231, 205)
WALL_BOT = (238, 214, 178)
FLOOR = (176, 124, 82)
FLOOR_D = (150, 102, 64)
SOFA = (47, 111, 106)
SOFA_D = (36, 88, 85)
SOFA_L = (72, 138, 131)
SOFA_XD = (28, 70, 68)
GOLD = (233, 168, 78)
GOLD_L = (247, 196, 116)
GOLD_D = (201, 126, 51)
EAR = (190, 112, 44)
CREAM = (252, 240, 214)
FLUFF = (255, 252, 244)
FLUFF_S = (226, 222, 208)
NOSE = (58, 38, 34)
RED = (196, 62, 56)
PINK = (240, 170, 150)


class Canvas:
    def __init__(self):
        self.px = bytearray(RW * RH * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= RH:
            return
        x0 = max(0, int(x0)); x1 = min(RW - 1, int(x1))
        if x1 < x0:
            return
        i = (y * RW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def span_alpha(self, y, x0, x1, color, a):
        if y < 0 or y >= RH:
            return
        x0 = max(0, int(x0)); x1 = min(RW - 1, int(x1))
        ia = 1.0 - a
        r, g, b = color
        base = y * RW * 3
        for x in range(x0, x1 + 1):
            i = base + x * 3
            self.px[i] = int(self.px[i] * ia + r * a)
            self.px[i + 1] = int(self.px[i + 1] * ia + g * a)
            self.px[i + 2] = int(self.px[i + 2] * ia + b * a)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color)

    def vgrad(self, x, y, w, h, top, bot):
        y0, y1 = int(y * SS), int((y + h) * SS)
        for yy in range(y0, y1):
            t = (yy - y0) / max(1, y1 - y0 - 1)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(yy, x * SS, (x + w) * SS - 1, c)

    def polygon(self, pts, color, alpha=None):
        """Scanline fill; pts in final-image coordinates."""
        P = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in P]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(P)
        edges = [(P[i], P[(i + 1) % n]) for i in range(n)]
        for yy in range(max(0, y0), min(RH - 1, y1) + 1):
            yc = yy + 0.5
            xs = []
            for (ax, ay), (bx, by) in edges:
                if (ay <= yc < by) or (by <= yc < ay):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self.span(yy, xs[i], xs[i + 1], color)
                else:
                    self.span_alpha(yy, xs[i], xs[i + 1], color, alpha)

    def ellipse_pts(self, cx, cy, rx, ry, rot=0.0, n=64):
        ca, sa = math.cos(rot), math.sin(rot)
        return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                 cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                for t in (2 * math.pi * i / n for i in range(n))]

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=None):
        self.polygon(self.ellipse_pts(cx, cy, rx, ry, rot), color, alpha)

    def disc(self, cx, cy, r, color):
        # direct scanline disc (fast path for stroke stamps)
        cxr, cyr, rr = cx * SS, cy * SS, r * SS
        for yy in range(int(cyr - rr), int(cyr + rr) + 1):
            dy = yy + 0.5 - cyr
            if abs(dy) >= rr:
                continue
            dx = math.sqrt(rr * rr - dy * dy)
            self.span(yy, cxr - dx, cxr + dx, color)

    def stroke(self, pts, width, color, closed=False):
        """Thick polyline by stamping discs along segments."""
        r = width / 2.0
        seq = list(pts) + ([pts[0]] if closed else [])
        for (ax, ay), (bx, by) in zip(seq, seq[1:]):
            d = math.hypot(bx - ax, by - ay)
            steps = max(1, int(d / max(1.5, r * 0.55)))
            for i in range(steps + 1):
                t = i / steps
                self.disc(ax + (bx - ax) * t, ay + (by - ay) * t, r, color)

    def shape(self, pts, fill, ink_w=5.0, ink=INK):
        self.polygon(pts, fill)
        if ink_w:
            self.stroke(pts, ink_w, ink, closed=True)

    def blob(self, cx, cy, rx, ry, fill, ink_w=5.0, rot=0.0, ink=INK):
        self.shape(self.ellipse_pts(cx, cy, rx, ry, rot), fill, ink_w, ink)


def bez(p0, p1, p2, p3=None, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        if p3 is None:
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        else:
            x = ((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
                 + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0])
            y = ((1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
                 + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def rrect_pts(x, y, w, h, r):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(9):
            a = math.radians(a0 + i * 11.25)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def fluff_puff(c, cx, cy, r, rng, outline=True):
    """A cloud of stuffing: overlapping white lobes with soft shadow."""
    j = lambda v: v + rng.uniform(-0.14, 0.14)
    lobes = [(0, 0, 1.0), (j(-0.62), j(0.18), rng.uniform(0.55, 0.8)),
             (j(0.62), j(0.16), rng.uniform(0.55, 0.82)),
             (j(-0.3), j(-0.42), rng.uniform(0.5, 0.78)),
             (j(0.34), j(-0.4), rng.uniform(0.5, 0.75)), (j(0), j(0.34), 0.7)]
    for dx, dy, s in lobes:
        c.ellipse(cx + dx * r, cy + dy * r + r * 0.10, r * s, r * s * 0.82, FLUFF_S)
    for dx, dy, s in lobes:
        c.ellipse(cx + dx * r, cy + dy * r, r * s, r * s * 0.82, FLUFF)
    if outline:
        # sparse soft arcs on top lobes only, keeps it airy
        for dx, dy, s in lobes[3:5]:
            arc = [(cx + dx * r + r * s * math.cos(a),
                    cy + dy * r + r * s * 0.82 * math.sin(a))
                   for a in [math.radians(v) for v in range(190, 356, 14)]]
            c.stroke(arc, 2.2, (208, 202, 186))
    # a few fibre ticks
    for _ in range(7):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.1, 0.7) * r
        x, y = cx + d * math.cos(a), cy + d * math.sin(a) * 0.8
        c.stroke([(x, y), (x + rng.uniform(-9, 9), y + rng.uniform(-4, 4))],
                 2.2, (214, 208, 192))


def draw():
    c = Canvas()
    rng = random.Random(20261215)

    # ---------- room ----------
    c.vgrad(0, 0, W, 712, WALL_TOP, WALL_BOT)
    # subtle wall panels
    for x in (64, 320, 704, 960):
        c.stroke([(x, 40), (x, 690)], 3, (232, 208, 170))
    c.rect(0, 688, W, 26, (226, 198, 158))            # skirting
    c.stroke([(0, 688), (W, 688)], 4, (205, 176, 132))
    # floor
    c.vgrad(0, 714, W, 310, FLOOR, FLOOR_D)
    for i, y in enumerate(range(752, 1024, 52)):
        c.stroke([(0, y), (W, y)], 3.5, (138, 92, 56))
    for x in range(-200, 1200, 190):
        c.stroke([(x, 714), (x - 90, 1024)], 3, (146, 98, 60))
    # rug
    c.blob(512, 918, 430, 96, (178, 84, 70), 5)
    c.blob(512, 918, 392, 78, (196, 104, 86), 0)
    c.blob(512, 918, 330, 56, (178, 84, 70), 0)

    # crooked picture frame (collateral damage)
    def rot_pts(pts, cx, cy, deg):
        a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
        return [(cx + (x - cx) * ca - (y - cy) * sa,
                 cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]
    frame = rot_pts(rrect_pts(96, 96, 190, 150, 6), 191, 171, -9)
    c.shape(frame, (146, 96, 58), 5)
    inner = rot_pts(rrect_pts(114, 114, 154, 114, 4), 191, 171, -9)
    c.shape(inner, (196, 220, 222), 3)
    sun = rot_pts([(150, 150)], 191, 171, -9)[0]
    c.disc(sun[0], sun[1], 20, (246, 196, 92))
    hill = rot_pts([(114, 228), (170, 168), (216, 206), (248, 176), (268, 228)], 191, 171, -9)
    c.polygon(hill, (122, 168, 120))
    # small frame, right, also askew the other way
    frame2 = rot_pts(rrect_pts(768, 108, 140, 112, 6), 838, 164, 7)
    c.shape(frame2, (146, 96, 58), 5)
    inner2 = rot_pts(rrect_pts(784, 124, 108, 80, 4), 838, 164, 7)
    c.shape(inner2, (250, 238, 214), 3)
    bone = rot_pts([(812, 164), (864, 164)], 838, 164, 7)
    c.stroke(bone, 15, (214, 180, 140))
    for bx, by in ((810, 154), (810, 174), (866, 154), (866, 174)):
        p = rot_pts([(bx, by)], 838, 164, 7)[0]
        c.disc(p[0], p[1], 11, (214, 180, 140))

    # ---------- sofa ----------
    # shadow
    c.ellipse(512, 806, 452, 44, (120, 78, 48), alpha=0.45)
    # back
    c.shape(rrect_pts(128, 288, 768, 330, 46), SOFA, 6)
    c.shape(rrect_pts(150, 308, 724, 290, 38), SOFA_D, 0)
    # back cushions (three, seams)
    for i, x in enumerate((168, 408, 648)):
        c.shape(rrect_pts(x, 326, 208, 262, 30), SOFA_L if i != 1 else SOFA, 4.5)
        # button tufts
        for bx in (x + 52, x + 104, x + 156):
            for by in (392, 470):
                c.disc(bx, by, 6, SOFA_XD)
                c.stroke([(bx - 16, by - 14), (bx, by)], 2.5, SOFA_D)
                c.stroke([(bx + 16, by - 14), (bx, by)], 2.5, SOFA_D)
    # seat base
    c.shape(rrect_pts(128, 596, 768, 178, 30), SOFA_D, 6)
    # intact side seat cushions, slightly squished
    c.shape(rrect_pts(196, 574, 216, 104, 26), SOFA_L, 5)
    c.shape(rrect_pts(612, 574, 216, 104, 26), SOFA_L, 5)
    c.stroke(bez((216, 606), (300, 590), (392, 606)), 3.5, SOFA_D)
    c.stroke(bez((632, 606), (716, 590), (808, 606)), 3.5, SOFA_D)
    # arms
    for x in (84, 812):
        c.shape(rrect_pts(x, 438, 128, 336, 44), SOFA, 6)
        c.shape(rrect_pts(x + 14, 456, 100, 120, 36), SOFA_L, 0)
        c.stroke(bez((x + 24, 700), (x + 64, 716), (x + 104, 700)), 3.5, SOFA_XD)
    # legs
    for x in (168, 820):
        c.shape([(x, 770), (x + 34, 770), (x + 28, 822), (x + 6, 822)], (110, 72, 44), 4.5)

    # ---------- exploded middle cushion ----------
    # dark cavity where the cushion used to be
    c.shape(rrect_pts(404, 566, 216, 118, 24), (24, 52, 50), 5)
    # torn fabric flaps peeling out, zigzag edges
    flap_l = [(404, 580), (452, 566), (470, 606), (446, 618), (474, 646),
              (440, 660), (462, 692), (412, 684), (398, 630)]
    flap_r = [(620, 580), (572, 566), (554, 606), (578, 618), (550, 646),
              (584, 660), (562, 692), (612, 684), (626, 630)]
    c.shape(flap_l, SOFA_L, 5)
    c.shape(flap_r, SOFA_L, 5)
    # burst seam stitching, snapped threads
    for sx in range(420, 612, 24):
        c.stroke([(sx, 578), (sx + 12, 578)], 3.5, (240, 226, 190))
    c.stroke(bez((470, 600), (500, 576), (528, 596)), 3, (240, 226, 190))
    c.stroke(bez((556, 612), (584, 592), (606, 610)), 3, (240, 226, 190))

    # torn cushion halves draped over the sofa front, stuffing bursting out
    for sgn in (-1, 1):
        cx = 512 + sgn * 252
        flap = [(cx - 80, 624), (cx + 80, 624), (cx + 72, 722),
                (cx + 42, 698), (cx + 26, 748), (cx - 2, 706),
                (cx - 26, 752), (cx - 50, 704), (cx - 74, 734)]
        c.shape(flap, SOFA_L, 5)
        c.stroke([(cx - 70, 660), (cx + 70, 660)], 3.5, SOFA_D)
        for sx in range(-64, 70, 22):
            c.stroke([(cx + sx, 640), (cx + sx + 11, 640)], 3.5, (240, 226, 190))
        fluff_puff(c, cx - 38, 618, 30, rng)
        fluff_puff(c, cx + 40, 614, 34, rng)
    # big stuffing mound the dog sits in (behind dog)
    for cx, cy, r in ((392, 640, 74), (632, 640, 74), (512, 618, 92),
                      (338, 690, 62), (686, 690, 62), (430, 700, 70), (594, 700, 70)):
        fluff_puff(c, cx, cy, r, rng)
    # fluff spilling over arms + back top
    for cx, cy, r in ((150, 452, 40), (874, 452, 40), (262, 306, 34), (762, 306, 34)):
        fluff_puff(c, cx, cy, r, rng)

    # ---------- tail (behind body, wagging out to the right) ----------
    tail = (bez((606, 700), (700, 742), (788, 724), (812, 656), 30)
            + bez((812, 656), (822, 612), (786, 596), (756, 626), 18)
            + bez((756, 626), (706, 656), (652, 656), (620, 648), 24))
    c.shape(tail, GOLD, 5.5)
    inner = (bez((644, 698), (722, 720), (784, 700), (796, 656), 24)
             + bez((796, 656), (748, 668), (694, 674), (652, 672), 20))
    c.polygon(inner, GOLD_L)
    for t in range(7):  # feathering along the plume
        x = 652 + t * 20; y = 692 - t * 4
        c.stroke(bez((x, y), (x + 34, y + 8), (x + 52, y - 8)), 4, GOLD_D)
    # wag arcs
    for r in (58, 86):
        arc = [(800 + r * math.cos(a), 628 + r * math.sin(a))
               for a in [math.radians(v) for v in range(-58, 26, 8)]]
        c.stroke(arc, 5, (150, 110, 74))

    # ---------- dog body (sitting, chest puffed) ----------
    # haunches
    c.blob(404, 688, 84, 86, GOLD, 5.5, rot=0.25)
    c.blob(620, 688, 84, 86, GOLD, 5.5, rot=-0.25)
    # torso
    torso = (bez((512, 452), (404, 470), (392, 612), (428, 724), 30)
             + bez((428, 724), (480, 752), (544, 752), (596, 724), 20)
             + bez((596, 724), (632, 612), (620, 470), (512, 452), 30))
    c.shape(torso, GOLD, 5.5)
    # cream chest ruff (zigzag feathering)
    chest = [(512, 492)]
    for i in range(6):
        t = i / 5
        chest.append((512 - 74 * math.sin(t * 1.9) - (14 if i % 2 else 0), 512 + t * 196))
    chest.append((512, 736))
    for i in range(5, -1, -1):
        t = i / 5
        chest.append((512 + 74 * math.sin(t * 1.9) + (14 if i % 2 else 0), 512 + t * 196))
    c.shape(chest, CREAM, 0)
    for i in range(5):
        y = 548 + i * 38
        c.stroke(bez((478, y), (512, y + 20), (546, y)), 3.5, (232, 206, 164))
    # front legs, planted straight and proud
    for x in (448, 526):
        leg = rrect_pts(x, 596, 50, 156, 22)
        c.shape(leg, GOLD_L, 5)
    # hind paws peeking out at the sides
    c.blob(352, 758, 58, 30, GOLD_L, 5, rot=-0.15)
    c.blob(672, 758, 58, 30, GOLD_L, 5, rot=0.15)
    for px in (330, 356):
        c.stroke([(px, 740), (px - 2, 760)], 3.5, GOLD_D)
    for px in (668, 694):
        c.stroke([(px, 740), (px + 2, 760)], 3.5, GOLD_D)

    # ---------- head ----------
    # ears first (long, floppy, darker)
    ear_l = (bez((404, 292), (322, 306), (306, 412), (338, 496), 28)
             + bez((338, 482), (384, 506), (428, 476), (434, 412), 20)
             + bez((434, 412), (436, 348), (428, 304), (404, 292), 16))
    ear_r = [(1024 - x, y) for x, y in reversed(ear_l)]
    c.shape(ear_l, EAR, 5.5)
    c.shape(ear_r, EAR, 5.5)
    for sgn in (-1, 1):
        for i in range(4):
            x = 512 + sgn * (118 + i * 12)
            c.stroke(bez((x, 344 + i * 8), (x + sgn * 16, 414), (x + sgn * 4, 476)),
                     4, (160, 90, 36))
    # skull: broad retriever head, slightly domed
    head = (bez((512, 224), (402, 224), (354, 298), (366, 388), 26)
            + bez((366, 388), (376, 464), (438, 502), (512, 504), 22)
            + bez((512, 504), (586, 502), (648, 464), (658, 388), 22)
            + bez((658, 388), (670, 298), (622, 224), (512, 224), 26))
    c.shape(head, GOLD, 6)
    # forehead highlight + cheek fluff tufts
    c.ellipse(512, 282, 92, 44, GOLD_L, alpha=0.55)
    for sgn in (-1, 1):
        for i in range(3):
            y = 420 + i * 26
            x = 512 + sgn * 128
            c.stroke(bez((x, y), (x + sgn * 26, y + 12), (x + sgn * 6, y + 30)),
                     4.5, GOLD_D)
    # muzzle (cream, boxy retriever snout)
    muzzle = (bez((512, 368), (452, 368), (430, 404), (436, 446), 20)
              + bez((436, 446), (444, 488), (474, 502), (512, 502), 16)
              + bez((512, 502), (550, 502), (580, 488), (588, 446), 16)
              + bez((588, 446), (594, 404), (572, 368), (512, 368), 20))
    c.shape(muzzle, CREAM, 4.5)
    # nose: big, dark, shiny
    c.blob(512, 398, 40, 28, NOSE, 4)
    c.ellipse(496, 388, 13, 8, (255, 255, 255), rot=-0.5, alpha=0.75)
    c.stroke(bez((512, 424), (512, 442), (512, 452)), 4.5, INK)
    # the denial mouth: tiny, tight, smug, off to one side
    c.stroke(bez((512, 452), (492, 466), (468, 462)), 5, INK)
    c.stroke(bez((512, 452), (534, 468), (560, 460)), 5, INK)
    # tongue tip just peeking, utterly unbothered
    c.blob(548, 472, 17, 12, (238, 138, 142), 3.5, rot=0.4)
    c.stroke([(544, 464), (552, 478)], 3, (206, 102, 110))
    # whisker dots
    for dx, dy in ((-52, 430), (-40, 446), (-62, 448), (52, 430), (40, 446), (62, 448)):
        c.disc(512 + dx, dy, 2.6, (190, 150, 110))
    # eyes: looking sideways-up, the classic "wasn't me"
    for sgn in (-1, 1):
        ex = 512 + sgn * 72
        c.blob(ex, 344, 27, 31, (255, 255, 255), 4.5)
        # iris shoved to upper-left in both eyes
        c.disc(ex - 11, 332, 15, (96, 58, 32))
        c.disc(ex - 11, 332, 8.5, (40, 26, 20))
        c.disc(ex - 16, 326, 4.5, (255, 255, 255))
        # heavy innocent upper lid line
        c.stroke(bez((ex - 28, 330), (ex, 314), (ex + 28, 330)), 5.5, INK)
    # raised brows, high and blameless
    c.stroke(bez((404, 296), (440, 276), (478, 292)), 7, GOLD_D)
    c.stroke(bez((546, 292), (584, 276), (620, 296)), 7, GOLD_D)
    # blush of pure innocence
    c.ellipse(414, 420, 26, 15, PINK, alpha=0.45)
    c.ellipse(610, 420, 26, 15, PINK, alpha=0.45)

    # collar + tag (pop of red)
    collar = (bez((434, 492), (512, 516), (590, 492), n=18)
              + bez((590, 492), (586, 524), (512, 544), (438, 524), 18))
    c.shape(collar, RED, 5)
    c.disc(512, 556, 17, (246, 196, 92))
    c.stroke(c.ellipse_pts(512, 556, 17, 17, n=32), 4, INK, closed=True)
    c.disc(512, 556, 6, (214, 160, 60))

    # ---------- foreground fluff: the evidence, everywhere ----------
    for cx, cy, r in ((268, 762, 50), (756, 758, 54), (512, 806, 62),
                      (176, 820, 42), (852, 816, 46), (372, 838, 48), (652, 842, 44)):
        fluff_puff(c, cx, cy, r, rng)
    # drifts on the floor / rug, irregular
    for cx, cy, r in ((128, 884, 38), (896, 878, 34), (252, 928, 56),
                      (772, 922, 48), (478, 962, 52), (640, 948, 36),
                      (92, 792, 30), (936, 798, 32), (356, 896, 30), (700, 884, 28)):
        fluff_puff(c, cx, cy, r, rng)
    # torn fabric scrap on the rug
    scrap = [(596, 896), (656, 884), (668, 916), (640, 910), (632, 934),
             (612, 914), (590, 922)]
    c.shape(scrap, SOFA_L, 4.5)
    fluff_puff(c, 630, 892, 22, rng)
    # front paws planted proudly ON the fluff
    for x in (448, 526):
        c.blob(x + 25, 768, 44, 28, CREAM, 5)
        for dx in (-16, 0, 16):
            c.stroke([(x + 25 + dx, 750), (x + 23 + dx, 770)], 3.5, GOLD_D)
    # floating bits still settling
    for cx, cy, r in ((250, 470, 26), (774, 470, 26), (318, 360, 20), (706, 360, 20),
                      (196, 610, 24), (828, 610, 24), (428, 168, 20), (612, 150, 17),
                      (512, 116, 15), (150, 300, 18), (874, 300, 18)):
        fluff_puff(c, cx, cy, r, rng)
    # tiny scattered bits for texture
    for _ in range(46):
        x = rng.uniform(70, 954); y = rng.uniform(560, 990)
        if 360 < x < 664 and y < 800:
            continue
        r = rng.uniform(5, 11)
        c.ellipse(x, y, r, r * 0.75, FLUFF)
        c.stroke([(x - r * 0.5, y), (x + r * 0.4, y - 2)], 1.8, (214, 208, 192))
    # one incriminating tuft on top of the head
    fluff_puff(c, 512, 214, 34, rng)
    # and one stuck to the ear
    fluff_puff(c, 356, 470, 24, rng)

    return c


def to_png(c):
    # box downsample SSxSS -> 1024, add filter byte per row
    raw = bytearray()
    px = c.px
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(to_png(draw()))
    print(path)


if __name__ == "__main__":
    main()
