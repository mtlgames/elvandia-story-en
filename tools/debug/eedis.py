"""Compact disassembly of SLPM_665.85 with the R5900 multiplies decoded, calls to known text functions named, and
$gp/lui addresses resolved to strings:
    python -X utf8 tools/debug/eedis.py 0x201538 0x2019f0 [...more start end pairs]
    python -X utf8 tools/debug/eedis.py --calls 0x201EF0 [...]     every jal/j to each address, with its function start
    python -X utf8 tools/debug/eedis.py --func 0x15D120 [...]      the whole function around each address
    python -X utf8 tools/debug/eedis.py --gp 0x472B4C              every $gp load/store of an address
"""
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import elftext  # noqa: E402

ELF = (ROOT / "work/re/SLPM_665.85").read_bytes()
NAMES = {0x200B48: "glyph_lookup", 0x201538: "draw_str", 0x201EF0: "str_width", 0x201F78: "chr_width",
         0x200F50: "draw_fmt", 0x2011D0: "draw_fmt2", 0x201A68: "draw_styled", 0x2B9208: "vsprintf",
         0x2B3A40: "strlen", 0x201FA0: "fmt_width", 0x201FF0: "fmt_width_prop", 0x201B08: "glyphs_of"}
REG = ("zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra").split()
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 | capstone.CS_MODE_LITTLE_ENDIAN)


def text_at(va):
    if not elftext.DATA[0] <= va < elftext.DATA[1]:
        return ""
    raw = ELF[va - elftext.BASE:va - elftext.BASE + 60].split(b"\0")[0]
    s = raw.decode("cp932", "replace")
    return f' "{s}"' if len(s) > 1 and "\ufffd" not in s[:4] and s.replace("\n", "").isprintable() else ""


def lines(lo, hi):
    upper = {}
    for va in range(lo, hi, 4):
        w = elftext.word(ELF, va)
        op, rs, rt, rd, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        note = ""
        if op == 0 and w & 0x7FF == 0x18 and rd:
            s = f"mult {REG[rd]}, {REG[rs]}, {REG[rt]}"
        elif op == 0x1E or op == 0x1F:
            s = f"{'lq' if op == 0x1E else 'sq'} {REG[rt]}, {simm:#x}({REG[rs]})"
        elif i := next(md.disasm(struct.pack("<I", w), va), None):
            s = f"{i.mnemonic} {i.op_str}".replace("$", "")
        else:
            s = f".word {w:#010x}"
        if op in (2, 3):
            note = NAMES.get((w & 0x3FFFFFF) << 2, "")
        elif op == 0x0F:
            upper[rt] = imm << 16
        elif op in (0x09, 0x0D) or op >= 0x20:
            base = elftext.GP if rs == 28 else upper.get(rs)
            if base is not None:
                at = base + simm
                note = f"= {at:#x}{text_at(at) if op == 9 else ''}"
            if op < 0x20 or op < 0x28:
                upper.pop(rt, None)
        yield f"{va:06x} {s}" + (f"    ; {note}" if note else "")


def bounds(va):
    lo = va
    while elftext.word(ELF, lo) >> 16 != 0x27BD or not elftext.word(ELF, lo) & 0x8000:
        lo -= 4
    hi = lo + 4
    while elftext.word(ELF, hi) >> 16 != 0x27BD or not elftext.word(ELF, hi) & 0x8000:
        hi += 4
    return lo, hi  # up to the next prologue: a function can return in its middle, leaf functions come along


def main(argv):
    mode = argv.pop(0) if argv[0].startswith("--") else ""
    at = [int(a, 16) for a in argv]
    if mode == "--calls":
        for target in at:
            for va in range(*elftext.TEXT, 4):
                w = elftext.word(ELF, va)
                if w >> 26 in (2, 3) and (w & 0x3FFFFFF) << 2 == target:
                    print(f"{target:06x} <- {va:06x} in {bounds(va)[0]:06x}")
    elif mode == "--gp":
        for target in at:
            for va in range(*elftext.TEXT, 4):
                w = elftext.word(ELF, va)
                if w >> 21 & 31 == 28 and w >> 26 >= 9 and elftext.GP + ((w & 0xFFFF) ^ 0x8000) - 0x8000 == target:
                    print(next(lines(va, va + 4)), f"in {bounds(va)[0]:06x}")
    else:
        for lo, hi in [bounds(a) for a in at] if mode == "--func" else zip(at[::2], at[1::2]):
            print("\n".join(lines(lo, hi)), end="\n\n")


if __name__ == "__main__":
    main(sys.argv[1:])
