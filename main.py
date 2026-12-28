#!/usr/bin/env python3
"""news-image-20261125 -- poster of the world's news of 25 November 2026.

Pure Python 3.13 standard library only. Draws a 1024x1024 PNG
(dark, high-contrast, amber accents) with a 5x7 bitmap font, a small
procedural icon per story, and a hand-rolled PNG encoder (zlib).
Deterministic: two runs produce byte-identical output.
"""
import os
import struct
import zlib

W = 1024
H = 1024

BG = (11, 11, 16)        # near-black
PANEL = (21, 21, 29)     # card background
AMBER = (245, 166, 35)   # accent
AMBER_DK = (176, 118, 20)
WHITE = (245, 245, 240)
GREY = (216, 216, 226)   # body text
MUTED = (170, 170, 182)

# ---------------------------------------------------------------- font 5x7
# Each glyph: 7 rows of 5 characters, '#' = on.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '&': (".###.", "#...#", "#...#", ".#.#.", "#..#.", "#.#..", ".##.#"),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '|': ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
}

CHAR_W = 5
CHAR_H = 7


def text_width(text, scale, spacing=None):
    if spacing is None:
        spacing = scale
    return len(text) * (CHAR_W * scale + spacing) - spacing


def wrap_text(text, max_chars):
    """Greedy word wrap; returns list of lines, each <= max_chars."""
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= max_chars:
                cur += " " + w
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect_outline(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        """Bresenham line, thickness t (square brush)."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_poly(self, pts, c):
        """Scanline fill of a simple polygon (even-odd)."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                    xs.append(x)
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j] + 0.5), int(xs[j + 1] + 0.5)):
                    self.set(x, y, c)

    def circle_outline(self, cx, cy, r, c, t=2):
        for a in range(360):
            import math
            x = int(cx + r * math.cos(math.radians(a)))
            y = int(cy + r * math.sin(math.radians(a)))
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)

    def text(self, x, y, s, scale, c, spacing=None):
        if spacing is None:
            spacing = scale
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[' '])
            for row in range(CHAR_H):
                for col in range(CHAR_W):
                    if g[row][col] == '#':
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, c)
            cx += CHAR_W * scale + spacing
        return cx

    def text_centered(self, y, s, scale, c):
        w = text_width(s.upper(), scale)
        self.text((self.w - w) // 2, y, s, scale, c)


# -------------------------------------------------------------------- icons
def icon_cyber(cv, x, y, s=64):
    """Shield with a lock."""
    cx, cy = x + s // 2, y + s // 2
    pts = [(cx, cy - 26), (cx + 22, cy - 16), (cx + 22, cy + 2),
           (cx, cy + 26), (cx - 22, cy + 2), (cx - 22, cy - 16)]
    cv.fill_poly(pts, AMBER_DK)
    pts2 = [(cx, cy - 21), (cx + 17, cy - 13), (cx + 17, cy + 1),
            (cx, cy + 21), (cx - 17, cy + 1), (cx - 17, cy - 13)]
    cv.fill_poly(pts2, BG)
    cv.fill_rect(cx - 9, cy - 2, 18, 13, WHITE)
    cv.fill_rect(cx - 5, cy - 10, 10, 9, WHITE)
    cv.fill_rect(cx - 2, cy - 7, 4, 6, BG)


def icon_space(cv, x, y, s=64):
    """Rocket climbing past stars -- drawn large and bold."""
    cx = x + s // 2
    cv.fill_poly([(cx, y + 0), (cx + 11, y + 22), (cx - 11, y + 22)], AMBER)
    cv.fill_rect(cx - 11, y + 22, 22, 22, WHITE)
    cv.fill_poly([(cx - 11, y + 30), (cx - 24, y + 46), (cx - 11, y + 44)], AMBER)
    cv.fill_poly([(cx + 11, y + 30), (cx + 24, y + 46), (cx + 11, y + 44)], AMBER)
    cv.fill_poly([(cx, y + 62), (cx + 7, y + 44), (cx - 7, y + 44)], AMBER)
    cv.fill_rect(cx - 5, y + 28, 10, 10, AMBER)
    # stars: small plus marks
    for sx, sy in ((x + 4, y + 8), (x + 56, y + 4), (x + 54, y + 48)):
        cv.fill_rect(sx, sy, 2, 6, WHITE)
        cv.fill_rect(sx - 2, sy + 2, 6, 2, WHITE)


def icon_tower(cv, x, y, s=64):
    """Skyscraper with a strike burst."""
    cx = x + s // 2
    cv.fill_rect(cx - 13, y + 14, 26, 44, WHITE)
    cv.fill_poly([(cx, y + 2), (cx + 5, y + 14), (cx - 5, y + 14)], AMBER)
    for wy in (22, 30, 38, 46):
        cv.fill_rect(cx - 9, y + wy, 5, 4, BG)
        cv.fill_rect(cx + 4, y + wy, 5, 4, BG)
    cv.fill_rect(cx - 13, y + 58, 26, 4, AMBER)
    for dx, dy in ((-24, -8), (-18, -16), (24, -8), (18, -16), (0, -20)):
        cv.line(cx, y + 8, cx + dx, y + 8 + dy, AMBER, 2)


def icon_health(cv, x, y, s=64):
    """Medical cross in a ring."""
    cx, cy = x + s // 2, y + s // 2
    cv.circle_outline(cx, cy, 27, AMBER, 3)
    cv.fill_rect(cx - 7, cy - 18, 14, 36, WHITE)
    cv.fill_rect(cx - 18, cy - 7, 36, 14, WHITE)


def icon_chip(cv, x, y, s=64):
    """Microchip."""
    cx, cy = x + s // 2, y + s // 2
    for i in range(4):
        off = -15 + i * 10
        cv.fill_rect(cx + off, cy - 30, 4, 8, AMBER)
        cv.fill_rect(cx + off, cy + 22, 4, 8, AMBER)
        cv.fill_rect(cx - 30, cy + off, 8, 4, AMBER)
        cv.fill_rect(cx + 22, cy + off, 8, 4, AMBER)
    cv.fill_rect(cx - 22, cy - 22, 44, 44, WHITE)
    cv.fill_rect(cx - 15, cy - 15, 30, 30, BG)
    cv.fill_rect(cx - 8, cy - 8, 16, 16, AMBER)


def icon_radar(cv, x, y, s=64):
    """Radar rings with a jet."""
    cx, cy = x + s // 2, y + s // 2
    cv.circle_outline(cx, cy, 27, AMBER, 2)
    cv.circle_outline(cx, cy, 18, AMBER, 2)
    cv.circle_outline(cx, cy, 9, AMBER, 2)
    cv.line(cx, cy, cx + 24, cy - 12, AMBER, 2)
    cv.fill_rect(cx + 20, cy - 16, 5, 5, WHITE)
    cv.fill_poly([(cx - 14, cy + 14), (cx - 2, cy + 6),
                  (cx - 2, cy + 16)], WHITE)
    cv.fill_poly([(cx - 14, cy + 14), (cx - 2, cy + 16),
                  (cx - 8, cy + 20)], AMBER)


ICONS = {
    'cyber': icon_cyber,
    'space': icon_space,
    'tower': icon_tower,
    'health': icon_health,
    'chip': icon_chip,
    'radar': icon_radar,
}

# ------------------------------------------------------------------ stories
# Six stories first reported on 25 November 2026 (see SOURCES.md).
STORIES = [
    dict(icon='cyber', kicker='CYBER  |  USA', num='01',
         source='VIA CNN / NYT',
         headline="CIA AND ODNI HIT BY CYBER BREACH",
         body="Hack exposes unclassified open-source system. Officials: no classified data touched."),
    dict(icon='space', kicker='SPACE  |  CHINA', num='02',
         source='VIA XINHUA',
         headline="FIRST PAKISTANI FLIES TO TIANGONG ABOARD SHENZHOU-24",
         body="Muhammad Zeeshan Ali joins Tiangong, the first foreign visitor to China's station."),
    dict(icon='tower', kicker='MIDDLE EAST  |  RIYADH', num='03',
         source='VIA REUTERS',
         headline="HOUTHI DRONE HITS RIYADH'S TALLEST TOWER",
         body="11 wounded in the second strike on the PIF skyscraper in less than a week."),
    dict(icon='health', kicker='HEALTH  |  CONGO', num='04',
         source='VIA WHO',
         headline="WHO EVACUATES EBOLA STAFF AMID FIGHTING",
         body="Workers sheltered three days in an Ituri hospital before a risky evacuation."),
    dict(icon='chip', kicker='TECH  |  USA-CHINA', num='05',
         source='VIA REUTERS',
         headline="HUAWEI GUILTY IN TRADE-SECRETS TRIAL",
         body="Guilty on 10 of 12 counts, including bank fraud, after a three-month New York trial."),
    dict(icon='radar', kicker='EUROPE  |  NATO', num='06',
         source='VIA NEWS WIRES',
         headline="NATO TO SEND EARLY-WARNING JETS TO POLAND",
         body="Alliance boosts air watch after missiles landed in Poland in a Ukraine strike."),
]


def draw_card(cv, x, y, w, h, story):
    cv.fill_rect(x, y, w, h, PANEL)
    cv.rect_outline(x, y, w, h, AMBER_DK, 1)
    cv.fill_rect(x, y, w, 6, AMBER)
    # icon column
    ix = x + 18
    iy = y + (h - 64) // 2
    ICONS[story['icon']](cv, ix, iy)
    cv.vline(x + 96, y + 18, h - 36, AMBER_DK, 2)
    # story number, top-right
    cv.text(x + w - 18 - text_width(story['num'], 3, spacing=2),
            y + 18, story['num'], 3, AMBER_DK, spacing=2)
    # text column
    tx = x + 112
    tw = w - 112 - 18
    cv.text(tx, y + 20, story['kicker'], 2, AMBER)
    hl = wrap_text(story['headline'], tw // (5 * 3 + 2))
    hy = y + 46
    for ln in hl[:3]:
        cv.text(tx, hy, ln, 3, WHITE, spacing=2)
        hy += 25
    bl = wrap_text(story['body'], tw // (5 * 2 + 1))
    by = hy + 12
    for ln in bl[:3]:
        cv.text(tx, by, ln, 2, GREY, spacing=1)
        by += 17
    # source line
    cv.hline(tx, by + 8, tw, AMBER_DK, 1)
    cv.text(tx, by + 16, story['source'], 2, MUTED, spacing=1)


def draw_poster():
    cv = Canvas(W, H, BG)
    # faint amber frame
    cv.rect_outline(14, 14, W - 28, H - 28, AMBER_DK, 2)
    # masthead
    cv.text_centered(44, "THE WORLD IN ONE DAY", 6, WHITE)
    cv.hline(212, 118, 600, AMBER, 4)
    cv.text_centered(136, "WEDNESDAY, 25 NOVEMBER 2026", 4, AMBER)
    cv.text_centered(182, "SIX STORIES THAT DEFINED THE DAY", 2, MUTED)
    # grid 2 x 3
    gx, gy = 36, 222
    cw, ch, gap = 468, 236, 16
    for i, story in enumerate(STORIES):
        cx = gx + (i % 2) * (cw + gap)
        cy = gy + (i // 2) * (ch + gap)
        draw_card(cv, cx, cy, cw, ch, story)
    # footer
    cv.text_centered(972, "25 NOVEMBER 2026 - THE DAY IN ONE PICTURE - MAKE.FUN",
                     2, MUTED)
    return cv


# ---------------------------------------------------------------------- PNG
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(draw_poster())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
