"""English over the movies: subtitles for the spoken lines and the staff roll, drawn by the game itself.

The pictures of a movie are never changed. movie_frame in tools/asm/hooks.asm draws each caption of a table built here
from gfx/movies.tsv (movie, start, end, speaker, jp, en; seconds of the sound) and gfx/credits.tsv (start, end, kind,
jp, en; seconds of the picture at 25 a second), and shrinks the staff roll (s02) to leave a black band below it.
    python -X utf8 tools/movies.py    list every caption with its frames, and check the table
"""
import csv
import struct
from pathlib import Path

import batches
import fit
import font
from insert import CAPTIONS, SEG_END as CAPTIONS_END

ROOT = Path(__file__).resolve().parents[1]
ROW = struct.Struct("<4H2I4f")  # movie, first and last frame, 0; colour, text; x, y, z, 1
FPS = 24.0          # pictures the player shows in a second (docs/re/movies.md)
SHEET_FPS = 25.0    # of the frames gfx/credits.tsv was timed on
WHITE, GOLD = 0x80808080, 0x80406880
WIDTH, LINE = 560, 24
SUB_BOTTOM = 408    # last subtitle line
BAND = 330          # first line under the shrunk staff roll
PAGE = 4


def rows(name):
    with (ROOT / "gfx" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def wrapped(words, room):
    lines = [""]
    for word in words:
        longer = f"{lines[-1]} {word}".strip()
        if fit.width(longer) > room:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def subtitles():
    """[(movie, first frame, last frame, y, [(text, colour)])]"""
    out = []
    for r in rows("movies.tsv"):
        words = batches.typeset(r["en"]).split(" ")
        lines = wrapped(words, WIDTH)
        if len(lines) == 2:  # even halves read better than a full line and a stub
            lines = min((wrapped(words, w) for w in range(200, WIDTH + 1, 10)),
                        key=lambda x: (len(x) != 2, max(map(fit.width, x))))
        if len(lines) > 2:
            raise ValueError(f"{r['movie']} {r['start']}: {len(lines)} lines")
        for n, line in enumerate(lines):
            out.append((r["movie"], round(float(r["start"]) * FPS), round(float(r["end"]) * FPS),
                        SUB_BOTTOM - LINE * (len(lines) - 1 - n), [(line, WHITE)]))
    return out


def credit_blocks():
    """[(first second, [line, ..])], a line being [(text, colour), ..]: what must stay on one page."""
    blocks, role, names, start = [], "", [], 0

    def close():
        nonlocal role, names
        if role and names:
            head = f"{role}: "
            lines = wrapped([f"{n}," for n in names[:-1]] + names[-1:], WIDTH - fit.width(head))
            blocks.append((start, [[(head, GOLD), (lines[0], WHITE)], *([(x, WHITE)] for x in lines[1:])]))
        elif role or names:
            blocks.append((start, [[(role, GOLD)] if role else [(", ".join(names), WHITE)]]))
        role, names = "", []

    cast = []
    for r in rows("credits.tsv"):
        en, at = batches.typeset(r["en"]), float(r["start"])
        if r["kind"] != "cast" and cast:
            blocks += cast_lines(cast)
            cast = []
        if r["kind"] == "cast":
            close()
            cast.append((at, *en.split("/")))
        elif r["kind"] == "name" or r["kind"] == "company" and role and not names:
            start = start if role or names else at
            names.append(en)
        else:
            close()
            start = at
            if r["kind"] == "role":
                role = en
            else:
                blocks.append((at, [[(en.strip("- ") if r["kind"] == "heading" else en, GOLD)]]))
    close()
    return blocks


def cast_lines(cast):
    """Character and actor pairs, as many on a line as fit, a new block when the picture changes its group."""
    out = []
    for at, who, actor in cast:
        pair = [(f"{who.strip()}: " if who.strip() else "", GOLD), (actor.strip(), WHITE)]
        if out and out[-1][0] == at:
            line = out[-1][1][-1]
            if sum(fit.width(t) for t, _ in line + pair) + 20 <= WIDTH:
                line[-1] = (line[-1][0] + "   ", WHITE)
                line += pair
            else:
                out[-1][1].append(pair)
        else:
            out.append((at, [pair]))
    return out


def credits():
    pages = []
    for at, lines in credit_blocks():
        for i in range(0, len(lines), PAGE):
            part = lines[i:i + PAGE]
            if pages and len(pages[-1][1]) + len(part) <= PAGE and at - pages[-1][0] < 9:
                pages[-1][1].extend(part)
            else:
                pages.append((max(at, pages[-1][0] + 4 if pages else 0), list(part)))
    last = max(float(r["end"]) for r in rows("credits.tsv"))
    out = []
    for (at, lines), (after, _) in zip(pages, [*pages[1:], (last, [])]):
        for n, line in enumerate(lines):
            out.append(("s02", round(at * SHEET_FPS), round(after * SHEET_FPS) - 1, BAND + LINE * n, line))
    return out


def table():
    """The bytes at CAPTIONS: rows ended by a zero movie, then the texts."""
    captions = []
    for movie, first, last, y, line in subtitles() + credits():
        x = (640 - sum(fit.width(t) for t, _ in line)) // 2
        for text, colour in line:
            if text:
                captions.append((movie, first, last, x, y, colour, text))
                x += fit.width(text)
    at = CAPTIONS + ROW.size * (len(captions) + 1)
    head, texts = bytearray(), bytearray()
    for movie, first, last, x, y, colour, text in captions:
        if "%" in text:
            raise ValueError(f"{text!r}: the text is drawn as a format string")
        head += ROW.pack(ord(movie[0]) << 8 | int(movie[1:]), first, last, 0, colour, at + len(texts), x, y, 0, 1)
        texts += font.encode(text) + b"\0"
    data = bytes(head) + bytes(ROW.size) + bytes(texts)
    if len(data) > CAPTIONS_END - CAPTIONS:
        raise ValueError(f"captions: {len(data)} bytes, room for {CAPTIONS_END - CAPTIONS}")
    return data


if __name__ == "__main__":
    for movie, first, last, y, line in subtitles() + credits():
        print(movie, first, last, y, "".join(t for t, _ in line), sep="\t")
    print(len(table()), "bytes of", CAPTIONS_END - CAPTIONS)
