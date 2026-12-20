"""World's Worst Guard Dog: The Snack Heist - entry program.

Draws one wordless comedic image, 1024x1024 PNG, to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output): an overly friendly,
clueless guard dog (red collar, blank gold badge) proudly helping a
tiny animal raid snacks from a kitchen counter. No captions, labels
or lettering anywhere; the gag is carried by pose and expression.

The scene was picked from an 18-concept pool across five premise
clusters (dog as ladder, dog holds the door, backwards lookout,
sharing the loot, getaway cart); five finalists are committed as
successive revisions, champion last. This revision: 2 of 5, backwards
lookout with a flashlight spotlight on the bowing raccoon.

Pure standard-library vector-style drawing (own scanline rasterizer
plus a hand-written PNG encoder via zlib/struct, so it runs in a
bare python3 with no third-party packages), rendered at 2x and
downscaled for smooth edges. Deterministic: no randomness, no
external assets.
"""

import math
import os
import struct
import zlib

S = 2  # supersampling factor; all coordinates are in 1024-space

# palette
WALL = (250, 231, 197)
WALL_D = (243, 214, 168)
FLOOR = (196, 141, 96)
FLOOR_D = (172, 118, 76)
COUNTER = (146, 96, 62)
COUNTER_TOP = (176, 124, 84)
CABINET = (110, 152, 140)
CABINET_D = (88, 128, 116)
NIGHT = (43, 58, 96)
MOON = (250, 240, 200)
DOG = (232, 176, 96)
DOG_D = (205, 146, 70)
DOG_L = (250, 220, 168)
EAR = (168, 106, 56)
COLLAR = (204, 62, 58)
BADGE = (245, 196, 66)
NOSE = (52, 40, 38)
TONGUE = (240, 130, 140)
RAC = (150, 152, 160)
RAC_D = (96, 98, 110)
RAC_L = (226, 227, 232)
SQ = (214, 126, 62)
SQ_D = (178, 96, 44)
CHEESE = (248, 196, 72)
COOKIE = (196, 138, 78)
CHIP = (96, 60, 36)
GLASS = (196, 226, 232)
RED = (214, 80, 72)
TEAL = (72, 160, 152)
CREAM = (255, 248, 230)
INK = (60, 44, 34)


W = 1024 * S  # framebuffer edge, in device pixels


def _rgb(color):
    """Normalize a palette color to an opaque RGB triple.

    A few palette entries carry an alpha byte from the original
    design; a near-transparent fill (the cart basket wash) is
    skipped entirely so the wireframe carries the shape, and the
    rest are drawn as their opaque RGB (the flashlight beam reads
    as a pale spotlight cone, the jar glass as pale glass with the
    cookies drawn on top).
    """
    if color is None:
        return None
    if len(color) == 4 and color[3] <= 90:
        return None
    return (color[0], color[1], color[2])


class Canvas:
    """Tiny scanline rasterizer over an RGB framebuffer at 2x."""

    def __init__(self):
        self.buf = bytearray(bytes(WALL) * (W * W))

    # -- low level -------------------------------------------------
    def _row(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def _fill_ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(W - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._row(y, cx - dx, cx + dx, color)

    def _stamp(self, cx, cy, r, color):
        self._fill_ellipse(cx, cy, r, r, color)

    def _segment(self, x0, y0, x1, y1, width, color):
        r = max(0.6, width / 2.0)
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, r * 0.5)))
        for i in range(steps + 1):
            t = i / steps
            self._stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    # -- shapes (coordinates in 1024-space, scaled by S) ----------
    def ell(self, box, fill, outline=None, width=1):
        fill, outline = _rgb(fill), _rgb(outline)
        x0, y0, x1, y1 = (v * S for v in box)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        w = max(1.0, width * S)
        if outline is not None and fill is not None:
            self._fill_ellipse(cx, cy, rx, ry, outline)
            self._fill_ellipse(cx, cy, rx - w, ry - w, fill)
        elif fill is not None:
            self._fill_ellipse(cx, cy, rx, ry, fill)
        elif outline is not None:
            # ring only: stamp along the perimeter
            steps = max(24, int(math.pi * (rx + ry) / max(1.0, w * 0.4)))
            for i in range(steps):
                a = 2.0 * math.pi * i / steps
                self._stamp(cx + rx * math.cos(a), cy + ry * math.sin(a),
                            w / 2.0, outline)

    def circle(self, cx, cy, r, fill, outline=None, width=1):
        self.ell([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rect(self, box, fill, outline=None, width=1):
        fill, outline = _rgb(fill), _rgb(outline)
        x0, y0, x1, y1 = (v * S for v in box)
        w = max(1.0, width * S)
        if fill is not None:
            for y in range(max(0, int(round(y0))),
                           min(W - 1, int(round(y1))) + 1):
                self._row(y, x0, x1, fill)
        if outline is not None:
            for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1),
                                     (x1, y1, x0, y1), (x0, y1, x0, y0)):
                self._segment(ax, ay, bx, by, w, outline)

    def _fill_rrect(self, x0, y0, x1, y1, r, color):
        r = max(0.0, min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
        for y in range(max(0, int(round(y0))),
                       min(W - 1, int(round(y1))) + 1):
            inset = 0.0
            if y < y0 + r:
                t = (y0 + r - y - 0.5) / r if r else 0.0
                inset = r - r * math.sqrt(max(0.0, 1.0 - t * t))
            elif y > y1 - r:
                t = (y - (y1 - r) + 0.5) / r if r else 0.0
                inset = r - r * math.sqrt(max(0.0, 1.0 - t * t))
            self._row(y, x0 + inset, x1 - inset, color)

    def rrect(self, box, radius, fill, outline=None, width=1):
        fill, outline = _rgb(fill), _rgb(outline)
        x0, y0, x1, y1 = (v * S for v in box)
        r, w = radius * S, max(1.0, width * S)
        if outline is not None and fill is not None:
            self._fill_rrect(x0, y0, x1, y1, r, outline)
            self._fill_rrect(x0 + w, y0 + w, x1 - w, y1 - w,
                             max(0.0, r - w), fill)
        elif fill is not None:
            self._fill_rrect(x0, y0, x1, y1, r, fill)
        elif outline is not None:
            # outline only: trace the rounded perimeter
            pts = []
            for (ccx, ccy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                                   (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
                for a in range(a0, a0 + 91, 6):
                    pts.append((ccx + r * math.cos(math.radians(a)),
                                ccy + r * math.sin(math.radians(a))))
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                self._segment(ax, ay, bx, by, w, outline)

    def poly(self, points, fill, outline=None, width=1):
        fill, outline = _rgb(fill), _rgb(outline)
        pts = [(x * S, y * S) for x, y in points]
        if fill is not None:
            ys = [p[1] for p in pts]
            y_lo = max(0, int(math.floor(min(ys))))
            y_hi = min(W - 1, int(math.ceil(max(ys))))
            n = len(pts)
            for y in range(y_lo, y_hi + 1):
                yc = y + 0.5
                xs = []
                for i in range(n):
                    ax, ay = pts[i]
                    bx, by = pts[(i + 1) % n]
                    if (ay <= yc < by) or (by <= yc < ay):
                        xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self._row(y, xs[i], xs[i + 1], fill)
        if outline is not None:
            w = max(1.0, width * S)
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                self._segment(ax, ay, bx, by, w, outline)

    def line(self, points, fill, width=4):
        fill = _rgb(fill)
        if fill is None:
            return
        pts = [(x * S, y * S) for x, y in points]
        w = max(1.0, width * S)
        for i in range(len(pts) - 1):
            self._segment(pts[i][0], pts[i][1], pts[i + 1][0],
                          pts[i + 1][1], w, fill)

    def arc(self, box, start, end, fill, width=4):
        fill = _rgb(fill)
        if fill is None:
            return
        x0, y0, x1, y1 = (v * S for v in box)
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        w = max(1.0, width * S)
        sweep = end - start
        steps = max(8, int(abs(sweep) / 2.0))
        for i in range(steps + 1):
            a = math.radians(start + sweep * i / steps)
            self._stamp(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        w / 2.0, fill)

    def pieslice_cap(self, cx, cy, r):
        """Backwards guard cap: dome over the top of the head."""
        dome = (52, 84, 140)
        ccx, ccy = cx * S, (cy - r * 0.78) * S
        rx, ry = r * 0.92 * S, r * 0.5 * S
        w = 4 * S
        y0 = max(0, int(math.floor(ccy - ry)))
        for y in range(y0, int(round(ccy)) + 1):
            t = (y + 0.5 - ccy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._row(y, ccx - dx, ccx + dx, dome)
        self.arc([cx - r * 0.92, cy - r * 1.28, cx + r * 0.92,
                  cy - r * 0.28], 180, 360, INK, width=4)
        # backwards brim sticking out behind (to the left)
        self.ell([cx - r * 1.5, cy - r * 0.92, cx - r * 0.72,
                  cy - r * 0.62], (40, 66, 112), outline=INK, width=4)
        self.circle(cx, cy - r * 1.24, r * 0.11, BADGE, outline=INK, width=3)

    def finish(self):
        """Box-downscale the 2x framebuffer to 1024x1024 RGB bytes."""
        out = bytearray(1024 * 1024 * 3)
        buf = self.buf
        for y in range(1024):
            r0 = (2 * y) * W * 3
            r1 = r0 + W * 3
            o = y * 1024 * 3
            for x in range(1024):
                i = r0 + 6 * x
                j = r1 + 6 * x
                out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3] + 2) >> 2
                out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1]
                              + buf[j + 4] + 2) >> 2
                out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2]
                              + buf[j + 5] + 2) >> 2
                o += 3
        return bytes(out)


def write_png(path, rgb, size=1024):
    """Hand-written PNG encoder: IHDR + zlib IDAT + IEND."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    stride = size * 3
    raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride]
                   for y in range(size))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2,
                                        0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def kitchen(c, dark=False):
    """Warm night kitchen: wall, moon window, cabinets, floor."""
    c.rect([0, 0, 1024, 1024], (58, 62, 92) if dark else WALL)
    # window with moon and stars, upper left
    c.rrect([64, 64, 330, 330], 18, NIGHT, outline=INK, width=5)
    c.circle(258, 138, 40, MOON)
    c.circle(240, 126, 34, NIGHT)
    for x, y in [(110, 110), (160, 180), (120, 250), (290, 240), (200, 90)]:
        c.circle(x, y, 5, MOON)
    c.line([(197, 64), (197, 330)], INK, 6)
    c.line([(64, 197), (330, 197)], INK, 6)
    # wall cabinets, upper right
    for i in range(3):
        x = 560 + i * 148
        c.rrect([x, 70, x + 132, 250], 10, CABINET, outline=CABINET_D, width=4)
        c.circle(x + 112, 160, 7, BADGE)
    # hanging lamp
    c.line([(452, 0), (452, 92)], INK, 5)
    c.poly([(398, 150), (506, 150), (472, 92), (432, 92)], RED, outline=INK, width=4)
    c.circle(452, 158, 16, (255, 226, 150))
    # floor
    c.rect([0, 820, 1024, 1024], FLOOR)
    for i in range(6):
        c.line([(i * 190 - 60, 1024), (i * 190 + 40, 820)], FLOOR_D, 5)
    c.line([(0, 820), (1024, 820)], FLOOR_D, 6)


def counter(c, top=600):
    """Kitchen counter across the right two thirds."""
    c.rect([330, top, 1024, 830], COUNTER)
    c.rect([314, top - 26, 1024, top + 6], COUNTER_TOP, outline=INK, width=4)
    for i in range(3):
        x = 380 + i * 215
        c.rrect([x, top + 42, x + 180, top + 196], 10, None,
                outline=(120, 78, 48), width=5)
        c.line([(x + 60, top + 66), (x + 120, top + 66)], BADGE, 8)


def dog_head(c, cx, cy, r, look=0, cap=False):
    """Big dopey proud dog head. look: -1 left, 0 front, 1 right."""
    # floppy ears
    c.ell([cx - r * 1.18, cy - r * 0.72, cx - r * 0.52, cy + r * 0.78], EAR,
          outline=INK, width=4)
    c.ell([cx + r * 0.52, cy - r * 0.72, cx + r * 1.18, cy + r * 0.78], EAR,
          outline=INK, width=4)
    # skull
    c.circle(cx, cy, r, DOG, outline=INK, width=5)
    # muzzle
    c.ell([cx - r * 0.52, cy + r * 0.08, cx + r * 0.52, cy + r * 0.82], DOG_L,
          outline=INK, width=4)
    # nose
    c.ell([cx - r * 0.2 + look * 8, cy + r * 0.14,
           cx + r * 0.2 + look * 8, cy + r * 0.42], NOSE)
    c.circle(cx - r * 0.07 + look * 8, cy + r * 0.22, r * 0.045, CREAM)
    # happy closed-arc eyes, raised brows
    for sgn in (-1, 1):
        ex = cx + sgn * r * 0.42 + look * 10
        c.arc([ex - r * 0.17, cy - r * 0.42, ex + r * 0.17, cy - r * 0.05],
              200, 340, INK, width=max(4, r * 0.055))
        c.arc([ex - r * 0.19, cy - r * 0.68, ex + r * 0.19, cy - r * 0.34],
              210, 330, EAR, width=max(4, r * 0.05))
    # open grin + tongue
    c.arc([cx - r * 0.34, cy + r * 0.3, cx + r * 0.34, cy + r * 0.86],
          15, 165, INK, width=max(4, r * 0.05))
    c.ell([cx - r * 0.15, cy + r * 0.58, cx + r * 0.17, cy + r * 1.02],
          TONGUE, outline=INK, width=4)
    c.line([(cx + r * 0.01, cy + r * 0.66), (cx + r * 0.01, cy + r * 0.94)],
           (214, 100, 112), max(3, r * 0.035))
    # cheek blush
    c.ell([cx - r * 0.86, cy + r * 0.22, cx - r * 0.52, cy + r * 0.46],
          (244, 170, 130, 160))
    c.ell([cx + r * 0.52, cy + r * 0.22, cx + r * 0.86, cy + r * 0.46],
          (244, 170, 130, 160))
    if cap:
        # guard cap worn backwards: dome + brim at the back
        c.pieslice_cap(cx, cy, r)


def dog_sitting(c, cx, ground, scale=1.0, look=0, cap=False, paw_up=None):
    """Sitting dog, ground = y of paws. paw_up: (x, y) raised paw target."""
    r = 118 * scale
    head_cy = ground - 330 * scale
    # tail wagging behind, with motion arcs
    c.line([(cx + 118 * scale, ground - 40 * scale),
            (cx + 196 * scale, ground - 96 * scale),
            (cx + 214 * scale, ground - 176 * scale)], DOG_D, 34 * scale)
    for i, rr in enumerate((64, 96)):
        c.arc([cx + 150 * scale - rr, ground - 190 * scale - rr,
               cx + 150 * scale + rr, ground - 190 * scale + rr],
              -50, 30, (190, 140, 90), width=6)
    # haunches and body
    c.ell([cx - 158 * scale, ground - 150 * scale,
           cx + 158 * scale, ground + 6], DOG, outline=INK, width=5)
    c.ell([cx - 116 * scale, ground - 300 * scale,
           cx + 116 * scale, ground - 30 * scale], DOG, outline=INK, width=5)
    c.ell([cx - 70 * scale, ground - 268 * scale,
           cx + 70 * scale, ground - 40 * scale], DOG_L)
    # front legs
    for sgn in (-1, 1):
        x = cx + sgn * 62 * scale
        c.rrect([x - 30 * scale, ground - 168 * scale,
                 x + 30 * scale, ground - 8], 26 * scale, DOG,
                outline=INK, width=4)
        c.ell([x - 40 * scale, ground - 34 * scale,
               x + 40 * scale, ground + 4], DOG_L, outline=INK, width=4)
        for t in (-14, 0, 14):
            c.line([(x + t * scale, ground - 26 * scale),
                    (x + t * scale, ground - 8)], INK, 3)
    # raised helping paw
    if paw_up is not None:
        px, py = paw_up
        c.line([(cx + 92 * scale, ground - 238 * scale),
                ((cx + px) / 2 + 30, (ground - 238 * scale + py) / 2),
                (px, py)], DOG, 52 * scale)
        c.circle(px, py, 36 * scale, DOG_L, outline=INK, width=4)
        for t in (-16, 0, 16):
            c.line([(px + t * scale, py - 26 * scale),
                    (px + t * scale, py - 6)], INK, 3)
    # collar + blank badge
    c.rrect([cx - 92 * scale, head_cy + 92 * scale,
             cx + 92 * scale, head_cy + 134 * scale], 18 * scale, COLLAR,
            outline=INK, width=4)
    c.circle(cx, head_cy + 152 * scale, 27 * scale, BADGE, outline=INK, width=4)
    c.circle(cx, head_cy + 152 * scale, 15 * scale, (252, 220, 120))
    dog_head(c, cx, head_cy, r, look=look, cap=cap)
    return head_cy - r  # top of head


def raccoon(c, cx, cy, scale=1.0, flip=1, arms="up"):
    """Tiny pleased raccoon centred at (cx, cy)."""
    s = scale
    # striped tail curling behind
    tx = cx - flip * 58 * s
    c.line([(cx - flip * 30 * s, cy + 52 * s), (tx - flip * 34 * s, cy + 6 * s),
            (tx - flip * 22 * s, cy - 66 * s)], RAC, 40 * s)
    for i in range(3):
        yy = cy + 30 * s - i * 42 * s
        c.line([(tx - flip * 44 * s, yy), (tx - flip * 6 * s, yy - 14 * s)],
               RAC_D, 15 * s)
    # body + belly
    c.ell([cx - 52 * s, cy - 8 * s, cx + 52 * s, cy + 96 * s], RAC,
          outline=INK, width=4)
    c.ell([cx - 32 * s, cy + 22 * s, cx + 32 * s, cy + 92 * s], RAC_L)
    # feet
    for sgn in (-1, 1):
        c.ell([cx + sgn * 38 * s - 22 * s, cy + 82 * s,
               cx + sgn * 38 * s + 22 * s, cy + 106 * s], RAC_D,
              outline=INK, width=3)
    # arms
    if arms == "up":
        for sgn in (-1, 1):
            c.line([(cx + sgn * 44 * s, cy + 26 * s),
                    (cx + sgn * 78 * s, cy - 44 * s)], RAC, 24 * s)
            c.circle(cx + sgn * 80 * s, cy - 50 * s, 15 * s, RAC_D,
                     outline=INK, width=3)
    elif arms == "hold":
        for sgn in (-1, 1):
            c.line([(cx + sgn * 44 * s, cy + 30 * s),
                    (cx + sgn * 26 * s, cy + 62 * s)], RAC, 24 * s)
    # pointy ears
    for sgn in (-1, 1):
        c.poly([(cx + sgn * 52 * s, cy - 52 * s),
                (cx + sgn * 30 * s, cy - 104 * s),
                (cx + sgn * 8 * s, cy - 62 * s)], RAC, outline=INK, width=4)
        c.poly([(cx + sgn * 40 * s, cy - 60 * s),
                (cx + sgn * 30 * s, cy - 88 * s),
                (cx + sgn * 18 * s, cy - 62 * s)], (240, 190, 190))
    # head
    c.circle(cx, cy - 34 * s, 56 * s, RAC, outline=INK, width=4)
    # mask band
    c.ell([cx - 54 * s, cy - 62 * s, cx + 54 * s, cy - 18 * s], RAC_D)
    c.ell([cx - 30 * s, cy - 30 * s, cx + 30 * s, cy + 16 * s], RAC_L)
    # delighted eyes inside mask
    for sgn in (-1, 1):
        ex = cx + sgn * 26 * s
        c.circle(ex, cy - 42 * s, 11 * s, CREAM)
        c.circle(ex + flip * 3 * s, cy - 42 * s, 6 * s, INK)
        c.circle(ex + flip * 5 * s, cy - 46 * s, 2.4 * s, CREAM)
    # nose + smug grin
    c.ell([cx - 10 * s, cy - 16 * s, cx + 10 * s, cy - 2 * s], NOSE)
    c.arc([cx - 24 * s, cy - 14 * s, cx + 26 * s, cy + 16 * s], 10, 150,
          INK, width=max(3, 4 * s))


def squirrel(c, cx, cy, scale=1.0, flip=1):
    s = scale
    # huge tail
    c.ell([cx - flip * 96 * s, cy - 128 * s, cx - flip * 18 * s, cy + 62 * s],
          SQ_D, outline=INK, width=4)
    c.ell([cx - flip * 82 * s, cy - 108 * s, cx - flip * 34 * s, cy + 40 * s],
          SQ)
    # body
    c.ell([cx - 44 * s, cy - 6 * s, cx + 44 * s, cy + 88 * s], SQ,
          outline=INK, width=4)
    c.ell([cx - 26 * s, cy + 22 * s, cx + 26 * s, cy + 84 * s], (250, 224, 188))
    for sgn in (-1, 1):
        c.ell([cx + sgn * 32 * s - 20 * s, cy + 76 * s,
               cx + sgn * 32 * s + 20 * s, cy + 98 * s], SQ_D,
              outline=INK, width=3)
    # ear tufts + head
    for sgn in (-1, 1):
        c.poly([(cx + sgn * 34 * s, cy - 66 * s),
                (cx + sgn * 44 * s, cy - 112 * s),
                (cx + sgn * 12 * s, cy - 78 * s)], SQ, outline=INK, width=4)
    c.circle(cx, cy - 40 * s, 48 * s, SQ, outline=INK, width=4)
    c.ell([cx - 26 * s, cy - 30 * s, cx + 26 * s, cy + 6 * s],
          (250, 224, 188))
    for sgn in (-1, 1):
        ex = cx + sgn * 22 * s
        c.circle(ex, cy - 52 * s, 9 * s, INK)
        c.circle(ex + 3 * s, cy - 56 * s, 3 * s, CREAM)
    c.ell([cx - 8 * s, cy - 24 * s, cx + 8 * s, cy - 12 * s], NOSE)
    # buck teeth grin
    c.rrect([cx - 11 * s, cy - 10 * s, cx + 11 * s, cy + 8 * s], 4 * s,
            CREAM, outline=INK, width=3)
    c.line([(cx, cy - 10 * s), (cx, cy + 8 * s)], INK, 3)


def cookie(c, cx, cy, r):
    c.circle(cx, cy, r, COOKIE, outline=INK, width=4)
    for dx, dy in [(-0.4, -0.3), (0.35, -0.45), (0.1, 0.15),
                   (-0.45, 0.4), (0.5, 0.35), (-0.05, -0.6)]:
        c.circle(cx + dx * r, cy + dy * r, r * 0.16, CHIP)


def cheese_wedge(c, cx, cy, w):
    c.poly([(cx - w / 2, cy + w * 0.3), (cx + w / 2, cy + w * 0.3),
            (cx + w / 2, cy - w * 0.42)], CHEESE, outline=INK, width=4)
    for dx, dy, r in [(-0.2, 0.08, 0.1), (0.22, -0.05, 0.13), (0.34, 0.14, 0.08)]:
        c.circle(cx + dx * w, cy + dy * w, r * w, (232, 168, 44))


def crumbs(c, points):
    for x, y, r in points:
        c.circle(x, y, r, COOKIE, outline=CHIP, width=2)


def scene_fridge():
    c = Canvas()
    kitchen(c)
    counter(c, top=640)
    # open fridge, left of counter
    c.rrect([96, 300, 356, 846], 16, (222, 236, 238), outline=INK, width=5)
    c.rect([116, 320, 336, 826], (240, 250, 250))
    for i, y in enumerate((452, 592, 720)):
        c.line([(116, y), (336, y)], (170, 200, 205), 7)
    # food on shelves: cheese, grapes, milk bottle, cake
    cheese_wedge(c, 176, 420, 96)
    for dx, dy in [(0, 0), (26, 8), (13, 24), (39, 26), (26, 42)]:
        c.circle(268 + dx, 392 + dy, 15, (128, 92, 170), outline=INK, width=3)
    c.rrect([140, 500, 196, 590], 12, CREAM, outline=INK, width=4)
    c.rect([152, 478, 184, 504], RED, outline=INK, width=3)
    c.rrect([238, 528, 330, 590], 8, (250, 206, 214), outline=INK, width=4)
    c.circle(284, 516, 16, RED, outline=INK, width=3)
    # squirrel inside on bottom shelf, wearing a loaded backpack
    squirrel(c, 226, 622, scale=0.92)
    c.rrect([150, 606, 206, 690], 16, TEAL, outline=INK, width=4)
    cheese_wedge(c, 178, 606, 62)
    cookie(c, 152, 588, 22)
    c.line([(196, 622), (226, 640)], TEAL, 12)
    # fridge door swung open toward viewer, held by the dog
    c.poly([(356, 300), (486, 356), (486, 892), (356, 846)],
           (206, 226, 230), outline=INK, width=5)
    c.poly([(376, 344), (462, 384), (462, 560), (376, 528)],
           (232, 246, 248), outline=(150, 180, 188), width=4)
    for i, (x, y) in enumerate([(398, 430), (428, 470), (404, 500)]):
        c.circle(x, y, 14, [RED, CHEESE, TEAL][i], outline=INK, width=3)
    # proud dog holding the door wide
    dog_sitting(c, 716, 952, scale=1.06, look=-1, paw_up=(462, 624))
    crumbs(c, [(420, 880, 9), (520, 916, 7), (600, 892, 8)])
    return c.finish()


def scene_spotlight():
    c = Canvas()
    kitchen(c, dark=True)
    counter(c, top=620)
    # cupcake on a plate on the counter
    c.ell([716, 566, 884, 606], CREAM, outline=INK, width=4)
    c.poly([(748, 570), (852, 570), (832, 502), (768, 502)], TEAL,
           outline=INK, width=4)
    for x, y, r in [(800, 486, 52), (762, 506, 38), (838, 506, 38)]:
        c.circle(x, y, r, (250, 206, 224), outline=INK, width=4)
    c.circle(800, 428, 22, RED, outline=INK, width=4)
    c.line([(800, 410), (822, 384)], (90, 140, 80), 6)
    # flashlight beam from the dog to the raccoon (under the actors)
    c.poly([(356, 668), (560, 400), (700, 560), (392, 716)],
           (255, 240, 170, 110))
    # raccoon on the counter bowing beside the cupcake, cookie in paw
    raccoon(c, 616, 486, scale=1.0, flip=1, arms="up")
    cookie(c, 700, 428, 30)
    # dog on lookout, cap backwards, holding the flashlight up
    dog_sitting(c, 252, 952, scale=1.02, look=1, cap=True, paw_up=(372, 692))
    # flashlight in the raised paw
    c.poly([(344, 716), (392, 660), (420, 686), (372, 742)], (70, 74, 86),
           outline=INK, width=4)
    c.poly([(392, 660), (428, 634), (448, 662), (420, 686)], BADGE,
           outline=INK, width=4)
    crumbs(c, [(560, 596, 8), (660, 600, 7), (920, 600, 8)])
    return c.finish()


def scene_picnic():
    c = Canvas()
    kitchen(c)
    # counter top as the picnic table, lower half
    c.rect([0, 640, 1024, 1024], COUNTER)
    c.rect([0, 612, 1024, 648], COUNTER_TOP, outline=INK, width=4)
    # checkered blanket on the counter
    for i in range(8):
        for j in range(3):
            col = (244, 120, 112) if (i + j) % 2 == 0 else CREAM
            c.rect([150 + i * 92, 648 + j * 62, 150 + (i + 1) * 92,
                    648 + (j + 1) * 62], col)
    c.rect([150, 648, 886, 834], None, outline=INK, width=5)
    # dog behind the counter, napkin tucked in collar, holding a fork paw
    dog_sitting(c, 318, 1010, scale=1.12, look=1, paw_up=(520, 700))
    c.poly([(258, 736), (378, 736), (318, 866)], CREAM, outline=INK, width=4)
    c.line([(520, 700), (576, 636)], (150, 152, 160), 9)
    for t in (-12, 0, 12):
        c.line([(576 + t, 636), (584 + t, 606)], (150, 152, 160), 6)
    # shared cake in the middle
    c.ell([540, 716, 792, 762], CREAM, outline=INK, width=4)
    c.rrect([566, 640, 766, 728], 12, (250, 206, 214), outline=INK, width=4)
    c.rrect([566, 640, 766, 678], 12, (255, 240, 244))
    for x in (610, 666, 722):
        c.circle(x, 626, 19, RED, outline=INK, width=3)
        c.line([(x, 610), (x + 14, 590)], (90, 140, 80), 5)
    # raccoon at the picnic, fork up, crumbs on its belly
    raccoon(c, 838, 688, scale=1.02, flip=-1, arms="up")
    c.line([(758, 640), (716, 586)], (150, 152, 160), 9)
    for t in (-12, 0, 12):
        c.line([(716 + t, 586), (708 + t, 556)], (150, 152, 160), 6)
    cookie(c, 196, 880, 34)
    cheese_wedge(c, 660, 896, 110)
    crumbs(c, [(480, 806, 9), (620, 820, 8), (760, 806, 9), (420, 760, 7),
               (840, 790, 7)])
    return c.finish()


def scene_cart():
    c = Canvas()
    kitchen(c)
    counter(c, top=620)
    # motion lines
    for y in (700, 780, 860):
        c.line([(60, y), (190, y)], (210, 170, 120), 10)
    # shopping cart piled with snack boxes (blank labels, no letters)
    cart_x, cart_y = 470, 560
    boxes = [(470, 470, 150, 110, RED), (612, 446, 140, 134, TEAL),
              (540, 356, 150, 118, CHEESE), (688, 492, 118, 92, (250, 206, 214))]
    for x, y, w, h, col in boxes:
        c.rrect([x, y, x + w, y + h], 10, col, outline=INK, width=4)
        c.circle(x + w / 2, y + h / 2, 26, CREAM, outline=INK, width=3)
    cookie(c, 492, 452, 34)
    cheese_wedge(c, 760, 470, 96)
    # cart basket wireframe
    c.poly([(cart_x, cart_y), (830, cart_y), (786, 760), (512, 760)],
           (190, 198, 206, 90), outline=INK, width=6)
    for i in range(7):
        x1 = cart_x + i * 60
        c.line([(x1, cart_y), (x1 + 26, 760)], (120, 128, 140), 6)
    for y in (612, 664, 716):
        c.line([(cart_x + (y - cart_y) * 0.21, y),
                (830 - (y - cart_y) * 0.22, y)], (120, 128, 140), 6)
    c.line([(512, 760), (540, 852)], INK, 10)
    c.line([(786, 760), (758, 852)], INK, 10)
    for x in (540, 758):
        c.circle(x, 876, 30, (70, 74, 86), outline=INK, width=4)
        c.circle(x, 876, 11, (190, 198, 206))
    # handle
    c.line([(cart_x, cart_y), (404, 520)], INK, 12)
    c.line([(404, 520), (404, 600)], RED, 16)
    # raccoon riding on top, steering with a pretzel, scarf flying
    raccoon(c, 640, 268, scale=0.98, flip=1, arms="hold")
    c.circle(640, 356, 44, None, outline=COOKIE, width=17)
    c.line([(612, 330), (668, 382)], COOKIE, 15)
    c.line([(668, 330), (612, 382)], COOKIE, 15)
    c.poly([(600, 292), (512, 258), (462, 282), (520, 300), (466, 322),
            (596, 326)], RED, outline=INK, width=4)
    # dog pushing the cart, proud chauffeur
    dog_sitting(c, 252, 952, scale=1.04, look=1, paw_up=(404, 560))
    crumbs(c, [(880, 920, 9), (940, 880, 7), (420, 940, 8)])
    return c.finish()


def scene_ladder():
    c = Canvas()
    kitchen(c)
    counter(c, top=560)
    # fruit bowl and jam jar waiting on the counter
    c.poly([(838, 500), (986, 500), (950, 552), (874, 552)], TEAL,
           outline=INK, width=4)
    for x, y, col in [(884, 478, RED), (930, 466, (250, 170, 60)),
                      (962, 484, (150, 200, 90))]:
        c.circle(x, y, 30, col, outline=INK, width=4)
    # dog sitting tall as a proud step stool
    head_top = dog_sitting(c, 420, 968, scale=1.14, look=1)
    # cookie jar on the counter, tipping toward the raccoon
    jar_x, jar_y = 690, 408
    c.rrect([jar_x - 78, jar_y - 92, jar_x + 78, jar_y + 126], 26,
            (205, 232, 238, 200), outline=INK, width=5)
    cookie(c, jar_x - 34, jar_y + 62, 40)
    cookie(c, jar_x + 36, jar_y + 78, 36)
    cookie(c, jar_x + 2, jar_y + 8, 38)
    # lid popped off, flying
    c.ell([jar_x + 96, jar_y - 168, jar_x + 196, jar_y - 118], RED,
          outline=INK, width=4)
    c.circle(jar_x + 146, jar_y - 150, 13, BADGE, outline=INK, width=3)
    for dx, dy in [(64, -196), (96, -212), (128, -200)]:
        c.circle(jar_x + dx, jar_y + dy, 6, (190, 140, 90))
    # raccoon standing on the dog's head, both paws in the jar
    raccoon(c, 512, head_top - 96, scale=1.06, flip=1, arms="up")
    cookie(c, 596, head_top - 196, 32)
    # cookies raining down, one bouncing off the dog's nose
    cookie(c, 640, 560, 30)
    cookie(c, 576, 668, 26)
    cookie(c, 700, 716, 24)
    crumbs(c, [(360, 940, 9), (560, 952, 8), (760, 930, 9), (640, 620, 7)])
    return c.finish()


SCENES = {
    "fridge": scene_fridge,
    "spotlight": scene_spotlight,
    "picnic": scene_picnic,
    "cart": scene_cart,
    "ladder": scene_ladder,
}

SCENE = "spotlight"


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    rgb = SCENES[SCENE]()
    path = os.path.join(out_dir, "entry.png")
    nbytes = write_png(path, rgb)
    print(path, (1024, 1024), nbytes)


if __name__ == "__main__":
    main()
