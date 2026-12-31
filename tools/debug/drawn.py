"""Where each executable string was drawn, from the DRAW lines of marker-build runs (tools/debug/drawlog.lua).

    python -X utf8 tools/debug/drawn.py work/qa/m3/*/log.txt [--missing]
One line per string: marker code, id, then x,y>next (the x of the next thing drawn on that row, or 640) and the run.
--missing lists the strings no run has drawn yet.
"""
import argparse
import glob
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import marker  # noqa: E402

ENTRIES = json.loads((ROOT / "script/elf.json").read_text(encoding="utf-8"))
CODES = {marker.base36(n): e for n, e in enumerate(ENTRIES)}
CODE = re.compile(r"(?<![0-9A-Z])([01][0-9A-Z]{2})(?![0-9A-Za-z])")


def frames(path):
    """{frame: [(x, y, text)]} of one log."""
    out = defaultdict(list)
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"DRAW (\d+) (-?[\d.]+) (-?[\d.]+) ([\d.]+) (.*)", line.rstrip("\n"))
        if m:
            out[int(m[1])].append((float(m[2]), float(m[3]), m[5]))
    return out


def places(paths):
    """{code: Counter[(x, y, next x, run)]}; positions seen in one sample only are boxes still sliding in."""
    seen = defaultdict(Counter)
    for path in paths:
        run = Path(path).parent.name
        for draws in frames(path).values():
            for x, y, text in draws:
                right = min((a for a, b, _ in draws if abs(b - y) < 8 and a > x + 4), default=640)
                for code in CODE.findall(text):
                    if code in CODES:
                        seen[code][round(x), round(y), round(right), run] += 1
    return seen


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("logs", nargs="+")
    p.add_argument("--missing", action="store_true")
    a = p.parse_args()
    seen = places([f for pattern in a.logs for f in glob.glob(pattern)])
    for code, e in CODES.items():
        if a.missing:
            if code not in seen:
                print(code, e["id"], e["box"], e["jp"][:40])
        elif code in seen:
            best = [f"{x},{y}>{r} {run} x{n}" for (x, y, r, run), n in seen[code].most_common(3)]
            print(code, e["id"], e["jp"][:12], " | ".join(best))
    print(f"{len(seen)} of {len(CODES)} strings drawn", file=sys.stderr)
