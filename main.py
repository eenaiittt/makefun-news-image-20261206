#!/usr/bin/env python3
"""One-page newspaper for Sunday 6 December 2026.

A standard-library-only Python program. It paints a 1024 by 1024
front page -- masthead, lead story, an also-today strip, four story
cards and a footer -- with a hand-built 5 by 7 bitmap face, then
writes the picture out as a PNG. No network access, no clock, no
randomness: running it twice gives the same bytes twice.

Try it:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import binascii, os, struct, zlib

WIDTH = 1024
HEIGHT = 1024

# Ink palette for the page.
DEEP = (11, 31, 58)
SCARLET = (192, 57, 43)
JADE = (14, 124, 123)
OCHRE = (217, 142, 0)
INK = (20, 20, 20)
SMOKE = (90, 90, 90)
MIST = (235, 238, 242)
PAPER = (255, 255, 255)
OCEAN = (38, 92, 140)
PALE = (190, 220, 240)
GILT = (255, 220, 120)
SUN = (255, 200, 0)
ASH = (120, 120, 120)

# Bitmap face: 5 columns by 7 rows per letter. Each letter maps to
# seven plain decimal row values; bit 4 of a row is the leftmost
# column and bit 0 the rightmost. A row of 0 is blank.
TYPEFACE = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "'": (4, 4, 8, 0, 0, 0, 0),
    "\"": (10, 10, 0, 0, 0, 0, 0),
    "/": (1, 1, 2, 4, 8, 16, 16),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "%": (25, 25, 2, 4, 8, 19, 19),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "?": (14, 17, 1, 2, 4, 0, 4),
    "!": (4, 4, 4, 4, 4, 0, 4),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "+": (0, 4, 4, 14, 4, 4, 0),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "*": (0, 4, 21, 14, 21, 4, 0),
}


class Page:
    """An RGB picture held as raw bytes, plus the drawing tools."""

    def __init__(self):
        self.buf = bytearray(b"\xff" * (WIDTH * HEIGHT * 3))

    def dot(self, x, y, colour):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            at = (y * WIDTH + x) * 3
            self.buf[at], self.buf[at + 1], self.buf[at + 2] = colour

    def fill(self, x, y, w, h, colour):
        x0 = max(0, x)
        x1 = min(WIDTH, x + w)
        y0 = max(0, y)
        y1 = min(HEIGHT, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        band = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            at = (yy * WIDTH + x0) * 3
            self.buf[at:at + len(band)] = band

    def disc(self, cx, cy, r, colour):
        rr = r * r
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                dx = xx - cx
                dy = yy - cy
                if dx * dx + dy * dy <= rr:
                    self.dot(xx, yy, colour)

    def stroke(self, x0, y0, x1, y1, colour, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            px = x0 + dx * s // steps
            py = y0 + dy * s // steps
            for a in range(thick):
                for b in range(thick):
                    self.dot(px + a, py + b, colour)

    def put(self, x, y, s, scale, colour):
        s = s.upper()
        cx = x
        for ch in s:
            rows = TYPEFACE.get(ch, TYPEFACE[" "])
            for r, bits in enumerate(rows):
                for col in range(5):
                    if (bits >> (4 - col)) & 1:
                        self.fill(cx + col * scale, y + r * scale,
                                  scale, scale, colour)
            cx += 6 * scale
        return cx

    def measure(self, s, scale):
        return len(s.upper()) * 6 * scale - scale

    def flow(self, x, y, text, scale, colour, max_w, gap=4):
        words = text.upper().split(" ")
        lines = []
        current = ""
        for word in words:
            trial = (current + " " + word).strip()
            if self.measure(trial, scale) <= max_w or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        yy = y
        for ln in lines:
            self.put(x, yy, ln, scale, colour)
            yy += 7 * scale + gap
        return yy


def _block(tag, payload):
    size = struct.pack(">I", len(payload))
    check = struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
    return size + tag + payload + check


def encode_png(page):
    head = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    scan = bytearray()
    for row in range(HEIGHT):
        scan.append(0)
        scan += page.buf[row * WIDTH * 3:(row + 1) * WIDTH * 3]
    blob = zlib.compress(bytes(scan), 6)
    return (b"\x89PNG\r\n\x1a\n" + _block(b"IHDR", head)
            + _block(b"IDAT", blob) + _block(b"IEND", b""))


def paint_jet(p, ox, oy, bw, bh):
    """Jet above the sea, smoke trailing, inside its own box."""
    p.fill(ox, oy, bw, bh, PALE)
    p.fill(ox, oy + bh - 50, bw, 50, OCEAN)
    p.disc(ox + bw - 45, oy + 28, 15, SUN)
    p.fill(ox + 45, oy + 85, 170, 16, DEEP)
    p.stroke(ox + 215, oy + 85, ox + 245, oy + 93, DEEP, 6)
    p.stroke(ox + 215, oy + 101, ox + 245, oy + 93, DEEP, 6)
    p.stroke(ox + 110, oy + 93, ox + 80, oy + 135, DEEP, 8)
    p.stroke(ox + 140, oy + 93, ox + 170, oy + 130, DEEP, 8)
    p.stroke(ox + 55, oy + 85, ox + 35, oy + 55, DEEP, 8)
    p.disc(ox + 55, oy + 150, 12, SMOKE)
    p.disc(ox + 80, oy + 165, 16, SMOKE)
    p.disc(ox + 110, oy + 180, 20, ASH)
    p.stroke(ox + 10, oy + bh - 25, ox + 60, oy + bh - 25, PAPER, 2)
    p.stroke(ox + 200, oy + bh - 15, ox + 260, oy + bh - 15, PAPER, 2)


def paint_ballot(p, ox, oy, bw, bh):
    """Little ballot box, kept inside its own box."""
    p.fill(ox, oy, bw, bh, MIST)
    p.disc(ox + 50, oy + 20, 9, SCARLET)
    p.fill(ox + 28, oy + 32, 44, 6, INK)
    p.fill(ox + 20, oy + 38, 60, 34, DEEP)


def paint_chip(p, ox, oy, bw, bh):
    """Little processor, kept inside its own box."""
    p.fill(ox, oy, bw, bh, MIST)
    p.fill(ox + 14, oy + 14, bw - 28, bh - 28, INK)
    for pin in range(4):
        p.fill(ox + 20 + pin * 14, oy + 6, 6, 8, SMOKE)
        p.fill(ox + 20 + pin * 14, oy + bh - 14, 6, 8, SMOKE)
    p.fill(ox + 14, oy + bh // 2 - 6, 14, 12, JADE)
    p.put(ox + 32, oy + bh // 2 - 12, "NV", 3, PAPER)


def _masthead(p):
    p.fill(0, 0, WIDTH, 140, DEEP)
    p.put(32, 22, "THE WORLD IN ONE DAY", 5, PAPER)
    p.put(32, 92, "SUNDAY 6 DECEMBER 2026", 3, GILT)
    p.fill(0, 140, WIDTH, 8, SCARLET)


def _lead(p):
    p.fill(32, 164, 960, 288, MIST)
    p.fill(32, 164, 960, 6, SCARLET)
    p.put(56, 188, "MIDDLE EAST  -  STRAIT OF HORMUZ", 2, SCARLET)
    p.flow(56, 222, "F-16 DOWN IN HORMUZ, PILOT SAFE", 4, INK, 580, 8)
    p.flow(56, 306,
           "IRAN CLAIMS FRIENDLY FIRE. FIVE TANKERS ABLAZE. "
           "BOTH UNVERIFIED.", 2, SMOKE, 580, 6)
    p.flow(56, 358,
           "WASHINGTON, DEC 6 - A US F-16 WENT DOWN OFF OMAN ON "
           "FRIDAY. THE PILOT EJECTED AND WAS RESCUED BY AN "
           "UNMANNED DRONE BOAT. HE IS IN GOOD CONDITION. THE "
           "CAUSE IS UNDER INVESTIGATION.", 2, INK, 580, 6)
    paint_jet(p, 660, 196, 300, 240)


def _also_today(p):
    p.fill(32, 468, 960, 112, PAPER)
    p.fill(32, 468, 960, 4, DEEP)
    p.put(32, 476, "ALSO TODAY", 2, SCARLET)
    items = (
        (32, 500, "REKO DIQ: 8 KILLED. BARRICK HALTS WORK."),
        (352, 500, "FUJIAN TUNNEL FIRE KILLS 26 IN CHINA."),
        (672, 500, "PAPUA RIOTS: 64 DEAD, 11,000 FLEE."),
        (32, 538, "US JOBS FALL 6,000 IN NOVEMBER."),
        (352, 538, "US LAUNCHES H-1B AND PERM AUDIT."),
        (672, 538, "ETHIOPIA: ABIY TO BE PRESIDENT IN APRIL."),
    )
    for x0, y0, item in items:
        p.flow(x0, y0, item, 2, INK, 300, 4)


# Small pictures a story card can carry, picked by name.
ARTWORK = {
    "ballot": paint_ballot,
    "chip": paint_chip,
}


def _story_card(p, x, y, h, bar, kicker, head, body, head_w, body_dy, art):
    p.fill(x, y, 464, h, PAPER)
    p.fill(x, y, 464, 4, bar)
    p.put(x + 20, y + 18, kicker, 2, SCARLET)
    p.flow(x + 20, y + 46, head, 3, INK, head_w, 6)
    painter = ARTWORK.get(art)
    if painter is not None:
        painter(p, x + 344, y + 36, 100, 80)
    p.flow(x + 20, y + body_dy, body, 2, INK, 424, 5)


def _middle_row(p):
    for x0, kicker, head, body, art in (
        (32, "AFRICA", "BARROW WINS GAMBIA VOTE",
         "BARROW TAKES 53% IN SATURDAY'S VOTE. DARBOE, ON 28%, "
         "DISPUTES THE RESULT AND VOWS A COURT FIGHT.", "ballot"),
        (528, "TECHNOLOGY", "NVIDIA SINKS 7.8% AS 10-Q LATE",
         "SHARES CLOSE AT $138.81 AFTER THE CHIPMAKER ADMITS "
         "MATERIAL WEAKNESSES. IT MUST FILE BY DEC 9.", "chip"),
    ):
        _story_card(p, x0, 596, 204, DEEP, kicker, head, body, 320, 136, art)


def _bottom_row(p):
    for x0, kicker, head, body in (
        (32, "MARKETS", "BITCOIN NEAR $43,700 AFTER $40,833 LOW",
         "DOWN 26% IN A WEEK ON QUANTUM FEARS. "
         "FED DECIDES WEDNESDAY."),
        (528, "UNITED STATES", "FIRST US MILITARY EXECUTION IN 65 YEARS",
         "NIDAL HASAN, 56, IS EXECUTED BY FIRING SQUAD AT FORT "
         "HOOD FOR THE 2009 RAMPAGE THAT KILLED 13."),
    ):
        _story_card(p, x0, 816, 160, JADE, kicker, head, body, 424, 106, None)


def _footer(p):
    p.put(32, 990,
          "REPORTED ON 6 DEC 2026. SOURCES: REUTERS, AP, CNN, BBC, "
          "STRAITS TIMES.", 2, SMOKE)
    p.put(32, 1008,
          "SPORT: CHELSEA 3-0 LIVERPOOL. MAN UTD 3-1 COVENTRY. "
          "BRENTFORD 1-1 MAN CITY.", 2, SMOKE)


def main():
    p = Page()
    _masthead(p)
    _lead(p)
    _also_today(p)
    _middle_row(p)
    _bottom_row(p)
    _footer(p)
    dest = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(dest, exist_ok=True)
    with open(os.path.join(dest, "entry.png"), "wb") as fh:
        fh.write(encode_png(p))


if __name__ == "__main__":
    main()
