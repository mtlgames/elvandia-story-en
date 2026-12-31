"""Marker text: every string shows which entry it is, filled to the width its box has room for.

Executable strings show their number in script/elf.json in base 36 (three characters fit a two-kanji label), dialogue
its own id, nameplates N<number>. `python -X utf8 tools/marker.py 0K3 ...` looks codes up."""
import json
import re
import sys
import unicodedata
from functools import lru_cache

import extract
import fit
import font

WORDS = "the quick brown fox jumps over a lazy dog while Wizards mix five jugs of Quartz ".split()
TOKEN = re.compile(r"@ [0-9a-z]|%[-+ #0-9.]*[a-zA-Z%]")
LINES = {"msg": 3}  # stress: always the full box; other boxes keep the Japanese line count


def base36(n):
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return digits[n // 1296] + digits[n // 36 % 36] + digits[n % 36]


@lru_cache
def numbers():
    entries = json.loads((extract.SCRIPT / "elf.json").read_text(encoding="utf-8"))
    return {e["id"]: n for n, e in enumerate(entries)}


def code(entry):
    if entry["box"] == "name":
        return "N" + entry["id"][5:]
    return base36(numbers()[entry["id"]]) if entry["id"].startswith("elf.") else f"[{entry['id']}]"


def fill(start, pixels, room, group):
    """start plus as many words as fit pixels and room bytes."""
    line, n = start, 0
    while True:
        longer = line + " " + WORDS[n % len(WORDS)]
        if fit.width(longer, group) > pixels or len(font.encode(longer)) > room:
            return line
        line, n = longer, n + 1


def text(entry):
    jp, box = entry["jp"], entry["box"]
    if len(jp) == 1 and unicodedata.normalize("NFKC", jp).isascii():
        return unicodedata.normalize("NFKC", jp)  # a digit or rank letter the code copies by size
    lines = jp.split("\\n")
    count = LINES.get(box, len(lines))
    group = fit.of(entry)[0].group
    # `pad` and the unused tutorial line have no pointer, so they can't move
    fixed = box == "pad" or entry["id"] == "elf.4467d8"
    room = 250 // count if box in LINES else entry["room"] - 1 if fixed else fit.BYTES.get(group, 999)
    out = []
    for i in range(count):
        line = lines[i] if i < len(lines) else ""
        body = line.strip(" 　")
        if not body and i < len(lines) and box not in LINES:
            out.append(line)
            continue
        lead, tail = line[:len(line) - len(line.lstrip(" 　"))], line[len(line.rstrip(" 　")):]
        start = " ".join(([code(entry)] if i == 0 else [f"{i + 1}:"]) + TOKEN.findall(body))
        pixels = fit.limits(entry)[0] if group != "-" else font.width(body.encode("cp932"), fit.advances())
        out.append(lead + fill(start, pixels - 10 * len((lead + tail).encode("cp932")), room, group) + tail)
    return "\\n".join(out)


if __name__ == "__main__":
    known = json.loads((extract.SCRIPT / "elf.json").read_text(encoding="utf-8"))
    for arg in sys.argv[1:]:
        e = known[int(arg, 36)]
        print(arg, e["id"], e["box"], e["jp"], sep="\t")
