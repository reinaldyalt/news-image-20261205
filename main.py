#!/usr/bin/env python3
"""Draw the front page of 5 December 2026 world news as one PNG.

Pure standard library: the picture is rasterised by hand (a small 5x7
bitmap font, rectangles, circles and lines) and written out with a
hand-rolled PNG encoder. No network, no randomness, no clock: two runs
produce byte-identical output.

Run:  MAKEFUN_OUTPUT_DIR=out python3 main.py   (default output: /output)
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap font, one glyph = 7 rows of 5 cells ('#' = ink, '.' = blank).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (6 px per glyph cell)."""
    return len(text) * 6 * scale


def wrap(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in text.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = word if not cur else cur + " " + word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.set(xx, yy, color)

    def triangle(self, pts, color):
        (x0, y0), (x1, y1), (x2, y2) = pts
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
            if len(xs) >= 2:
                for xx in range(int(min(xs)), int(max(xs)) + 1):
                    self.set(xx, yy, color)

    def glyph(self, x, y, ch, scale, color):
        rows = FONT.get(ch)
        if rows is None:
            rows = FONT["?"]
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + c * scale, y + r * scale, scale, scale, color)

    def text(self, x, y, s, scale, color):
        for i, ch in enumerate(s):
            self.glyph(x + i * 6 * scale, y, ch, scale, color)

    def text_center(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def paragraph(self, x, y, s, scale, color, max_chars, leading):
        yy = y
        for line in wrap(s, max_chars):
            self.text(x, yy, line, scale, color)
            yy += 7 * scale + leading
        return yy


# ---------------------------------------------------------------- PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                       8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- palette
PAPER = bytes((246, 241, 227))
INK = bytes((20, 20, 20))
RED = bytes((176, 42, 32))
BLUE = bytes((31, 58, 110))
SKY = bytes((58, 110, 165))
GOLD = bytes((214, 158, 46))
SAND = bytes((222, 196, 138))
GREY = bytes((120, 118, 110))
WHITE = bytes((255, 255, 255))
DARK = bytes((38, 38, 44))
ORANGE = bytes((232, 116, 30))
GREEN = bytes((46, 125, 70))


def burst(cv, cx, cy, r, color):
    """Starburst: 12 spikes from a centre."""
    import math
    for k in range(12):
        a = k * math.pi / 6
        x1 = cx + int(r * 0.35 * math.cos(a))
        y1 = cy + int(r * 0.35 * math.sin(a))
        x2 = cx + int(r * math.cos(a))
        y2 = cy + int(r * math.sin(a))
        cv.line(x1, y1, x2, y2, color)
        cv.line(x1, y1, x2, y2, color)
    cv.circle(cx, cy, max(3, r // 3), color)


# ------------------------------------------------------- pictograms
def pic_ukraine(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((16, 32, 64)))          # night sky
    for sx, sy in ((18, 14), (70, 8), (150, 18), (220, 10), (260, 20)):
        cv.circle(x + sx, y + sy, 2, WHITE)           # stars
    cv.rect(x, y + h - 46, w, 46, DARK)               # ground
    for bx, bw, bh in ((8, 44, 62), (60, 30, 88), (98, 52, 70),
                       (158, 34, 96), (200, 46, 58), (254, 30, 78)):
        cv.rect(x + bx, y + h - 46 - bh, bw, bh, bytes((8, 8, 12)))
        for wy in range(0, bh - 8, 14):
            for wx in range(6, bw - 6, 12):
                cv.rect(x + bx + wx, y + h - 46 - bh + 6 + wy, 4, 5,
                        GOLD if (wx + wy) % 24 else bytes((90, 90, 90)))
    burst(cv, x + w - 52, y + 34, 26, ORANGE)         # explosion
    burst(cv, x + w - 52, y + 34, 16, GOLD)
    cv.circle(x + 40, y + 26, 9, bytes((240, 238, 220)))  # moon


def pic_reko(cv, x, y, w, h):
    cv.rect(x, y, w, h, SAND)
    cv.circle(x + w - 40, y + 26, 16, GOLD)           # desert sun
    cv.triangle(((x + 8, y + h - 20), (x + 90, y + 34),
                 (x + 172, y + h - 20)), bytes((150, 104, 58)))  # mountain
    cv.triangle(((x + 120, y + h - 20), (x + 210, y + 52),
                 (x + 292, y + h - 20)), bytes((176, 128, 74)))
    cv.rect(x, y + h - 20, w, 20, bytes((120, 82, 44)))  # ground
    # mine headframe
    cv.line(x + 150, y + h - 20, x + 138, y + 18, INK)
    cv.line(x + 150, y + h - 20, x + 162, y + 18, INK)
    cv.line(x + 138, y + 18, x + 162, y + 18, INK)
    cv.line(x + 143, y + 44, x + 157, y + 44, INK)
    cv.line(x + 150, y + 18, x + 150, y + 4, INK)
    cv.circle(x + 150, y + 8, 5, RED)


def pic_flag(cv, x, y, w, h):
    for i in range(7):
        cv.rect(x, y + i * (h // 7), w, h // 7,
                RED if i % 2 == 0 else WHITE)
    cv.rect(x, y, w * 2 // 5, h * 4 // 7, BLUE)
    for r in range(4):
        for c in range(5):
            cv.circle(x + 10 + c * 22, y + 10 + r * 16, 2, WHITE)
    cv.rect(x, y + h - 6, w, 6, INK)


def pic_space(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((6, 8, 20)))
    for sx, sy in ((14, 10), (60, 26), (120, 8), (200, 30), (260, 12),
                   (40, 60), (170, 70), (240, 58), (290, 90)):
        cv.circle(x + sx, y + sy, 2, WHITE)
    cv.circle(x + 110, y + 62, 34, bytes((150, 148, 140)))   # asteroid
    cv.circle(x + 96, y + 50, 7, bytes((110, 108, 100)))
    cv.circle(x + 126, y + 72, 9, bytes((110, 108, 100)))
    cv.circle(x + 118, y + 44, 5, bytes((120, 118, 110)))
    cv.rect(x + 210, y + 22, 26, 12, WHITE)                  # probe
    cv.rect(x + 236, y + 25, 14, 6, GOLD)
    cv.line(x + 210, y + 28, x + 196, y + 28, GOLD)
    cv.line(x + 196, y + 28, x + 188, y + 20, GOLD)
    cv.line(x + 196, y + 28, x + 188, y + 36, GOLD)


def pic_jet(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((28, 90, 130)))         # sea and sky
    cv.rect(x, y + h - 26, w, 26, bytes((14, 60, 96)))
    for wx in range(10, w - 10, 34):
        cv.rect(x + wx, y + h - 16, 18, 3, WHITE)     # waves
    cv.triangle(((x + 90, y + 44), (x + 210, y + 58),
                 (x + 90, y + 66)), bytes((210, 214, 218)))  # jet body
    cv.triangle(((x + 150, y + 58), (x + 128, y + 26),
                 (x + 168, y + 58)), bytes((180, 184, 188)))  # wing
    cv.triangle(((x + 90, y + 44), (x + 78, y + 30),
                 (x + 100, y + 52)), bytes((180, 184, 188)))  # tail
    cv.circle(x + 208, y + 58, 4, ORANGE)            # afterburner
    cv.line(x + 210, y + 58, x + 250, y + 58, GOLD)
    cv.circle(x + 252, y + 40, 10, WHITE)            # parachute
    cv.line(x + 244, y + 46, x + 252, y + 62, WHITE)
    cv.line(x + 260, y + 46, x + 252, y + 62, WHITE)
    cv.circle(x + 252, y + 64, 4, RED)


def pic_ballot(cv, x, y, w, h):
    cv.rect(x, y, w, h, bytes((232, 222, 190)))
    cv.circle(x + w - 36, y + 24, 14, GOLD)
    cv.rect(x, y + h - 34, w, 34, GREEN)             # ground band
    cv.rect(x + 96, y + 44, 108, 62, bytes((200, 60, 50)))   # ballot box
    cv.rect(x + 96, y + 44, 108, 12, bytes((170, 40, 34)))
    cv.rect(x + 128, y + 48, 44, 5, INK)             # slot
    cv.rect(x + 128, y + 26, 44, 24, WHITE)          # ballot paper
    cv.line(x + 138, y + 44, x + 146, y + 34, RED)
    cv.line(x + 146, y + 34, x + 164, y + 42, RED)
    cv.rect(x + 30, y + 70, 40, 36, BLUE)            # second box
    cv.rect(x + 230, y + 70, 40, 36, GOLD)
    cv.rect(x, y + h - 34, w, 4, INK)


# ------------------------------------------------------- page layout
def rule(cv, y):
    cv.hline(24, y, W - 48, INK)
    cv.hline(24, y + 3, W - 48, INK)


def panel(cv, x, y, w, h, kicker, headline, caption, pic):
    cv.rect(x, y, w, 3, INK)
    cv.text(x + 4, y + 10, kicker, 2, RED)
    yy = y + 10 + 7 * 2 + 8
    for line in wrap(headline, (w - 16) // 18):
        cv.text(x + 4, yy, line, 3, INK)
        yy += 7 * 3 + 3
    pic_h = 96
    pic(cv, x + 4, yy + 4, w - 8, pic_h)
    yy = yy + 4 + pic_h + 10
    cv.paragraph(x + 4, yy, caption, 2, INK, (w - 16) // 12, 4)


def build():
    cv = Canvas(W, H, PAPER)
    # outer frame
    cv.rect(12, 12, W - 24, 3, INK)
    cv.rect(12, H - 15, W - 24, 3, INK)
    cv.rect(12, 12, 3, H - 24, INK)
    cv.rect(W - 15, 12, 3, H - 24, INK)

    # masthead
    cv.text_center(W // 2, 34, "THE WORLD IN ONE PAGE", 6, INK)
    cv.text_center(W // 2, 34 + 7 * 6 + 10,
                   "SATURDAY 5 DECEMBER 2026", 4, RED)
    rule(cv, 138)

    # lead story: Ukraine
    lx, ly, lw = 24, 154, W - 48
    cv.text(lx + 4, ly + 6, "LEAD STORY  -  EUROPE", 2, RED)
    cv.text(lx + 4, ly + 30, "RUSSIAN STRIKES KILL", 4, INK)
    cv.text(lx + 4, ly + 30 + 7 * 4 + 4, "AT LEAST 12 IN UKRAINE", 4, INK)
    pic_ukraine(cv, lx + 4, ly + 104, 470, 128)
    end_y = cv.paragraph(lx + 490, ly + 104,
                         "OVERNIGHT BARRAGE OF 123 DRONES AND 25 MISSILES "
                         "HITS KYIV AND A DAM NEAR KHARKIV.", 2, INK, 33, 4)
    cv.text(lx + 490, end_y + 12, "REUTERS  -  KYIV", 2, GREY)
    rule(cv, 396)

    # grid of five stories + also-today box
    gx, gy = 24, 412
    cw, ch = 312, 268
    gap = 16
    stories = [
        ("ASIA  -  PAKISTAN", "MINE SIEGE ENDS: 8 HOSTAGES DEAD",
         "GUNMEN SEIZED THE REKO DIQ MINE. ALL 7 ATTACKERS KILLED. "
         "8 HOSTAGES DEAD.", pic_reko),
        ("AMERICAS  -  USA", "FORT HOOD SHOOTER EXECUTED",
         "NIDAL HASAN DIES BY FIRING SQUAD, THE FIRST US MILITARY "
         "EXECUTION IN OVER 60 YEARS.", pic_flag),
        ("SCIENCE  -  CHINA", "CHINA SAMPLES AN ASTEROID",
         "TIANWEN-2 SAMPLES ASTEROID KAMO'OALEWA, THE SMALLEST BODY EVER "
         "SAMPLED. SAMPLES DUE IN 2027.",
         pic_space),
        ("MIDDLE EAST", "US F-16 DOWN NEAR HORMUZ",
         "THE JET CRASHES INTO THE SEA NEAR THE STRAIT OF HORMUZ. THE "
         "PILOT IS RESCUED.", pic_jet),
        ("AFRICA  -  GAMBIA", "GAMBIA VOTES, HISTORY MADE",
         "POLLS CLOSE. ISATOU TOURAY IS THE FIRST WOMAN EVER TO RUN FOR "
         "PRESIDENT. RESULTS DUE SUNDAY.", pic_ballot),
    ]
    for i, (kicker, head, cap, pic) in enumerate(stories):
        px = gx + (i % 3) * (cw + gap)
        py = gy + (i // 3) * (ch + gap)
        panel(cv, px, py, cw, ch, kicker, head, cap, pic)

    # also-today box, bottom right cell
    bx = gx + 2 * (cw + gap)
    by = gy + (ch + gap)
    cv.rect(bx, by, cw, 3, INK)
    cv.text(bx + 4, by + 10, "ALSO TODAY", 2, RED)
    items = [
        "US JOBS: PAYROLLS FALL 6,000. JOBLESS RATE 4.0%.",
        "NVIDIA MISSES ITS SEC FILING DEADLINE.",
        "HADJAR TAKES HIS FIRST F1 POLE IN ABU DHABI.",
        "MAN UTD BEAT COVENTRY 3-1 AFTER A 95-MINUTE DELAY.",
    ]
    yy = by + 40
    for it in items:
        cv.text(bx + 4, yy, ">", 2, RED)
        yy = cv.paragraph(bx + 22, yy, it, 2, INK, 24, 4) + 6

    # footer
    rule(cv, 972)
    cv.text_center(W // 2, 982,
                   "SOURCES: REUTERS, AL JAZEERA, AP, US BUREAU OF LABOR STATISTICS",
                   2, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, build())
    print(f"wrote {path} ({size} bytes)")
    if size > 1048576:
        print("ERROR: image exceeds 1 MiB", file=sys.stderr)
        sys.exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
