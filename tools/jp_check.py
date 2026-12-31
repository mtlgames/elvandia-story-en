"""Run jp_left.py against the built disc's SLPM_665.85 using the live ELF string slots and docs/jp_known.txt.

    python -X utf8 tools/jp_check.py [build/elvandia_en.iso]
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import disc
import elftext
import extract
import insert

ROOT = Path(__file__).resolve().parents[1]
KNOWN = ROOT / "docs/jp_known.txt"
EXE = "SLPM_665.85"


def va_to_off(va):
    return va - elftext.BASE if va < insert.SEG else va - insert.SEG + insert.SEG_OFF


def main(image=None):
    iso = Path(image) if image else ROOT / "build/elvandia_en.iso"
    with open(iso, "rb") as f:
        elf = disc.read(f, EXE)
    where = dict(line.split("\t") for line in (iso.parent / "strings.tsv").read_text(encoding="utf-8").splitlines())
    entries = json.loads((extract.SCRIPT / "elf.json").read_text(encoding="utf-8"))
    slots = []
    for e in entries:
        home = int(e["id"][4:], 16)
        va = int(where[e["id"]], 16) if e["id"] in where else home
        slots.append(f"{home - elftext.BASE:X} {va_to_off(va):X}\n")
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        elf_path = Path(tmp) / EXE
        slots_path = Path(tmp) / "slots.txt"
        elf_path.write_bytes(elf)
        slots_path.write_text("".join(slots), encoding="utf-8", newline="\n")
        r = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "jp_left.py",
             str(elf_path), "--sjis", "--kanji-runs", "--min", "2",
             "--slots", str(slots_path), "--known", str(KNOWN)],
            cwd=ROOT, stdin=subprocess.DEVNULL,
        )
        return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
