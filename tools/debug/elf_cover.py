"""Run the real-engine ELF string coverage sweep for any unshown reachable strings in build/strings.tsv.

    python -X utf8 tools/debug/elf_cover.py [--jobs 3] [--chunk-size 180] [--force]

Reads work/qa/cover + build/strings.tsv + docs/text_unshown.tsv to find all unshown ELF strings
whose encoded length fits the dialogue buffer (<= 255 bytes), splits them into chunks, and runs
tools/debug/elf_cover.lua on build/elvandia_en.iso via pool.py so the PS2 engine reads and renders
every string pointer directly from EE RAM and logs TEXT <HEX> for textcover.py.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import fit  # noqa: E402
import font  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402
import textcover  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = str(Path(SCRIPTS) / "emu.py")
ISO = ROOT / "build/elvandia_en.iso"
STRINGS = ROOT / "build/strings.tsv"
COVER = ROOT / "work/qa/cover"
WAIVE = ROOT / "docs/text_unshown.tsv"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--chunk-size", type=int, default=180)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    COVER.mkdir(parents=True, exist_ok=True)
    shutil.copy2(STRINGS, COVER / "strings.tsv")

    table = textcover.load(str(STRINGS), 0xFFFFFFFF)
    waived = {r[0] for r in textcover.read_rows(str(WAIVE)) if len(r) > 1 and r[1].strip()} if WAIVE.exists() else set()
    seen = set().union(*textcover.shown(str(COVER), table, 0xFFFFFFFF).values()) if COVER.exists() else set()

    entries = {e["id"]: e for e in json.loads((ROOT / "script/elf.json").read_text(encoding="utf-8"))}
    todo = []
    skipped_long = []
    for sid, addr in table.items():
        if sid in seen or sid in waived:
            continue
        en = fit.squeezed(entries[sid]) if sid in entries else ""
        if len(font.encode(en or "")) > 250:
            skipped_long.append((sid, addr, len(font.encode(en or ""))))
        else:
            todo.append((sid, addr))

    print(f"elf_cover: {len(seen)}/{len(table)} already shown, {len(waived)} waived, {len(todo)} to sweep, {len(skipped_long)} >250B")
    if skipped_long:
        print("  >250B (must be opened in real Lab/Dictionary screen):", [(s, f"{x:X}", n) for s, x, n in skipped_long])
    if not todo:
        return 0

    chunks = [todo[i : i + a.chunk_size] for i in range(0, len(todo), a.chunk_size)]
    names = [f"elf_cov_{i:02d}" for i in range(len(chunks))]
    st = ISO.stat()

    def run_chunk(name):
        idx = int(name.rsplit("_", 1)[1])
        rows = chunks[idx]
        out_dir = COVER / name
        out_dir.mkdir(parents=True, exist_ok=True)
        addrfile = out_dir / "addrs.tsv"
        addrfile.write_text("".join(f"{sid}\t{addr:X}\n" for sid, addr in rows), encoding="utf-8", newline="\n")
        frames = 2000 + len(rows) * 42
        cmd = [
            *PY, EMU, str(ISO), "--out", str(out_dir),
            "--script", "tools/debug/elf_cover.lua",
            "--var", f"ADDRFILE='{addrfile.resolve().as_posix()}'",
            "--var", "HOLD=3",
            "--var", "SHOT_EVERY_N=60",
            "--frames", str(frames), "--timeout", "900", "--smoke",
        ]
        return pool.run_cmd(cmd, out_dir / "run_stdout.log", timeout=960)

    def key(name):
        idx = int(name.rsplit("_", 1)[1])
        h = hashlib.sha1(f"{st.st_size}:{int(st.st_mtime)}:{chunks[idx]}".encode()).hexdigest()[:16]
        return h

    res = pool.run_pool(
        names, run_chunk, workers=max(1, min(3, a.jobs)),
        key=None if a.force else key,
        marker=None if a.force else (lambda n: COVER / n / "done"),
        retries=1,
    )
    bad = [n for n, v in res.items() if v not in ("ok", "skipped")]
    for n, v in res.items():
        print(f"  {n}: {v}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
