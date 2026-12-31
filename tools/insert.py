"""Put text into SLPM_665.85 and the .rtb scripts. `text(entry)` gives each entry's new text, or None to leave it."""
import shutil
import struct
import subprocess
from pathlib import Path

import elftext
import extract
import font
import rtb

ROOT = Path(__file__).resolve().parents[1]
ASM = ROOT / "tools/asm/hooks.asm"
SEG, SEG_END, SEG_OFF = 0x00574000, 0x00594000, 0x00390000  # the same numbers as in hooks.asm
CODE_ROOM = 0x500  # of the segment, for hooks.asm
CAPTIONS = 0x0058C000  # to SEG_END: the movie captions (movies.py), the same number as in hooks.asm


def armips():
    paths = [p for p in (ROOT / "tools/armips").rglob("*") if p.name in ("armips", "armips.exe")]
    if len(paths) != 1:
        raise FileNotFoundError("expected one armips under tools/armips, install v0.11.0")
    return paths[0]


def hooked(elf, tmp):
    """The executable with a second PT_LOAD segment (file offset SEG_OFF) and hooks.asm assembled in."""
    size = SEG_END - SEG
    head = bytearray(elf)
    if head[84:116] != bytes(32) or len(elf) > SEG_OFF:
        raise ValueError("no room for a second program header or segment")
    struct.pack_into("<H", head, 44, 2)  # e_phnum
    struct.pack_into("<8I", head, 84, 1, SEG_OFF, SEG, SEG, size, size, 7, 0x1000)
    path = Path(tmp) / "hooks.elf"
    path.write_bytes(bytes(head).ljust(SEG_OFF, b"\0") + bytes(size))
    shutil.copy(ASM, tmp)
    r = subprocess.run([armips(), "-erroronwarning", ASM.name], cwd=tmp, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError(f"armips: {r.stdout}{r.stderr}")
    out = bytearray(path.read_bytes())
    if any(out[SEG_OFF + CODE_ROOM:]):
        raise ValueError("hooks.asm outgrew CODE_ROOM")
    return out


class Pool:
    """Free spans of the original string sections, for strings that code addresses with a 16-bit offset."""

    def __init__(self):
        self.spans = []

    def add(self, lo, hi):
        if self.spans and self.spans[-1][1] == lo:
            self.spans[-1][1] = hi
        else:
            self.spans.append([lo, hi])

    def take(self, size, lo, hi):
        for span in self.spans:
            at = max(span[0], (lo + 7) & ~7)
            if at + size <= min(span[1], hi):
                if at > span[0]:
                    self.spans.append([span[0], at])
                span[0] = (at + size + 7) & ~7
                return at
        raise ValueError(f"no {size} free bytes within {lo:#x}..{hi:#x}")


def blocks(entries):
    """Entries grouped by `dup`: one pointer at the head, the lines follow each other and an empty one ends them."""
    out = {}
    for e in entries:
        out.setdefault(e["dup"], []).append(e)
    return list(out.values())


def reach(elf, at, target):
    """The addresses the reference at `at` can be made to hold by changing only its low half: lo, hi."""
    w = elftext.word(elf, at)
    simm = (w & 0xFFFF ^ 0x8000) - 0x8000
    if w >> 26 == 0x0D:  # ori
        base = target & ~0xFFFF
        return base, base + 0x10000
    return target - simm - 0x8000, target - simm + 0x8000


def own_lui(elf, at):
    """The lui feeding the addiu at `at` when nothing else reads its register, else None: then both halves can change."""
    reg = elftext.word(elf, at) >> 21 & 31
    lui = next((a for a in range(at - 4, at - 64, -4) if elftext.word(elf, a) >> 16 == 0x3C00 | reg), None)
    if lui is None or elftext.word(elf, at) >> 26 != 0x09:
        return None
    for a in range(lui + 4, lui + 256, 4):
        w = elftext.word(elf, a)
        op, rs, rt, rd = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
        reads = {rs, rt} if op in (0, 4, 5, 0x14, 0x15, 0x1C) or op >= 0x28 else {rs}
        if a != at and op not in (2, 3, 0x0F) and reg in reads:
            return None
        if a >= at and reg == (rd if op == 0 else rt if op not in (2, 3, 4, 5, 0x14, 0x15) and op < 0x28 else -1):
            return lui  # overwritten, nobody else saw it
    return None


def put_strings(elf, out, entries, text):
    """Write each block in place when it fits, else move it and re-aim every reference. Returns {id: new address}."""
    refs = elftext.xrefs(elf)
    pool, moves, where = Pool(), [], {}

    def write(va, data):
        at = va - elftext.BASE if va < SEG else va - SEG + SEG_OFF
        out[at:at + len(data)] = data

    for block in blocks(entries):
        new = [text(e) for e in block]
        if all(t is None for t in new):
            continue
        old = [extract.encode(e["jp"]) for e in block]
        raw = [o if t is None else font.encode(t) for o, t in zip(old, new)]
        if len(block) > 1 and not all(raw):
            raise ValueError(f"{block[0]['id']}: an empty line would end the block early")
        vas = [int(e["id"][4:], 16) for e in block]
        va = vas[0]
        packed = all(b - a == len(o) + 1 for a, b, o in zip(vas, vas[1:], old))
        if len(block) > 1 and not packed:
            raise ValueError(f"{block[0]['id']}: lines are not packed")
        room = vas[-1] + block[-1]["room"] - va
        data = b"\0".join(raw) + b"\0" + (b"\0" if len(block) > 1 else b"")
        at = refs.get(va, [])
        code = [a for a in at if a < elftext.DATA[0]]
        if not at:  # nothing known points here: a table of fixed slots, or text no code uses
            for e, line, start in zip(block, raw, vas):
                if len(line) >= e["room"]:
                    raise ValueError(f"{e['id']}: {len(line)} bytes, its slot holds {e['room'] - 1}")
                write(start, line.ljust(e["room"], b"\0"))
                where[e["id"]] = start
        elif len(data) <= room and code:
            write(va, data.ljust(room, b"\0"))
            where.update(places(block, raw, va))
        else:
            moves.append((block, raw, data, va, at, code))
            if not code:
                write(va, bytes(room))
                pool.add(va, va + room)
    top = SEG + CODE_ROOM
    for block, raw, data, va, at, code in moves:
        luis = [own_lui(elf, a) for a in code]
        if code and None in luis:
            windows = [reach(elf, a, va) for a in code]
            new = pool.take(len(data), max(w[0] for w in windows), min(w[1] for w in windows))
            luis = []
        else:
            new, top = top, (top + len(data) + 7) & ~7
            if top > CAPTIONS:
                raise ValueError("the string segment is full")
        write(new, data)
        for a in at:
            w = elftext.word(elf, a)
            write(a, struct.pack("<I", new if a >= elftext.DATA[0] else w & 0xFFFF0000 | (w + new - va) & 0xFFFF))
        for lui in luis:
            write(lui, struct.pack("<I", elftext.word(elf, lui) & 0xFFFF0000 | new + 0x8000 >> 16))
        where.update(places(block, raw, new))
    print(f"executable: {len(where)} strings, {top - SEG - CODE_ROOM:,} bytes of the new segment used")
    return where


def places(block, raw, va):
    out = {}
    for e, r in zip(block, raw):
        out[e["id"]] = va
        va += len(r) + 1
    return out


def put_script(stem, data, entries, names, text):
    """A .rtb with its lines (entries) and nameplates ({Japanese bytes: entry}) replaced."""
    edits = {}
    lines = {int(e["id"].rsplit(".", 1)[1]): e for e in entries}
    for number, raw, call, _ in extract.literals(data):
        entry = lines.get(number) or (names[raw] if call != "print" else None)
        if entry and (new := text(entry)) is not None:
            edits[number] = font.encode(new)
            if len(edits[number]) > 255:
                raise ValueError(f"{stem}.{number}: {len(edits[number])} bytes, the VM reads at most 255")
    return rtb.rebuild(data, edits) if edits else data
