#!/usr/bin/env python3
"""Sum up 6 December 2026 world news in one image.

Standard library only. Draws a 1024x1024 newspaper front page with a
5x7 bitmap font, encodes it as PNG, and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
No network. Same input gives the same bytes on every run.

Run locally:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

NAVY = (11, 31, 58)
RED = (192, 57, 43)
TEAL = (14, 124, 123)
AMBER = (217, 142, 0)
DARK = (20, 20, 20)
GREY = (90, 90, 90)
LIGHT = (235, 238, 242)
WHITE = (255, 255, 255)
SEA = (38, 92, 140)
SKY = (190, 220, 240)

# 5x7 bitmap font: each glyph is 7 rows, each row a 5-bit mask.
FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ',': (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    '-': (0, 0, 0, 0x0E, 0, 0, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0, 0, 0, 0, 0),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    '+': (0, 0x04, 0x04, 0x0E, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
}


class Canvas:
    def __init__(self):
        self.px = bytearray(b'\xff' * (W * H * 3))

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(H, y + h)):
            base = (yy * W + max(0, x)) * 3
            for xx in range(max(0, x), min(W, x + w)):
                i = (yy * W + xx) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            for a in range(thick):
                for b in range(thick):
                    self.set(x + a, y + b, color)

    def text(self, x, y, s, scale, color):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s.upper()) * 6 * scale - scale

    def wrap(self, x, y, text, scale, color, max_w, line_gap=4):
        words = text.upper().split(' ')
        lines = []
        cur = ''
        for word in words:
            trial = (cur + ' ' + word).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        yy = y
        for ln in lines:
            self.text(x, yy, ln, scale, color)
            yy += 7 * scale + line_gap
        return yy


def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        return out + struct.pack('>I', binascii.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas.px[y * W * 3:(y + 1) * W * 3]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 6))
            + chunk(b'IEND', b''))


def draw_jet(c, x, y, w, h):
    # Jet over the sea, with a smoke plume. Stays inside its w x h box.
    c.rect(x, y, w, h, SKY)
    c.rect(x, y + h - 50, w, 50, SEA)
    c.circle(x + w - 45, y + 28, 15, (255, 200, 0))
    # Fuselage and nose.
    c.rect(x + 45, y + 85, 170, 16, NAVY)
    c.line(x + 215, y + 85, x + 245, y + 93, NAVY, 6)
    c.line(x + 215, y + 101, x + 245, y + 93, NAVY, 6)
    # Wings and tail fin.
    c.line(x + 110, y + 93, x + 80, y + 135, NAVY, 8)
    c.line(x + 140, y + 93, x + 170, y + 130, NAVY, 8)
    c.line(x + 55, y + 85, x + 35, y + 55, NAVY, 8)
    # Smoke plume trailing below the jet.
    c.circle(x + 55, y + 150, 12, GREY)
    c.circle(x + 80, y + 165, 16, GREY)
    c.circle(x + 110, y + 180, 20, (120, 120, 120))
    # Wave marks.
    c.line(x + 10, y + h - 25, x + 60, y + h - 25, WHITE, 2)
    c.line(x + 200, y + h - 15, x + 260, y + h - 15, WHITE, 2)


def draw_ballot(c, x, y, w, h):
    # Small ballot-box icon that stays inside its w x h box.
    c.rect(x, y, w, h, LIGHT)
    c.circle(x + 50, y + 20, 9, RED)
    c.rect(x + 28, y + 32, 44, 6, DARK)
    c.rect(x + 20, y + 38, 60, 34, NAVY)


def draw_chip(c, x, y, w, h):
    # Small chip icon that stays inside its w x h box.
    c.rect(x, y, w, h, LIGHT)
    c.rect(x + 14, y + 14, w - 28, h - 28, DARK)
    for i in range(4):
        c.rect(x + 20 + i * 14, y + 6, 6, 8, GREY)
        c.rect(x + 20 + i * 14, y + h - 14, 6, 8, GREY)
    c.rect(x + 14, y + h // 2 - 6, 14, 12, TEAL)
    c.text(x + 32, y + h // 2 - 12, 'NV', 3, WHITE)


def main():
    c = Canvas()
    # Masthead.
    c.rect(0, 0, W, 140, NAVY)
    c.text(32, 22, 'THE WORLD IN ONE DAY', 5, WHITE)
    c.text(32, 92, 'SUNDAY 6 DECEMBER 2026', 3, (255, 220, 120))
    c.rect(0, 140, W, 8, RED)

    # Main story: F-16 down in Hormuz.
    c.rect(32, 164, 960, 288, LIGHT)
    c.rect(32, 164, 960, 6, RED)
    c.text(56, 188, 'MIDDLE EAST  -  STRAIT OF HORMUZ', 2, RED)
    c.wrap(56, 222, 'F-16 DOWN IN HORMUZ, PILOT SAFE', 4, DARK, 580, 8)
    c.wrap(56, 306,
           'IRAN CLAIMS FRIENDLY FIRE. FIVE TANKERS ABLAZE. '
           'BOTH UNVERIFIED.', 2, GREY, 580, 6)
    c.wrap(56, 358,
           'WASHINGTON, DEC 6 - A US F-16 WENT DOWN OFF OMAN ON '
           'FRIDAY. THE PILOT EJECTED AND WAS RESCUED BY AN '
           'UNMANNED DRONE BOAT. HE IS IN GOOD CONDITION. THE '
           'CAUSE IS UNDER INVESTIGATION.', 2, DARK, 580, 6)
    draw_jet(c, 660, 196, 300, 240)

    # "Also today" strip: six short items, three columns by two rows.
    c.rect(32, 468, 960, 112, WHITE)
    c.rect(32, 468, 960, 4, NAVY)
    c.text(32, 476, 'ALSO TODAY', 2, RED)
    for x0, item in (
        (32, 'REKO DIQ: 8 KILLED. BARRICK HALTS WORK.'),
        (352, 'FUJIAN TUNNEL FIRE KILLS 26 IN CHINA.'),
        (672, 'PAPUA RIOTS: 64 DEAD, 11,000 FLEE.'),
    ):
        c.wrap(x0, 500, item, 2, DARK, 300, 4)
    for x0, item in (
        (32, 'US JOBS FALL 6,000 IN NOVEMBER.'),
        (352, 'US LAUNCHES H-1B AND PERM AUDIT.'),
        (672, 'ETHIOPIA: ABIY TO BE PRESIDENT IN APRIL.'),
    ):
        c.wrap(x0, 538, item, 2, DARK, 300, 4)

    # Middle row: Gambia and Nvidia.
    for x0, kicker, head, body, art in (
        (32, 'AFRICA', 'BARROW WINS GAMBIA VOTE',
         'BARROW TAKES 53% IN SATURDAY\'S VOTE. DARBOE, ON 28%, '
         'DISPUTES THE RESULT AND VOWS A COURT FIGHT.', 'ballot'),
        (528, 'TECHNOLOGY', 'NVIDIA SINKS 7.8% AS 10-Q LATE',
         'SHARES CLOSE AT $138.81 AFTER THE CHIPMAKER ADMITS '
         'MATERIAL WEAKNESSES. IT MUST FILE BY DEC 9.', 'chip'),
    ):
        c.rect(x0, 596, 464, 204, WHITE)
        c.rect(x0, 596, 464, 4, NAVY)
        c.text(x0 + 20, 614, kicker, 2, RED)
        c.wrap(x0 + 20, 642, head, 3, DARK, 320, 6)
        if art == 'ballot':
            draw_ballot(c, x0 + 344, 632, 100, 80)
        else:
            draw_chip(c, x0 + 344, 632, 100, 80)
        c.wrap(x0 + 20, 732, body, 2, DARK, 424, 5)

    # Bottom row: Bitcoin and the Hasan execution.
    for x0, kicker, head, body in (
        (32, 'MARKETS', 'BITCOIN NEAR $43,700 AFTER $40,833 LOW',
         'DOWN 26% IN A WEEK ON QUANTUM FEARS. '
         'FED DECIDES WEDNESDAY.'),
        (528, 'UNITED STATES', 'FIRST US MILITARY EXECUTION IN 65 YEARS',
         'NIDAL HASAN, 56, IS EXECUTED BY FIRING SQUAD AT FORT '
         'HOOD FOR THE 2009 RAMPAGE THAT KILLED 13.'),
    ):
        c.rect(x0, 816, 464, 160, WHITE)
        c.rect(x0, 816, 464, 4, TEAL)
        c.text(x0 + 20, 834, kicker, 2, RED)
        c.wrap(x0 + 20, 862, head, 3, DARK, 424, 6)
        c.wrap(x0 + 20, 922, body, 2, DARK, 424, 5)

    c.text(32, 990,
           'REPORTED ON 6 DEC 2026. SOURCES: REUTERS, AP, CNN, BBC, '
           'STRAITS TIMES.', 2, GREY)
    c.text(32, 1008,
           'SPORT: CHELSEA 3-0 LIVERPOOL. MAN UTD 3-1 COVENTRY. '
           'BRENTFORD 1-1 MAN CITY.', 2, GREY)

    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(c)
    with open(os.path.join(out_dir, 'entry.png'), 'wb') as f:
        f.write(data)


if __name__ == '__main__':
    main()
