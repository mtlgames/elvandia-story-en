"""Redraw the graphics text in English (docs/re/graphics.md).

    python -X utf8 tools/gfx.py [NAME ...]   write work/gfx/en/*.png (on black) for a look; no NAME: all of them
NAME is part of a path, as telop/00/28. build.py calls textures() for the new files. Texts: gfx/telop/*.tsv (chapter
narration, transcribed from the pictures), the chapter titles in script/rtb/W*.json, and the short labels below."""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import batches
import tim2

ROOT = Path(__file__).resolve().parents[1]
TELOPS = ROOT / "gfx/telop"  # <folder>.tsv: name, Japanese, English
TEXT, BOLD, DISPLAY = "PTSerif-Regular.ttf", "PTSerif-Bold.ttf", "Almendra-Bold.ttf"
ROUTES = {"00": "KS", "01": "Y", "02": "H"}  # texture folder -> script letter: W<letter><chapter>.json
STITLE = re.compile(r"dmap/stitle/(\d\d)/(\d\d)/stitle\.tm2")
TELOP = re.compile(r"dmap/telop/(\d\d)/(\d\d)/(telop00|terop_a|terop_b)\.tm2")
PITCH, TOP, LEFT, PAGE = 64, 32, 16, 8  # narration: a line every 64 px, 8 on a picture
TELOP_WIDTH = 486


@lru_cache
def face(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / name), size)


def fitted(text, name, size, width):
    """The largest size up to `size` at which text is at most `width` wide."""
    while face(name, size).getlength(text) > width:
        size -= 1
    return face(name, size)


def wrapped(text, font, width):
    lines = [""]
    for word in text.split():
        trial = f"{lines[-1]} {word}".strip()
        if font.getlength(trial) <= width:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def ink(image):
    """The letters' colour: the commonest solid one, not counting a dark edge around light letters."""
    solid = [p[:3] for p in image.getdata() if p[3] > 200]
    light = [p for p in solid if max(p) > 120]
    solid = light if len(light) > len(solid) // 10 else solid
    return max(set(solid), key=solid.count)


def draw(size, text, xy, font, colour, anchor="ls", glow=0, outline=None):
    """Text on a transparent layer. glow: soft halo in the same colour; outline: colour of a 1 px edge."""
    def flat(colour, stroke=0, blur=0):
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).text(xy, text, 255, font, anchor=anchor, stroke_width=stroke)
        out = Image.new("RGBA", size, (*colour, 0))
        out.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)) if blur else mask)
        return out

    top = flat(colour)
    if outline:
        top = Image.alpha_composite(flat(outline, stroke=1), top)
    return Image.alpha_composite(flat(colour, 1, glow), top) if glow else top


# ---- chapter title cards ----

def titles():
    """{(folder, chapter): English title}"""
    out = {}
    for folder, letters in ROUTES.items():
        for letter in letters:
            for path in sorted((ROOT / "script/rtb").glob(f"W{letter}*.json")):
                for e in json.loads(path.read_text(encoding="utf-8")):
                    if e["box"] == "title" and e["en"]:
                        out[folder, path.stem[-2:]] = e["en"]
    return out


def title_card(orig, chapter, title):
    """The number and title above the light streak; the streak and sparks below stay."""
    im = orig.copy()
    im.paste((*ink(orig), 0), (0, 0, im.width, 128))
    # baseline 83: the ink starts at row 68, the originals' highest; the game cuts off what is above
    im.alpha_composite(draw(im.size, f"Chapter {int(chapter)}", (256, 83), face(TEXT, 20), ink(orig), "ms"))
    im.alpha_composite(draw(im.size, title, (256, 118), fitted(title, BOLD, 36, 470), ink(orig), "ms"))
    return im


# ---- narration ----

def telops():
    """{(folder, chapter): English}, and the prologue under ("00", "01")."""
    out = {}
    for path in sorted(TELOPS.glob("*.tsv")):
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            name, _, en = line.split("\t")
            if en:
                out[tuple(name.split("_"))] = batches.typeset(en)
    return out


def rows_of(im):
    """How many lines the Japanese has: runs of rows with ink."""
    mask = im.getchannel("A").point(lambda a: 255 if a > 30 else 0)
    filled = [mask.crop((0, y, im.width, y + 1)).getbbox() is not None for y in range(im.height)]
    return sum(a and not b for a, b in zip(filled, [False, *filled]))


def narration(text):
    return wrapped(text, face(TEXT, 20), TELOP_WIDTH)


def narration_card(orig, lines):
    im = Image.new("RGBA", orig.size)
    for n, line in enumerate(lines):
        im.alpha_composite(draw(im.size, line, (LEFT, TOP + PITCH * n + 22), face(TEXT, 20), ink(orig),
                                outline=(0, 0, 0)))
    return im


def prologue(orig, text):
    """22 horizontal strips sliced by the game engine: keep each English line strictly inside its original band."""
    mask = orig.getchannel("A").point(lambda a: 255 if a > 10 else 0)
    bands, in_b, y0 = [], False, 0
    for y in range(orig.height):
        filled = mask.crop((0, y, orig.width, y + 1)).getbbox() is not None
        if filled and not in_b:
            y0, in_b = y, True
        elif not filled and in_b:
            bands.append((y0, y))
            in_b = False
    if in_b:
        bands.append((y0, orig.height))
    font = face(BOLD, 17)
    lines = [part for para in text.split(" / ") for part in wrapped(para, font, 496)]
    if len(lines) > len(bands):
        raise ValueError(f"prologue: {len(lines)} lines, only {len(bands)} strips in telop00.tm2")
    colour = ink(orig)
    im = Image.new("RGBA", orig.size, (*colour, 0))
    for line, (top, bot) in zip(lines, bands):
        h = bot - top
        strip = Image.new("RGBA", (orig.width, h), (*colour, 0))
        # h - 6 keeps the last two rows empty: the game stretches the last one over the gap between paragraphs
        strip.alpha_composite(draw((orig.width, h), line, (256, h - 6), font, colour, "ms"))
        im.paste(strip, (0, top))
    return im


# ---- title menu, prompts, logo ----

MENU = [  # text, cell, style
    ("Continue", (0, 34, 168, 60), "lit"), ("Load", (168, 34, 336, 60), "lit"), ("New Game", (336, 34, 512, 60), "lit"),
    ("Continue", (0, 64, 168, 92), "plain"), ("Load", (168, 64, 336, 92), "plain"), ("New Game", (336, 64, 512, 92), "plain"),
    ("Options", (0, 98, 168, 124), "lit"), ("Options", (168, 98, 336, 124), "plain"), ("New Game", (336, 98, 512, 124), "new")]


def title_menu(orig):
    im = orig.copy()
    for text, box, style in MENU:
        cell = orig.crop(box)
        w, h = cell.size
        if style == "plain":
            colour, outline = ink(cell), None
            clean = Image.new("RGBA", (w, h), (*colour, 0))
        else:
            bright = [p[:3] for p in cell.getdata() if p[3] > 240 and max(p[:3]) > 200]
            colour, outline = max(set(bright), key=bright.count), (30, 30, 30)
            clean = bar(orig, cell, style)
        clean.alpha_composite(draw((w, h), text, (7, h - 8), face(DISPLAY, 23), colour, outline=outline))
        im.paste(clean, box[:2])
    return im


def bar(orig, cell, style):
    """The highlight strip without its letters: the bare part of the one behind "Load", orange for the "new" style."""
    w, h = cell.size
    load = orig.crop((168, 34, 336, 60)).load()
    r, g, b, _ = load[128, 14] if style == "lit" else cell.getpixel((w - 40, h // 2 + 1))
    out = Image.new("RGBA", (w, h), (r, g, b, 0))
    fill = out.load()
    for x in range(w):
        for y in range(h):
            shape = load[min(max(x, 90), 167), y][3] * min(1, x / 8)  # x < 90 is under the letters
            fill[x, y] = (r, g, b, int(shape))
    return out


PROMPTS = [  # text, cell: every cell keeps its own colour; the last state of each glows
    ("Yes", (200, 0, 256, 24)), ("Yes", (200, 24, 256, 48)), ("Yes", (200, 48, 256, 72)), ("Yes", (200, 72, 256, 98)),
    ("No", (113, 113, 185, 137)), ("No", (185, 113, 256, 137)), ("No", (113, 137, 185, 161)), ("No", (185, 137, 256, 161)),
    ("Buy", (113, 161, 160, 185)), ("Sell", (165, 161, 213, 185)), ("Buy", (113, 185, 160, 209)), ("Sell", (165, 185, 213, 209)),
    ("Buy", (113, 209, 160, 233)), ("Sell", (165, 209, 213, 233)), ("Buy", (0, 222, 52, 252)), ("Sell", (52, 222, 104, 252))]
GLOWING = {3, 7, 14, 15}


def prompts(orig):
    im = orig.copy()
    for n, (text, box) in enumerate(PROMPTS):
        cell = orig.crop(box)
        colour, (w, h) = ink(cell), cell.size
        left, _, right, bottom = cell.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox()
        clean = Image.new("RGBA", (w, h), (*colour, 0))
        clean.alpha_composite(draw((w, h), text, ((left + right) // 2, bottom - 3), face(BOLD if n in GLOWING else TEXT, 19),
                                   colour, "ms", glow=2 if n in GLOWING else 0))
        im.paste(clean, box[:2])
    return im


def logo(orig):
    """The katakana between the two English words goes; the rects stop short of the big S and E."""
    im = orig.copy()
    for box in ((137, 89, 416, 107), (141, 107, 279, 112), (317, 107, 416, 112)):
        im.paste((0, 0, 0, 0), box)
    return im


def wanted(path):
    return bool(STITLE.fullmatch(path) or TELOP.fullmatch(path)
                or path in ("dmap/title/logo.tm2", "status/title_1.tm2", "status/win02.tm2"))


def redraw(files):
    """{path: English RGBA image} for the original files given; a text not translated yet is left out."""
    out, cards, texts = {}, titles(), telops()
    one = {"dmap/title/logo.tm2": logo, "status/title_1.tm2": title_menu, "status/win02.tm2": prompts}
    for path, data in files.items():
        if path in one:
            out[path] = one[path](tim2.decode(data))
        elif m := STITLE.fullmatch(path):
            if m.groups() in cards:
                out[path] = title_card(tim2.decode(data), m[2], cards[m.groups()])
        elif (m := TELOP.fullmatch(path)) and (m[1], m[2]) in texts:
            orig, text = tim2.decode(data), texts[m[1], m[2]]
            if m[3] == "telop00":
                out[path] = prologue(orig, text)
                continue
            lines = narration(text)
            room = sum(rows_of(tim2.decode(files[path[:-5] + p + ".tm2"])) for p in "ab")  # the scroll is timed for these
            if len(lines) > room:
                raise ValueError(f"{path}: {len(lines)} lines, the Japanese has {room}")
            page = lines[:PAGE] if m[3] == "terop_a" else lines[PAGE:]
            if page or m[3] == "terop_a":
                out[path] = narration_card(orig if rows_of(orig) else tim2.decode(files[path.replace("_b", "_a")]), page)
            elif rows_of(orig):  # the English is shorter: an empty second picture
                out[path] = Image.new("RGBA", orig.size, (*ink(orig), 0))
    return out


def encoded(files):
    return {path: tim2.encode(files[path], im) for path, im in redraw(files).items()}


def textures(files):
    """{path: new file}, drawn in 6 processes; the _a and _b pictures of a narration card stay together."""
    pairs = sorted({path[:-5] for path in files})
    parts = [{p: d for p, d in files.items() if p[:-5] in set(pairs[i::6])} for i in range(min(6, len(pairs)))]
    with ProcessPoolExecutor(6) as pool:
        return {path: data for part in pool.map(encoded, parts) for path, data in part.items()}


def main():
    import build
    files = {}
    for archive in ("dmap", "status"):
        files |= build.members(build.STAGE / "files/data", archive, wanted)
    out = ROOT / "work/gfx/en"
    out.mkdir(parents=True, exist_ok=True)
    try:
        new = textures({p: d for p, d in files.items() if not sys.argv[1:] or any(a in p for a in sys.argv[1:])})
    except ValueError as e:
        sys.exit(str(e))
    for path, data in new.items():
        im = tim2.decode(data)
        black = Image.new("RGBA", im.size, (0, 0, 0, 255))
        black.alpha_composite(im)
        black.convert("RGB").save(out / f"{path.replace('/', '_')[:-4]}.png")
    print(f"{len(new)} pictures in {out}")


if __name__ == "__main__":
    main()
