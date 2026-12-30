"""Run the Elvandia Story String Viewer from a cold boot and build a zoomed dialogue contact sheet.

Usage:
    python -X utf8 tools/debug/strview.py --out work/qa/strview [--rom ISO] [--tsv STRINGS.tsv]
                                          [--rtb fk0100.rtb --start 0 --count 10]
"""
import argparse
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import disc  # noqa: E402


def extract_rtb_strings(iso_path: Path, rtb_name: str) -> list[bytes]:
    """Read raw op_load_string (0x33) Shift-JIS literals from a Ratonga .rtb inside DATA/DMAP.DAT."""
    with open(iso_path, "rb") as f:
        hed = disc.read(f, "DATA/DMAP.HED")
        target = None
        for i in range(0, len(hed), 44):
            off, sz, name_b, ts = struct.unpack_from("<II32sI", hed, i)
            name = name_b.split(b"\0", 1)[0].decode("cp932", "replace")
            if ts and name.lower() == rtb_name.lower():
                target = (off, sz)
                break
        if not target:
            sys.exit(f"{rtb_name} not found in DATA/DMAP.HED")
        data = disc.read(f, "DATA/DMAP.DAT", target[0], target[1])

    # Minimal sequential Ratonga parser (matches docs/re/text.md)
    pos = 0
    def u8():
        nonlocal pos
        v = data[pos]; pos += 1; return v
    def u16():
        nonlocal pos
        v = struct.unpack_from("<H", data, pos)[0]; pos += 2; return v
    def u32():
        nonlocal pos
        v = struct.unpack_from("<I", data, pos)[0]; pos += 4; return v
    def varint():
        b = u8()
        if b == 0xFF: return u32()
        if b == 0xFE: return u16()
        return b

    # 1. Symbols
    for _ in range(varint()):
        pos += 4; n = u8(); pos += n
    # 2. Source files
    for _ in range(varint()):
        n = u8(); pos += n
    # 3. Class map & defs
    for _ in range(varint()):
        pos += 8
    for _ in range(varint()):
        varint(); pos += 4

    lits = []
    def read_code_block():
        nonlocal pos
        for _ in range(varint()):
            pos += 5
        for _ in range(4):
            varint()
        while True:
            op = u8()
            if op == 0:
                break
            pos += 4  # u32 meta
            if op == 0x33:  # op_load_string
                ln = u8()
                s = data[pos : pos + ln]; pos += ln
                lits.append(s)
            elif op in (0x31, 0x32, 0x2A, 0x6B, 0x6C, 0x6D):
                pos += 4
            elif op in (0x2C, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3D, 0x3E, 0x3F):
                pos += 8
            elif op == 0x67:
                varint()
            elif op in (0x29, 0x68, 0x69, 0x6A):
                pos += 8; varint()

    # 4. Globals
    for _ in range(varint()):
        pos += 4
        if varint() != 0:
            pos += 4
            read_code_block()
    # 5. Entry
    pos += 4
    read_code_block()
    # Keep Japanese dialogue-like literals (skip short ASCII identifiers)
    return [s for s in lits if any(b >= 0x81 for b in s)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Elvandia Story (Japan).iso")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tsv", help="Existing TSV file (id<TAB>speaker<TAB>body)")
    ap.add_argument("--rtb", help="Extract JP strings from a .rtb file on disc (e.g. fk0100.rtb)")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, default=8)
    ap.add_argument("--frames", type=int, default=4000)
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tsv_path = a.tsv
    if a.rtb:
        lits = extract_rtb_strings(Path(a.rom), a.rtb)[a.start : a.start + a.count]
        tsv_path = str((out / "strings.tsv").resolve())
        with open(tsv_path, "wb") as f:
            for i, raw in enumerate(lits, a.start):
                esc = raw.replace(b"\n", b"\\n").replace(b"\t", b"\\t")
                f.write(f"{a.rtb}_{i:04d}\t\t".encode("ascii") + esc + b"\n")

    cmd = [
        sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", a.rom,
        "--out", str(out),
        "--script", "tools/debug/strview.lua",
        "--frames", str(a.frames),
        "--timeout", str(a.timeout),
        "--smoke",
    ]
    if tsv_path:
        p = Path(tsv_path).resolve().as_posix()
        cmd += ["--var", f"STRFILE='{p}'"]
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    if rc == 0:
        # Build zoomed dialogue-box contact sheet
        shots = sorted(out.glob("str_*.png"))
        if shots:
            subprocess.run(
                [sys.executable, "-X", "utf8", "tools/skill.py", "sheet.py",
                 *[str(s) for s in shots], "--out", str(out / "sheet.png"),
                 "--crop", "0,320,640,128", "--zoom", "2", "--cols", "2"],
                cwd=ROOT, check=False,
            )
    return rc


if __name__ == "__main__":
    sys.exit(main())
