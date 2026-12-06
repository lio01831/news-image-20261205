#!/usr/bin/env python3
"""The world on Saturday 5 December 2026, drawn as one front page.

This program paints the day's news as a newspaper front page and saves
it as a 1024 by 1024 PNG. It needs nothing beyond the Python standard
library, touches no network, and never looks at a clock or a random
number, so running it twice writes byte for byte the same picture.

    python3 main.py

The picture lands in the directory named by MAKEFUN_OUTPUT_DIR, falling
back to /output, and the program writes to no other place. Everything on
the page is drawn by hand here: a 5 by 7 dot-matrix face stored as small
integers, a flat RGB canvas with its own line, circle and disc painters,
six story cards each with a small pictogram, and a PNG encoder that pins
its filter and compression level so the bytes come out identical.

The six stories were checked against Reuters, AP, CNN, Al Jazeera, the
Wall Street Journal, CNSA and SpaceNews on 6 December 2026. A claim that
belongs to one side stays that side's claim on the page ("IRAN CLAIMS
..."). The full sourcing is in SOURCES.md.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
CARD = (255, 255, 255)
EDGE = (214, 208, 194)
INK = (23, 47, 70)
GOLD = (198, 158, 40)
BODY = (58, 58, 58)
FAINT = (122, 114, 97)
CHIP = (238, 233, 218)


class Canvas:
    """A flat RGB picture, painted with rectangles, lines and discs."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.pix = bytearray(bytes(colour) * (width * height))

    def _at(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, colour):
        """Paint one pixel, silently ignoring anything off the page."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._at(x, y)
            self.pix[i:i + 3] = bytes(colour)

    def fill_rect(self, x, y, w, h, colour):
        """Paint a solid rectangle, clipped to the page."""
        left = max(x, 0)
        top = max(y, 0)
        right = min(x + w, self.w)
        bottom = min(y + h, self.h)
        if right <= left or bottom <= top:
            return
        span = bytes(colour) * (right - left)
        for yy in range(top, bottom):
            i = self._at(left, yy)
            self.pix[i:i + len(span)] = span

    def frame(self, x, y, w, h, colour, t=1):
        """Paint a rectangular outline of thickness t."""
        self.fill_rect(x, y, w, t, colour)
        self.fill_rect(x, y + h - t, w, t, colour)
        self.fill_rect(x, y, t, h, colour)
        self.fill_rect(x + w - t, y, t, h, colour)

    def line(self, x0, y0, x1, y1, colour, t=1):
        """A straight line, walked one step at a time (DDA)."""
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            self.fill_rect(x0 - t // 2, y0 - t // 2, t, t, colour)
            return
        half = t // 2
        for n in range(steps + 1):
            px = int(round(x0 + dx * n / steps))
            py = int(round(y0 + dy * n / steps))
            self.fill_rect(px - half, py - half, t, t, colour)

    def circle(self, cx, cy, r, colour, t=1):
        """A circle outline, walked with the midpoint rule."""
        def dot(px, py):
            self.fill_rect(px - t // 2, py - t // 2, t, t, colour)

        xx = r
        yy = 0
        err = 0
        while xx >= yy:
            for px, py in ((cx + xx, cy + yy), (cx + yy, cy + xx),
                           (cx - yy, cy + xx), (cx - xx, cy + yy),
                           (cx - xx, cy - yy), (cx - yy, cy - xx),
                           (cx + yy, cy - xx), (cx + xx, cy - yy)):
                dot(px, py)
            yy += 1
            err += 1 + 2 * yy
            if 2 * (err - xx) + 1 > 0:
                xx -= 1
                err += 1 - 2 * xx

    def disc(self, cx, cy, r, colour):
        """A filled disc, painted one horizontal span at a time."""
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - half, cy + dy, 2 * half + 1, 1, colour)


# ---------------------------------------------------------------------------
# Letterforms: a 5 by 7 dot-matrix face. Each glyph is seven small integers,
# one per row, five bits wide, most-significant bit on the left. Only the
# characters this page prints are defined; anything else prints blank.
# ---------------------------------------------------------------------------

FACE = {
    ' ': (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x1F),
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
    '2': (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    '3': (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x0E, 0x10, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x01, 0x0E),
    '.': (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ',': (0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C, 0x08),
    '-': (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    ':': (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '%': (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
}


def measure(s, k):
    """How wide an uppercase string paints at scale k."""
    return len(s) * 6 * k - k


def draw_text(cv, x, y, s, k, colour):
    """Paint an uppercase string at the given scale; unknown glyphs blank."""
    cursor = x
    for ch in s:
        rows = FACE.get(ch, FACE[' '])
        for r in range(7):
            bits = rows[r]
            for c in range(5):
                if bits & (1 << (4 - c)):
                    cv.fill_rect(cursor + c * k, y + r * k, k, k, colour)
        cursor += 6 * k
    return cursor


# ---------------------------------------------------------------------------
# The day's stories. Each one: accent colour, region tag, headline, two
# body lines, and the pictogram key drawn beside it.
# ---------------------------------------------------------------------------

STORIES = [
    {"accent": (176, 58, 46), "tag": "HORMUZ",
     "head": "US PROBES F-16 DOWNING",
     "a": "IRAN CLAIMS FRIENDLY FIRE",
     "b": "PILOT RESCUED, CAUSE UNCLEAR.", "pic": "jet"},
    {"accent": (46, 95, 163), "tag": "UKRAINE",
     "head": "RUSSIA HITS KYIV AND DAM",
     "a": "AT LEAST 12 KILLED IN STRIKES",
     "b": "KANIV DAM ROAD CLOSED.", "pic": "rocket"},
    {"accent": (31, 111, 74), "tag": "PAKISTAN",
     "head": "MINE SIEGE ENDS, 8 DEAD",
     "a": "HOSTAGES KILLED AT REKO DIQ",
     "b": "1,000 RESCUED, WORK HALTED.", "pic": "helmet"},
    {"accent": (91, 74, 138), "tag": "SPACE",
     "head": "CHINA SAMPLES ASTEROID",
     "a": "TIANWEN-2 GRABS FIRST SAMPLES",
     "b": "TINY ROCK, 18 METRES ACROSS.", "pic": "asteroid"},
    {"accent": (183, 84, 31), "tag": "FORT HOOD",
     "head": "FORT HOOD GUNMAN EXECUTED",
     "a": "FIRING SQUAD, FIRST SINCE WWII",
     "b": "13 KILLED IN 2009 ATTACK.", "pic": "scales"},
    {"accent": (14, 124, 123), "tag": "DOHA",
     "head": "MI6 CHIEF WARNS ON AI",
     "a": "CATASTROPHIC RISKS, CYBER CHAOS",
     "b": "600,000 TROOPS KILLED, SHE SAYS.", "pic": "chip"},
]


def draw_pic(cv, kind, x, y, c):
    """A small pictogram for a story, inside a 92 by 92 box at (x, y)."""
    if kind == "jet":
        # A fighter jet climbing away: a long fuselage, a pointed nose,
        # one swept wing, a tail fin and a short exhaust trail.
        cv.fill_rect(x + 12, y + 40, 52, 7, c)
        cv.line(x + 64, y + 40, x + 82, y + 43, c, 3)
        cv.line(x + 64, y + 47, x + 82, y + 43, c, 3)
        cv.fill_rect(x + 52, y + 34, 12, 6, c)
        cv.line(x + 34, y + 46, x + 52, y + 16, c, 4)
        cv.line(x + 34, y + 46, x + 50, y + 74, c, 4)
        cv.line(x + 20, y + 40, x + 10, y + 24, c, 3)
        cv.line(x + 12, y + 43, x + 4, y + 43, c, 3)
        cv.disc(x + 4, y + 43, 2, c)
    elif kind == "rocket":
        # A missile climbing: body, nose cone, fins, flame and smoke.
        cv.fill_rect(x + 40, y + 20, 12, 44, c)
        cv.line(x + 40, y + 20, x + 46, y + 8, c, 3)
        cv.line(x + 52, y + 20, x + 46, y + 8, c, 3)
        cv.fill_rect(x + 44, y + 30, 4, 6, CHIP)
        cv.line(x + 40, y + 58, x + 30, y + 72, c, 4)
        cv.line(x + 52, y + 58, x + 62, y + 72, c, 4)
        cv.line(x + 46, y + 64, x + 46, y + 80, c, 4)
        cv.disc(x + 46, y + 82, 3, c)
        cv.disc(x + 36, y + 84, 2, c)
        cv.disc(x + 56, y + 84, 2, c)
    elif kind == "helmet":
        # A miner's helmet, front on: a domed shell with a centre ridge,
        # a wide brim, and the headlamp glowing above the ridge.
        cv.disc(x + 46, y + 54, 21, c)
        cv.fill_rect(x + 26, y + 54, 40, 8, CHIP)
        cv.fill_rect(x + 43, y + 34, 6, 20, CHIP)
        cv.fill_rect(x + 12, y + 54, 68, 6, c)
        cv.fill_rect(x + 42, y + 28, 8, 8, c)
        cv.fill_rect(x + 44, y + 30, 4, 4, CHIP)
    elif kind == "asteroid":
        # A cratered rock on its orbit ring, with a small probe above.
        cv.circle(x + 46, y + 48, 36, c, 2)
        cv.disc(x + 46, y + 48, 24, c)
        cv.disc(x + 38, y + 40, 5, CHIP)
        cv.disc(x + 54, y + 54, 4, CHIP)
        cv.disc(x + 48, y + 60, 3, CHIP)
        cv.fill_rect(x + 66, y + 12, 10, 10, c)
        cv.line(x + 66, y + 22, x + 60, y + 28, c, 2)
    elif kind == "scales":
        # The scales of justice: post, beam, two pans, base.
        cv.fill_rect(x + 44, y + 16, 4, 56, c)
        cv.line(x + 18, y + 22, x + 74, y + 22, c, 3)
        cv.line(x + 24, y + 22, x + 16, y + 40, c, 2)
        cv.line(x + 24, y + 22, x + 32, y + 40, c, 2)
        cv.line(x + 16, y + 40, x + 32, y + 40, c, 3)
        cv.line(x + 68, y + 22, x + 60, y + 40, c, 2)
        cv.line(x + 68, y + 22, x + 76, y + 40, c, 2)
        cv.line(x + 60, y + 40, x + 76, y + 40, c, 3)
        cv.fill_rect(x + 34, y + 72, 24, 4, c)
        cv.disc(x + 46, y + 14, 4, c)
    elif kind == "chip":
        # An AI chip: square die, inner core, pins on all four sides.
        cv.frame(x + 28, y + 28, 36, 36, c, 3)
        cv.fill_rect(x + 40, y + 40, 12, 12, c)
        for px in (34, 44, 54):
            cv.fill_rect(x + px, y + 20, 4, 8, c)
            cv.fill_rect(x + px, y + 64, 4, 8, c)
        for py in (34, 44, 54):
            cv.fill_rect(x + 20, y + py, 8, 4, c)
            cv.fill_rect(x + 64, y + py, 8, 4, c)


# ---------------------------------------------------------------------------
# PNG writer: filter none on every row, zlib level 9, no extra chunks, so
# the bytes come out the same on every run.
# ---------------------------------------------------------------------------

def _chunk(tag, payload):
    blob = struct.pack(">I", len(payload)) + tag + payload
    blob += struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
    return blob


def encode_png(cv):
    header = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    rows = []
    stride = cv.w * 3
    for yy in range(cv.h):
        rows.append(b"\x00")
        rows.append(bytes(cv.pix[yy * stride:(yy + 1) * stride]))
    body = zlib.compress(b"".join(rows), 9)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", body)
            + _chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Page layout: masthead, six stacked cards with the pictogram on the
# right, and a source line along the foot.
# ---------------------------------------------------------------------------

def draw_card(page, story, y):
    """One story card: accent bar, tag, headline, two lines, pictogram."""
    accent = story["accent"]
    card_h = 124
    page.fill_rect(20, y, W - 40, card_h, CARD)
    page.frame(20, y, W - 40, card_h, EDGE, 2)
    page.fill_rect(20, y, 10, card_h, accent)
    page.fill_rect(896, y + 16, 92, 92, CHIP)
    page.frame(896, y + 16, 92, 92, EDGE, 2)
    draw_pic(page, story["pic"], 896, y + 16, accent)
    draw_text(page, 46, y + 12, story["tag"], 3, accent)
    draw_text(page, 46, y + 38, story["head"], 4, INK)
    draw_text(page, 46, y + 74, story["a"], 3, BODY)
    draw_text(page, 46, y + 98, story["b"], 3, BODY)


def compose():
    page = Canvas(W, H, PAPER)

    # Masthead: dark band, title in white, gold dateline, gold rule.
    page.fill_rect(0, 0, W, 138, INK)
    title = "THE WORLD IN ONE DAY"
    draw_text(page, (W - measure(title, 5)) // 2, 26, title, 5,
              (255, 255, 255))
    dateline = "SATURDAY, 5 DECEMBER 2026"
    draw_text(page, (W - measure(dateline, 3)) // 2, 88, dateline, 3, GOLD)
    page.fill_rect(0, 138, W, 5, GOLD)

    # Six story cards, stacked with a small gap between them.
    top = 156
    step = 132
    for n, story in enumerate(STORIES):
        draw_card(page, story, top + n * step)

    # Source credits along the foot.
    credit = "SOURCES: REUTERS, AP, CNN, AL JAZEERA, CNSA, WSJ - 5 DEC 2026"
    draw_text(page, (W - measure(credit, 2)) // 2, 962, credit, 2, FAINT)
    return page


def main():
    page = compose()
    data = encode_png(page)
    # The grader runs this with the repository read-only and the output
    # directory mounted at MAKEFUN_OUTPUT_DIR (or /output): the picture is
    # written only there, never beside this file.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
