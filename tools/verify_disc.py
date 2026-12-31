"""Compare the built disc with the original: only what the translation means to change may differ, and every string and
reference must have arrived.
    python -X utf8 tools/verify_disc.py [build/elvandia_en.iso]     exit 1 and a list when anything else changed"""
import json
import struct
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import archives
import build
import disc
import elftext
import extract
import font
import gfx
import insert

ARCHIVES = {"DMAP": lambda p: p.endswith(".rtb") or bool(gfx.wanted(p)),
            "STATUS": lambda p: bool(gfx.wanted(p)),
            "SYSTEM": lambda p: p in ("system/eng.dat", "system/eng_pro.dat")}
EXE = "SLPM_665.85"


def same(orig, new, a, b, size):
    """Whether size bytes at offset a of one image equal those at b of the other."""
    with open(orig, "rb") as f, open(new, "rb") as g:
        f.seek(a)
        g.seek(b)
        while size > 0:
            n = min(size, 1 << 22)
            if f.read(n) != g.read(n):
                return False
            size -= n
    return True


def check_files(orig, new):
    """The files of the discs, and the members of the archives."""
    bad, jobs = [], []
    with open(orig, "rb") as f, open(new, "rb") as g:
        old, now = ({p: (lba * 2048, size) for p, lba, size in disc.files(x)} for x in (f, g))
        if list(old) != list(now):
            return [f"other files on the disc: {sorted(set(old) ^ set(now))}"], {}
        members = {}
        for path in old:
            name = path.rsplit("/", 1)[-1]
            stem, _, ext = name.partition(".")
            if stem in ARCHIVES and ext in ("HED", "DAT"):
                if ext == "HED":
                    dat = path[:-3] + "DAT"
                    a = archives.unpack(disc.read(f, path), old[dat][1])
                    b = archives.unpack(disc.read(g, path), now[dat][1])
                    if [(e.path, e.stamp) for e in a] != [(e.path, e.stamp) for e in b]:
                        bad.append(f"{path}: other members")
                    for x, y in zip(a, b):
                        if x.stamp and ARCHIVES[stem](x.path):
                            members[x.path] = (now[dat][0] + y.offset, y.size)
                        elif x.stamp:
                            jobs.append((x.path, old[dat][0] + x.offset, now[dat][0] + y.offset, x.size, y.size))
            elif name != EXE:
                jobs.append((path, old[path][0], now[path][0], old[path][1], now[path][1]))
    with ThreadPoolExecutor(4) as pool:
        for (path, _, _, size, size2), ok in zip(jobs, pool.map(lambda j: j[3] == j[4] and same(orig, new, *j[1:4]), jobs)):
            if not ok:
                bad.append(f"{path}: changed")
    print(f"{len(jobs)} files unchanged, {len(members)} meant to change")
    return bad, members


def check_scripts(new, members):
    """Every translated line of every event script is in place, and only strings changed."""
    bad, count = [], 0
    names = {extract.encode(e["jp"]): e["en"] for e in json.loads((extract.SCRIPT / "names.json").read_text(encoding="utf-8"))}
    with open(new, "rb") as g:
        for path, (at, size) in members.items():
            source = extract.SCRIPT / "rtb" / f"{path.rsplit('/', 1)[1][:-4]}.json"
            if not path.endswith(".rtb") or not source.exists():
                continue
            g.seek(at)
            data = g.read(size)
            built = dict(enumerate(strings(data)))
            for e in json.loads(source.read_text(encoding="utf-8")):
                if e["en"]:
                    count += 1
                    if built.get(int(e["id"].rsplit(".", 1)[1])) != font.encode(e["en"]):
                        bad.append(f"{e['id']}: not in the built script")
            left = [raw for _, raw, call, _ in extract.literals(data) if raw in names and call != "print"]
            if left:
                bad.append(f"{path}: Japanese nameplates left: {[x.decode('cp932') for x in left[:3]]}")
    print(f"{count} script lines in place")
    return bad


def strings(data):
    """The string literals of a script, numbered as extract.literals numbers them."""
    return [op.args[0] for op in extract.rtb.parse(data)[1] if op.code == extract.rtb.STRING]


def check_elf(orig, new):
    """Changed bytes of the executable lie in its string pools, their references, the hooks or the new segment; every
    string stands at the address its references now give."""
    bad = []
    with open(orig, "rb") as f, open(new, "rb") as g:
        old, now = disc.read(f, EXE), disc.read(g, EXE)
    with tempfile.TemporaryDirectory(dir=build.BUILD) as tmp:
        hooked = insert.hooked(old, tmp)
    refs = elftext.xrefs(old)
    entries = json.loads((extract.SCRIPT / "elf.json").read_text(encoding="utf-8"))
    where = dict(line.split("\t") for line in (Path(new).parent / "strings.tsv").read_text(encoding="utf-8").splitlines())
    allowed = bytearray(insert.SEG_OFF)
    for _, lo, hi in elftext.RANGES:
        allowed[lo - elftext.BASE:hi + 8 - elftext.BASE] = b"\1" * (hi + 8 - lo)
    lui = {}
    for e in entries:
        for a in refs.get(int(e["id"][4:], 16), []):
            allowed[a - elftext.BASE:a - elftext.BASE + 4] = b"\1" * 4
            if a < elftext.DATA[0] and (hi := insert.own_lui(old, a)):
                allowed[hi - elftext.BASE:hi - elftext.BASE + 4] = b"\1" * 4
                lui[a] = hi
    for i in range(insert.SEG_OFF):
        if now[i] != hooked[i] and not allowed[i]:
            bad.append(f"executable: stray change at {i + elftext.BASE:#x}")
            if len(bad) > 20:
                break
    if now[insert.SEG_OFF:insert.SEG_OFF + insert.CODE_ROOM] != hooked[insert.SEG_OFF:insert.SEG_OFF + insert.CODE_ROOM]:
        bad.append("executable: the hook code was overwritten")

    def word(data, va):
        return struct.unpack_from("<I", data, va - elftext.BASE)[0]

    count = 0
    for e in entries:
        if not e["en"]:
            continue
        va, home = int(where[e["id"]], 16), int(e["id"][4:], 16)
        at = va - elftext.BASE if va < insert.SEG else va - insert.SEG + insert.SEG_OFF
        text = font.encode(build.english(e)) + b"\0"
        count += 1
        if now[at:at + len(text)] != text:
            bad.append(f"{e['id']}: not at {va:#x}")
        for a in refs.get(home, []):
            w = word(now, a)
            if a >= elftext.DATA[0]:
                ok = w == va
            elif a in lui and w >> 26 != 0x0D:
                ok = ((word(now, lui[a]) << 16) + ((w & 0xFFFF ^ 0x8000) - 0x8000)) & 0xFFFFFFFF == va
            else:  # a shared lui or $gp: the low half moved by as much as the string
                ok = (w - word(old, a)) & 0xFFFF == (va - home) & 0xFFFF
            if not ok:
                bad.append(f"{e['id']}: the reference at {a:#x} doesn't give {va:#x}")
    print(f"{count} strings of the executable in place, with their references")
    return bad + swallowed(old, hooked)


def swallowed(old, hooked):
    """Branches of the original code into the middle of an overwritten run: they would land inside a hook."""
    lo, hi = (a - elftext.BASE for a in elftext.TEXT)
    inside, run = set(), False
    for i in range(lo, hi, 4):
        changed = old[i:i + 4] != hooked[i:i + 4]
        if changed and run:
            inside.add(i + elftext.BASE)
        run = changed
    bad = []
    for i in range(lo, hi, 4):
        w = struct.unpack_from("<I", old, i)[0]
        op, va = w >> 26, i + elftext.BASE
        if op in (2, 3):
            target = (w & 0x3FFFFFF) << 2
        elif op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op == 17 and w >> 21 & 31 == 8:
            target = va + 4 + (((w & 0xFFFF ^ 0x8000) - 0x8000) << 2)
        else:
            continue
        if target in inside and old[i:i + 4] == hooked[i:i + 4]:
            bad.append(f"{va:#x} branches into the hook at {target:#x}")
    return bad


if __name__ == "__main__":
    image = sys.argv[1] if len(sys.argv) > 1 else "build/elvandia_en.iso"
    found, changed = check_files(disc.DISC, image)
    found += check_scripts(image, changed) + check_elf(disc.DISC, image)
    print("\n".join(found[:60]) or "disc: only the intended changes")
    sys.exit(bool(found))
