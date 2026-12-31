"""Where SLPM_665.85 keeps its Japanese strings, and what points at them (docs/re/elf.md, docs/re/text.md)."""
import re
import struct

BASE = 0x000FF000  # va - file offset, inside the single PT_LOAD
GP = 0x004754F0
TEXT = (0x00100000, 0x0032FE08)
DATA = (0x00348E00, 0x004745D0)  # .data .. .sdata

# (group, start, end) of the player-visible string pools
RANGES = [
    ("pad", 0x0037A9C0, 0x0037AA50),
    ("help", 0x0037B720, 0x0037B880),
    ("battle", 0x00384AA0, 0x00384AC0),
    ("battle", 0x003893E0, 0x003893FE),
    ("terrain", 0x0043B128, 0x0043B190),
    ("message", 0x0043BA78, 0x0043C450),
    ("menu", 0x0043CE08, 0x004440B1),
    ("tutorial", 0x004467D8, 0x00448633),
    ("codex", 0x00448B18, 0x00449CB5),
    ("menu", 0x00449DB8, 0x00449DC8),
    ("compare", 0x004444D0, 0x004444E0),
    ("compare", 0x0044A258, 0x0044A342),
    ("memcard", 0x00459CA0, 0x0045AF5A),
    ("short", 0x0046E118, 0x0046E434),
    ("short", 0x0046EB30, 0x0046FAF0),
    ("short", 0x0046FC26, 0x0046FC30),
    ("short", 0x0046FD3F, 0x0046FD48),
    ("digit", 0x004702C8, 0x00470328),
    ("short", 0x00470900, 0x00470DFC),
    ("digit", 0x0047155F, 0x004715C0),
    ("short", 0x00471788, 0x00471B50),
    ("short", 0x00473048, 0x00473050),
    ("short", 0x004738D8, 0x004738E0),
    ("short", 0x00473AB0, 0x00473AD0),
    ("short", 0x00473B20, 0x00473B28),
]
# Japanese only developers see: viewer help, debug editors, printf logs (never translated)
DEBUG = [
    (0x004352C0, 0x00438004),
    (0x0043C498, 0x0043C4D0),
    (0x0043CB78, 0x0043CD20),
    (0x0044A3A8, 0x0044AE42),
    (0x00454310, 0x00454338),
    (0x00454A50, 0x0045BC00),
    (0x00474020, 0x00474028),
    (0x00471BB8, 0x00471BC0),
    (0x00472820, 0x00472824),
    (0x003AA6F0, 0x003AA708),  # name of the default particle effect
]
NOT_TEXT = [(0x004743D8, 0x004743E0), (0x0046E000, 0x0046E008)]  # numbers that happen to read as kanji
# half-width kana and private-use characters only come from reading binary data as CP932
JUNK = re.compile("[｡-ﾟ\ue000-\uf8ff]")


def decode(raw):
    """The string if raw reads as game text with at least one non-ASCII character, else None."""
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    if JUNK.search(s) or not all(c in "\n　" or c.isprintable() for c in s):
        return None
    return s if any(ord(c) >= 0x370 for c in s) else None


def word(elf, va):
    return struct.unpack_from("<I", elf, va - BASE)[0]


def in_number(elf, va, raw):
    """One or two characters that are really the middle of a pointer or float table."""
    return len(raw) <= 3 and word(elf, va & ~3) >= 0x00100000


def strings(elf, lo, hi):
    """(va, bytes) of each NUL-terminated CP932 game string starting in lo..hi."""
    at = lo - BASE
    while at < hi - BASE:
        end = elf.index(b"\0", at)
        raw, va = elf[at:end], at + BASE
        # the top byte of a float such as 0x43000000 reads as an ASCII letter glued to the next string
        if va % 4 == 3 and len(raw) > 1 and not any(elf[at - 3:at]):
            raw, va = raw[1:], va + 1
        elif raw and not decode(raw):  # a float whose two or three top bytes aren't zero, then an aligned string
            skip = -va % 4
            if skip and (text := decode(raw[skip:])) and not any(c.isascii() for c in text):
                raw, va = raw[skip:], va + skip
        if raw and not in_number(elf, va, raw) and decode(raw):
            yield va, raw
        at = end + 1


def extract(elf):
    """[(group, va, bytes, room)]: room is the bytes the string may use in place (up to the next one, NUL included)."""
    out = []
    for group, lo, hi in RANGES:
        for va, raw in strings(elf, lo, hi):
            end = va - BASE + len(raw)
            while end < len(elf) and not elf[end] and (end + BASE) % 8:
                end += 1
            out.append((group, va, raw, max(end - (va - BASE), len(raw) + 1)))
    return out


def xrefs(elf):
    """{address: [va of the referring word or instruction]}: pointer words in the data sections, and lui+addiu/ori
    pairs and $gp offsets in .text."""
    refs = {}

    def add(target, at):
        if DATA[0] <= target < DATA[1]:
            refs.setdefault(target, []).append(at)

    for va in range(DATA[0], DATA[1], 4):
        add(word(elf, va), va)
    upper = {}  # register -> value of its last lui
    whole = set()  # registers already completed in place: only another branch's own `addiu r, r` still pairs with the lui
    for va in range(*TEXT, 4):
        w = word(elf, va)
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        if op == 0x0F:
            upper[rt] = imm << 16
            whole.discard(rt)
        elif op in (0x09, 0x0D, 0x19):  # addiu, ori, daddiu
            if rs == 28 and op != 0x0D:
                add(GP + simm, va)
            elif rs in upper and (rt == rs or rs not in whole):
                add(upper[rs] | imm if op == 0x0D else upper[rs] + simm, va)
            if rt != rs:
                upper.pop(rt, None)
            else:
                whole.add(rt)
        elif 0x20 <= op <= 0x27 or op in (0x08, 0x0A, 0x0B, 0x0C, 0x37):  # other writers of rt
            upper.pop(rt, None)
        elif w == 0x03E00008:  # jr $ra: the next function starts after its delay slot
            upper.clear()
    return refs
