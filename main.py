#!/usr/bin/env python3
"""One-page newspaper PNG summing up the world news of Sunday 6 December 2026.

Pure Python standard library: no network, no outside images, no outside
fonts. The PNG is encoded by hand (zlib + struct) and the type is set in a
hand-built 5x7 bitmap font. Deterministic: two runs are byte-identical.

Run:  python3 main.py
Out:  /output/entry.png  (1024x1024, under 1 MiB)
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (250, 245, 233)   # newsprint
PAPER_DK = (238, 231, 214)
INK = (24, 24, 24)
INK_SOFT = (74, 74, 74)
RED = (176, 42, 30)
RED_DK = (140, 28, 20)
NAVY = (31, 58, 95)
STEEL = (58, 96, 140)
TEAL = (38, 106, 96)
GOLD = (201, 148, 42)
WHITE = (255, 255, 255)
SKY = (214, 228, 240)
SEA = (146, 184, 214)
SAND = (214, 190, 150)
DARK_SKY = (28, 42, 68)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits ('#' = on, '.' = off).
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "11001", "10101", "10011", "10011", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01111", "10000", "10000", "10000", "01111"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11100", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "00010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    'q': ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "01100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '/': ("00001", "00001", "00010", "00100", "01000", "10000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "10110", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '&': ("01100", "10010", "10010", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '*': ("00000", "01010", "01110", "11111", "01110", "01010", "00000"),
    '>': ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    '<': ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}
BLANK = ("00000",) * 7


def _font_ok():
    for ch, rows in FONT.items():
        assert len(rows) == 7, ch
        for r in rows:
            assert len(r) == 5 and set(r) <= set("#01."), (ch, r)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            if 0 <= yy < self.h:
                xa, xb = max(x, 0), min(x + w, self.w)
                if xb > xa:
                    i = (yy * self.w + xa) * 3
                    self.px[i:(yy * self.w + xb) * 3] = bytes(c) * (xb - xa)

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x0 + a, y0 + b, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                elif r * r - 2 * r <= d <= r * r:
                    self.set(xx, yy, c)

    def triangle(self, x0, y0, x1, y1, x2, y2, c):
        # filled triangle via scanline
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        def interp(y, p, q):
            if q[1] == p[1]:
                return p[0]
            return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        for y in range(ay, cy + 1):
            if y <= by:
                xa, xb = interp(y, (ax, ay), (bx, by)), interp(y, (ax, ay), (cx, cy))
            else:
                xa, xb = interp(y, (bx, by), (cx, cy)), interp(y, (ax, ay), (cx, cy))
            xa, xb = int(min(xa, xb)), int(max(xa, xb))
            for x in range(xa, xb + 1):
                self.set(x, y, c)

    # ------------------------------------------------------------ text
    def text_width(self, s, scale, spacing=1):
        return len(s) * (5 * scale + spacing) - spacing if s else 0

    def draw_text(self, s, x, y, scale, c, spacing=1, bold=False):
        cx = x
        for ch in s:
            rows = FONT.get(ch, BLANK)
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == '1':
                        self.rect(cx + rx * scale, y + ry * scale,
                                  scale, scale, c)
                        if bold:
                            self.rect(cx + rx * scale + 1, y + ry * scale,
                                      scale, scale, c)
            cx += 5 * scale + spacing
        return cx

    def wrap(self, s, scale, maxw, spacing=1):
        """Greedy word wrap; returns list of lines."""
        cw = 5 * scale + spacing
        words, lines, cur = s.split(' '), [], ''
        for wd in words:
            trial = wd if not cur else cur + ' ' + wd
            if len(trial) * cw - spacing <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def paragraph(self, s, x, y, scale, c, maxw, lh=None, spacing=1):
        lh = lh if lh is not None else 7 * scale + 1
        for line in self.wrap(s, scale, maxw, spacing):
            self.draw_text(line, x, y, scale, c, spacing)
            y += lh
        return y


# ---------------------------------------------------------------- PNG out
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


# ---------------------------------------------------------------- scenes
def scene_chart(cv, x, y, w, h):
    """Bitcoin price chart: steep fall to $41,666."""
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK)  # border via outline
    cv.rect(x + 1, y + 1, w - 2, h - 2, WHITE)
    px0, px1 = x + 34, x + w - 14
    py0, py1 = y + 18, y + h - 26
    # gridlines + price labels
    for price, lab in ((100000, "$100k"), (70000, "$70k"), (40000, "$40k")):
        gy = py1 - (price - 30000) * (py1 - py0) // (100000 - 30000)
        cv.hline(px0, gy, px1 - px0, (220, 220, 220))
        cv.draw_text(lab, x + 4, gy - 4, 1, INK_SOFT)
    prices = [95000, 92000, 88000, 84000, 78000, 82000, 74000, 68000,
              60000, 55000, 48000, 44000, 41666]
    pts = []
    for i, p in enumerate(prices):
        px = px0 + (px1 - px0) * i // (len(prices) - 1)
        py = py1 - (p - 30000) * (py1 - py0) // (100000 - 30000)
        pts.append((px, py))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, RED, 3)
    ex, ey = pts[-1]
    cv.circle(ex, ey, 6, RED)
    cv.circle(ex, ey, 3, WHITE)
    cv.draw_text("BTC/USD", x + 8, y + 5, 1, INK_SOFT)
    lab = "$41,666"
    cv.draw_text(lab, min(ex - 70, x + w - 62), ey - 18, 2, RED, bold=True)


def burst(cv, cx, cy, r, c):
    cv.circle(cx, cy, r, c)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                   (1, 1), (-1, -1), (1, -1), (-1, 1)):
        cv.line(cx, cy, cx + dx * (r + 7), cy + dy * (r + 7), c, 2)


def scene_kyiv(cv, x, y, w, h):
    cv.rect(x, y, w, h, DARK_SKY)
    # city silhouette
    for bx, bw, bh in ((0, 34, 14), (40, 26, 20), (72, 30, 12),
                       (108, 24, 18), (138, 30, 11), (174, 26, 16),
                       (206, 30, 13), (238, 24, 17)):
        cv.rect(x + bx, y + h - bh, bw, bh, (12, 18, 32))
    # missile arcs
    cv.line(x + 30, y + 8, x + 90, y + 34, (240, 240, 240), 1)
    cv.line(x + 150, y + 6, x + 200, y + 30, (240, 240, 240), 1)
    burst(cv, x + 95, y + 26, 6, GOLD)
    burst(cv, x + 205, y + 22, 5, (232, 120, 40))
    burst(cv, x + 250, y + 34, 4, GOLD)


def scene_gaza(cv, x, y, w, h):
    cv.rect(x, y, w, h, (178, 196, 208))
    # rain
    for rx in range(x + 8, x + w - 4, 16):
        cv.line(rx, y + 2, rx - 5, y + 16, (90, 120, 150), 1)
    # tents
    for tx in (x + 18, x + 104, x + 190):
        cv.triangle(tx, y + h - 22, tx + 22, y + h - 22, tx + 11, y + h - 40,
                    (196, 164, 120))
        cv.triangle(tx + 4, y + h - 22, tx + 18, y + h - 22, tx + 11, y + h - 34,
                    (168, 134, 92))
    # flood water
    cv.rect(x, y + h - 14, w, 14, (58, 110, 150))
    for wx in range(x + 4, x + w - 10, 26):
        cv.line(wx, y + h - 7, wx + 12, y + h - 7, WHITE, 1)


def scene_hormuz(cv, x, y, w, h):
    cv.rect(x, y, w, h, SEA)
    # land masses top and bottom form the strait
    cv.rect(x, y, w, 10, SAND)
    cv.rect(x, y + h - 10, w, 10, SAND)
    cv.rect(x, y, 60, 16, SAND)
    cv.rect(x + w - 70, y + h - 16, 70, 16, SAND)
    # ship
    sx, sy = x + w // 2 - 34, y + h // 2 - 4
    cv.rect(sx, sy, 68, 10, (40, 40, 40))
    cv.rect(sx + 26, sy - 10, 16, 10, (40, 40, 40))
    # wake
    cv.line(sx - 16, sy + 12, sx - 2, sy + 12, WHITE, 1)
    cv.line(sx - 12, sy + 16, sx + 2, sy + 16, WHITE, 1)
    # plane silhouette
    px, py = x + 24, y + 18
    cv.triangle(px, py, px + 22, py + 4, px + 22, py - 2, INK)
    cv.line(px + 22, py + 1, px + 34, py + 1, INK, 2)
    # dashed strait line
    for dx in range(x + 8, x + w - 8, 18):
        cv.hline(dx, y + h // 2 + 12, 10, WHITE, 1)


def scene_kim(cv, x, y, w, h):
    cv.rect(x, y, w, h, (226, 214, 196))
    # hall silhouette
    cv.rect(x + 20, y + h - 26, w - 40, 26, (120, 96, 78))
    cv.rect(x + 30, y + h - 34, w - 60, 8, (120, 96, 78))
    for wx in range(x + 34, x + w - 40, 26):
        cv.rect(wx, y + h - 20, 10, 12, GOLD)
    # two flag poles
    for fx, flag in ((x + 66, 'cn'), (x + w - 96, 'nk')):
        cv.vline(fx, y + 6, h - 26, INK, 2)
        if flag == 'cn':
            cv.rect(fx + 2, y + 6, 34, 20, (222, 41, 16))
            cv.circle(fx + 9, y + 13, 3, GOLD)
            cv.circle(fx + 20, y + 11, 1, GOLD)
            cv.circle(fx + 24, y + 16, 1, GOLD)
        else:
            cv.rect(fx + 2, y + 6, 34, 20, (255, 255, 255))
            cv.rect(fx + 2, y + 11, 34, 10, (200, 30, 40))
            cv.rect(fx + 2, y + 6, 34, 3, (30, 60, 160))
            cv.rect(fx + 2, y + 23, 34, 3, (30, 60, 160))
            cv.circle(fx + 19, y + 16, 4, WHITE)
    # red carpet
    cv.rect(x, y + h - 6, w, 6, RED)


def scene_globe(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cx, cy, r = x + w // 2, y + h // 2, min(w, h) // 2 - 4
    cv.circle(cx, cy, r, STEEL)
    cv.circle(cx, cy, r - 3, (178, 205, 228))
    cv.vline(cx, cy - r + 4, 2 * r - 8, STEEL, 1)
    cv.hline(cx - r + 4, cy, 2 * r - 8, STEEL, 1)
    cv.line(cx - r + 6, cy - 8, cx + r - 6, cy - 8, STEEL, 1)
    cv.line(cx - r + 6, cy + 8, cx + r - 6, cy + 8, STEEL, 1)
    # land dots
    cv.circle(cx - 8, cy - 10, 5, (96, 150, 90))
    cv.circle(cx + 10, cy + 8, 6, (96, 150, 90))


# ---------------------------------------------------------------- page
def card(cv, x, y, w, h, accent, headline, body, source, scene):
    cv.rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, 6, accent)
    # border
    cv.rect(x, y, w, 2, INK)
    cv.rect(x, y + h - 2, w, 2, INK)
    cv.rect(x, y, 2, h, INK)
    cv.rect(x + w - 2, y, 2, h, INK)
    ix, iw = x + 14, w - 28
    cy = y + 14
    cv.draw_text(headline, ix, cy, 3, INK, bold=True)
    cy += 3 * 7 + 5
    scene(cv, ix, cy, iw, 40)
    cy += 40 + 9
    # source block anchored at the bottom, wrapped to the card width
    src_lines = cv.wrap(source, 2, iw)
    src_y = y + h - 10 - len(src_lines) * 15
    body_lines = cv.wrap(body, 2, iw)
    assert cy + len(body_lines) * 14 <= src_y - 6, (headline, len(body_lines))
    for line in body_lines:
        cv.draw_text(line, ix, cy, 2, INK)
        cy += 14
    for line in src_lines:
        cv.draw_text(line, ix, src_y, 2, accent, bold=True)
        src_y += 15


def build():
    _font_ok()
    cv = Canvas(W, H, PAPER)
    x0, x1 = 28, 996
    cw = x1 - x0

    # ---- masthead
    title = "THE WORLD TODAY"
    tw = cv.text_width(title, 7)
    cv.draw_text(title, (W - tw) // 2, 26, 7, INK, bold=True)
    date = "SUNDAY 6 DECEMBER 2026"
    dw = cv.text_width(date, 3)
    cv.draw_text(date, (W - dw) // 2, 84, 3, RED, bold=True)
    cv.hline(x0, 112, cw, INK, 3)
    cv.hline(x0, 118, cw, INK, 1)

    # ---- lead story
    ly, lh = 130, 290
    cv.rect(x0, ly, cw, lh, WHITE)
    cv.rect(x0, ly, cw, 2, INK)
    cv.rect(x0, ly + lh - 2, cw, 2, INK)
    cv.rect(x0, ly, 2, lh, INK)
    cv.rect(x1 - 2, ly, 2, lh, INK)
    cv.rect(x0, ly, cw, 6, RED)
    lx = x0 + 16
    cv.draw_text("BITCOIN CRASHES TO $41,666", lx, ly + 20, 5, INK, bold=True)
    cv.draw_text("Lowest since early 2024 as $3.6bn of positions are wiped out",
                 lx, ly + 62, 2, INK_SOFT)
    cv.hline(lx, ly + 84, cw - 32, RED, 2)
    scene_chart(cv, lx, ly + 98, 380, 176)
    body = ("Bitcoin fell to its lowest since early 2024. About $3.6 billion "
            "was liquidated in 24 hours, hitting some 500,000 traders. The "
            "Fear & Greed Index read 9 - Extreme Fear. US spot ETFs saw "
            "$715.6 million of outflows on 4 December. The trigger: an NSA "
            "warning on 2 December about post-quantum cryptography.")
    cv.paragraph(body, lx + 400, ly + 98, 2, INK, cw - 32 - 400, lh=16)
    cv.draw_text("Sources: Bitstamp, CoinGlass, alternative.me",
                 lx + 400, ly + 234, 2, RED, bold=True)
    cv.draw_text("6 December 2026", lx + 400, ly + 250, 2, RED, bold=True)

    # ---- row 1: three cards
    ry, rh = 436, 268
    cw3 = (cw - 32) // 3
    card(cv, x0, ry, cw3, rh, NAVY, "KYIV UNDER FIRE",
         "Russia hit Kyiv a fourth straight day: 25 cruise missiles, 123 "
         "drones, 4 killed. German and British embassies damaged. Poland "
         "intercepted a Russian Il-20. Germany rushed IRIS-T missiles.",
         "Source: Reuters | 6 December 2026", scene_kyiv)
    card(cv, x0 + cw3 + 16, ry, cw3, rh, TEAL, "GAZA FLOODS",
         "Four days of rain flooded tents of displaced families; a "
         "5-year-old was killed. UN chief Guterres urged Israel to lift aid "
         "barriers. 500 troops deploy by late January 2027.",
         "Sources: United Nations, Reuters | 6 December 2026", scene_gaza)
    card(cv, x0 + 2 * (cw3 + 16), ry, cw3, rh, STEEL, "HORMUZ STANDOFF",
         "A US F-16 went down near the Strait of Hormuz; its pilot was "
         "rescued by an uncrewed vessel. The US destroyed an Iranian "
         "uncrewed vessel; the IRGC claimed it seized a US boat. Trump "
         "warned Iran.",
         "Sources: U.S. Central Command, Reuters | 6 December 2026",
         scene_hormuz)

    # ---- row 2: two cards
    ry2 = 720
    cw2 = (cw - 16) // 2
    card(cv, x0, ry2, cw2, rh, RED_DK, "KIM IN CHINA",
         "Kim Jong Un made his first state visit to China for a summit with "
         "Xi Jinping - a rare trip abroad by the North Korean leader.",
         "Sources: KCNA, Xinhua | 6 December 2026", scene_kim)
    card(cv, x0 + cw2 + 16, ry2, cw2, rh, INK_SOFT, "WORLD IN BRIEF",
         "- Militants attacked the Reko Diq mine in Balochistan: 5 killed, "
         "14 hurt, about 30 hostages, including 2 Australians. "
         "- A truck fire in the Jikeng tunnel, Fujian: 22 killed. "
         "- Trump named Mike Waltz, the UN ambassador, press secretary "
         "from 1 January 2027.",
         "Sources: Reuters, AP | 6 December 2026", scene_globe)

    # ---- footer
    foot = ("All stories as reported on Sunday 6 December 2026 | "
            "Sources named on each card")
    fw = cv.text_width(foot, 2)
    cv.draw_text(foot, (W - fw) // 2, 996, 2, INK_SOFT)
    return cv


def main():
    cv = build()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png", cv)
    print("wrote /output/entry.png %dx%d %d bytes" % (W, H, size))


if __name__ == "__main__":
    main()
