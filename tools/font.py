"""The English font: PT Serif rendered into the game's own proportional font files (docs/re/font.md).

eng.dat is 256x256 at 4 bits; cells are 20x20, 24 glyphs a row, two glyphs sharing each cell (even glyph in bits 0-1,
odd in bits 2-3). eng_pro.dat holds the advance of each glyph, which is also how many pixel columns get drawn."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TTF = ROOT / "fonts/PTSerif-Regular.ttf"
SIZE, BASELINE, CELL, COLS = 17, 15, 20, 24
DIGIT = 10  # digits and the pad share one width, so number columns line up
PAD = 0x7F  # blank, DIGIT wide: printf's column padding and what replaces an "@ n" icon
# typographic characters live in ASCII slots the game's text never uses
SLOTS = {"“": "{", "”": "}", "—": "|", "…": "^", "’": "`", "é": "_"}
HAIR = 0x7E  # blank, 1 px wide: pad_like in hooks.asm lines up text drawn in layers
BLANKS = {PAD: DIGIT, HAIR: 1}
CHARS = {code: chr(code) for code in range(0x20, 0x7E)}
CHARS.update({ord(slot): char for char, slot in SLOTS.items()})


def glyph(font, char):
    """(advance, 20x20 image with 2-bit levels)"""
    advance = DIGIT if char.isdigit() else round(font.getlength(char))
    ink = font.getbbox(char, anchor="ls")
    x = (advance - round(font.getlength(char))) // 2
    x = max(x, -ink[0])  # the drawer cuts at the cell's left edge and at the advance
    advance = max(advance, x + ink[2])
    if advance > CELL:
        raise ValueError(f"{char!r} is {advance} px wide, a cell holds {CELL}")
    im = Image.new("L", (CELL, CELL))
    ImageDraw.Draw(im).text((x, BASELINE), char, 255, font, anchor="ls")
    return advance, im.point(lambda v: min(3, (v + 30) // 72))


def build(eng, widths):
    """(eng.dat, eng_pro.dat) with the ASCII glyphs redrawn; the accents and button icons stay."""
    font = ImageFont.truetype(str(TTF), SIZE, layout_engine=ImageFont.Layout.BASIC)
    eng, widths = bytearray(eng), bytearray(widths)
    for code in range(0x20, 0x80):
        i = code - 0x20
        advance, im = (BLANKS[code], Image.new("L", (CELL, CELL))) if code in BLANKS else glyph(font, CHARS[code])
        widths[i] = advance
        left, top, shift = i % COLS // 2 * CELL, i // COLS * CELL, i % 2 * 2
        for y in range(CELL):
            for x in range(CELL):
                at, bits = divmod((top + y) * 256 + left + x, 2)
                bits = bits * 4 + shift
                eng[at] = eng[at] & ~(3 << bits) | im.getpixel((x, y)) << bits
    return bytes(eng), bytes(widths)


def encode(text):
    r"""English text (with \n as two characters) in the bytes the game draws."""
    return "".join(SLOTS.get(c, c) for c in text.replace("\\n", "\n")).encode("cp932")


def width(raw, widths):
    """Pixels of the widest line: the same sum as str_width in tools/asm/hooks.asm."""
    best = 0
    for line in raw.split(b"\n"):
        total, at, scale = 0, 0, 32
        while at < len(line):
            c = line[at]
            if c == 0x40 and line[at + 1:at + 2] == b" " and at + 2 < len(line):
                total, at = total + 30 * 32, at + 3
            elif 0x10 <= c < 0x20:  # squeeze: what follows is drawn (c + 1) / 32 wide
                scale, at = c + 1, at + 1
            elif c < 0x80:
                total, at = total + (widths[c - 0x20] * scale if c >= 0x20 else 0), at + 1
            elif 0xA0 <= c < 0xE0:
                total, at = total + 10 * scale, at + 1
            else:
                total, at = total + 20 * scale, at + 2
        best = max(best, total + 31 >> 5)
    return best
