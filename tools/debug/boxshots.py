"""Pick a shot for every box in docs/boxes.tsv from marker-build tours logged with drawlog.lua.

    python -X utf8 tools/debug/boxshots.py work/qa/m4 [--sheet DIR]
Writes work/qa/shots/box_<group>.png and, with --sheet, contact sheets where a red bar marks the box's limit under its text.
Boxes no tour shows are printed; exit 1 if there are any.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))
import drawn  # noqa: E402
import fit  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("tours")
p.add_argument("--sheet")
a = p.parse_args()

other = {e["id"]: e for e in fit.entries() if not e["id"].startswith("elf.")}
best = {}  # group: (score, shot, x, y, text)
for log in sorted(Path(a.tours).glob("*/log.txt")):
    frames = drawn.frames(log)
    for shot in sorted(log.parent.glob("f[0-9]*.png")):
        n = int(shot.stem[1:])
        near = [f for f in frames if n - 20 <= f <= n]
        if not near:
            continue
        for x, y, text in frames[max(near)]:
            found = [drawn.CODES[c] for c in drawn.CODE.findall(text)[:1] if c in drawn.CODES]
            found += [other[i] for i in re.findall(r"\[(\w+\.\w+)\]", text) if i in other]
            found += [other[f"name.{i}"] for i in re.findall(r"^N(\d{3})", text)]
            for entry in found:
                for box in fit.of(entry):
                    inside = 0 <= x < 640 and 0 <= y < 448
                    still = sum((x, y, text) in frames[f] for f in sorted(frames)[-400:] if abs(f - n) <= 40)
                    after = next((frames[f] for f in sorted(frames) if n <= f <= n + 20), [])
                    score = (inside, (x, y, text) in after, min(still, 2), min(len(text), 60), -n)
                    if box.group not in best or score > best[box.group][0]:
                        best[box.group] = (score, shot, x, y, text)

# chosen by hand: a lone digit carries no marker code, and the rest have a clearer frame than the one picked above
for group, shot, x, y in (("digit", Path(a.tours) / "goals/final.png", 236, 248),
                          ("goals", Path(a.tours) / "goals/final.png", 288, 144),
                          ("statcol", Path(a.tours) / "stat1/f000030.png", 432, 96),
                          ("statcol2", Path(a.tours) / "stat1/f000030.png", 478, 96),
                          ("ribbon", Path(a.tours) / "opt1/f000030.png", 80, 32),
                          ("leader", Path(a.tours) / "goals/final.png", 288, 344),
                          ("weaponcol", Path(a.tours) / "stat1/f000545.png", 259, 96),
                          ("sortkey", Path(a.tours) / "stat1/f000030.png", 430, 40),
                          ("digit2", ROOT / "work/qa/strview_digit/str_fh2200_44.png", 64, 350)):
    if shot.exists():
        best[group] = (None, shot, x, y, "")

boxes = [b for b in fit.boxes() if b.group != "-"]
tiles = []
for b in boxes:
    if b.group not in best:
        print("no shot:", b.group)
        continue
    _, shot, x, y, text = best[b.group]
    out = ROOT / b.shot
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(shot, out)
    tile = Image.open(shot).convert("RGB").resize((640, 480))
    draw, top = ImageDraw.Draw(tile), y * 480 / 448 + 22
    draw.line([(x, top), (x + b.px, top)], fill=(255, 0, 0), width=2)
    draw.rectangle([0, 0, 330, 14], fill=(0, 0, 0))
    draw.text((3, 1), f"{b.group} {b.px}px  {shot.parent.name}/{shot.stem}  x={x:.0f}", fill=(255, 255, 255))
    tiles.append(tile)
if a.sheet:
    Path(a.sheet).mkdir(parents=True, exist_ok=True)
    for n in range(0, len(tiles), 6):
        sheet = Image.new("RGB", (1280, 1440))
        for i, tile in enumerate(tiles[n:n + 6]):
            sheet.paste(tile, (640 * (i % 2), 480 * (i // 2)))
        sheet.save(Path(a.sheet) / f"{n // 6:02}.png")
sys.exit(len(tiles) < len(boxes))
