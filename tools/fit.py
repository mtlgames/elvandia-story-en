"""Width gate: every string belongs to a box measured in the game, and every English line fits it.

    python -X utf8 tools/fit.py            lint script/ against docs/boxes.tsv, then run the skill's boxes.py; exit 1 on a problem
    python -X utf8 tools/fit.py 0K3 ...    the boxes and the width of these strings (marker code or id)
docs/boxes.tsv says which strings each box takes, how wide it is and which shot proves it.
"""
import json
import re
import subprocess
import sys
from collections import namedtuple
from functools import lru_cache

import extract
import font
from skill import SKILL

ROOT = extract.SCRIPT.parent
BOXES = ROOT / "docs/boxes.tsv"
TEXT = ROOT / "work/fit/text.tsv"
Box = namedtuple("Box", "group px lines shot strings")
ICON = 30  # "@ n"
NAME = 150  # %s: a name or an item, at its widest
BYTES = {"title": 31, "clear": 32}  # most bytes in one line: the game copies these into 32-byte fields
RANK = {"itemstat": 12, "compare": 12}  # %s is one rank letter there
NARROWEST = 17 # /32: the least a label may be squeezed to


@lru_cache
def advances():
    return font.build(bytes(32768), bytes(248))[1]


@lru_cache
def boxes():
    rows = [line.split("\t") for line in BOXES.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"][1:]
    return [Box(g, int(px), int(lines), shot, strings.split()) for g, _, px, shot, _, lines, strings in rows]


def holds(spec, entry):
    if spec.startswith("box="):
        return not entry["id"].startswith("elf.") and entry["box"] == spec[4:]
    if not entry["id"].startswith("elf."):
        return False
    spec, _, kind = spec.partition("/")
    first, last = (int(a, 16) for a in spec.split("-"))
    return first <= int(entry["id"][4:], 16) <= last and (not kind or (kind == "n") == ("\\n" in entry["jp"]))


def of(entry):
    """The boxes a string is drawn in; [] when it has none yet."""
    return [b for b in boxes() if any(holds(s, entry) for s in b.strings)]


def limits(entry):
    """(px per line, lines) a string has to keep to: the smallest of its boxes."""
    found = of(entry)
    jp_lines = entry["jp"].count("\\n") + 1
    return min(b.px for b in found), min(b.lines or jp_lines for b in found)


def width(line, group=""):
    """Pixels of one line, a variable at its widest."""
    line, icons = re.subn(r"@ [0-9a-z]", "", line)
    line, names = re.subn(r"%-?s", "", line)
    line = re.sub(r"%-?(\d*)s", lambda m: "0" * int(m[1]), line)
    digits = 2 if group in RANK else 3  # a bare %d is a weapon's range there
    line = re.sub(r"%-?0?(\d*)d", lambda m: "0" * int(m[1] or digits), line).replace("%%", "%")
    return font.width(font.encode(line), advances()) + icons * ICON + names * RANK.get(group, NAME)


def squeezed(entry):
    """The English as the build writes it: a one-line label of the executable that is wider than its box is drawn
    narrower (squeeze_ctl in tools/asm/hooks.asm), down to NARROWEST. Left-aligned Yes/No choices are padded to the
    middle of the original Japanese highlight slot (60 px for 3-char, 40 px for 2-char)."""
    en = entry["en"]
    if not entry["id"].startswith("elf.") or not en or re.search(r"[%@]|\\n", en) or not of(entry):
        return en
    group = of(entry)[0].group
    if group == "yesno":
        slot = 60 if len(entry["jp"]) >= 3 else 40
        pad = max(0, (slot - width(en)) // 2)
        return "\x7f" * (pad // 10) + "\x7e" * (pad % 10) + en
    px, wide = limits(entry)[0], width(en)
    scale = px * 32 // wide if wide > px and group != "-" else 32
    return f"{chr(scale - 1)}{en}\x1f" if NARROWEST <= scale < 32 else en


def entries():
    for path in [extract.SCRIPT / "elf.json", extract.SCRIPT / "names.json", *sorted((extract.SCRIPT / "rtb").glob("*.json"))]:
        yield from json.loads(path.read_text(encoding="utf-8"))


def problems(items):
    for e in items:
        if not of(e):
            yield f"{e['id']}: no box in docs/boxes.tsv takes it: {e['jp'][:30]}"
            continue
        if not e["en"] or of(e)[0].group == "-":
            continue
        px, count = limits(e)
        lines = squeezed(e).split("\\n")
        if len(lines) > count:
            yield f"{e['id']}: {len(lines)} lines, the {of(e)[0].group} box takes {count}"
        for line in lines:
            wide = width(line.rstrip(" "), of(e)[0].group)  # a trailing blank only spaces what follows
            if wide > px:
                yield f"{e['id']}: {wide} px, the {of(e)[0].group} box takes {px}: {line}"
            if len(font.encode(line)) > BYTES.get(of(e)[0].group, 999):
                yield f"{e['id']}: over {BYTES[of(e)[0].group]} bytes: {line}"


def main():
    import marker
    items = list(entries())
    if sys.argv[1:]:
        for e in items:
            if e["id"] in sys.argv or e["id"].startswith("elf.") and marker.code(e) in sys.argv:
                print(e["id"], [b.group for b in of(e)], limits(e), e["jp"], e["en"], sep="\t")
        return 0
    bad = list(problems(items))
    print(*bad, sep="\n", end="\n" if bad else "")
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    TEXT.write_text("".join(f"{e['id']}{f'#{n}' if n else ''}\t{b.group}\t{e['jp']}\t{e['en']}\n"
                            for e in items for n, b in enumerate(of(e)) if b.group != "-"), encoding="utf-8", newline="\n")
    gate = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/boxes.py", str(TEXT), str(BOXES), "--root", str(ROOT)])
    return 1 if bad else gate.returncode


if __name__ == "__main__":
    sys.exit(main())
