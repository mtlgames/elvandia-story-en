"""Ratonga bytecode (.rtb): walk a whole script and rebuild it with new string literals (docs/re/text.md).

Jumps count instructions, not bytes, so a literal can change length (0..255 bytes) with no other fixup."""
import struct
from typing import NamedTuple

WORD = {0x2A, 0x31, 0x32, 0x6B, 0x6C, 0x6D}
PAIR = {0x2C, *range(0x34, 0x3C), 0x3D, 0x3E, 0x3F}
CALL = {0x29, 0x68, 0x69, 0x6A}  # u32 + u32 + argc
CALLV = 0x67  # argc only
STRING = 0x33


class Op(NamedTuple):
    block: int   # code block number, file order
    code: int
    at: int      # file offset of the payload (after meta)
    args: tuple  # STRING: (bytes,); CALL: (u32, u32, argc); CALLV: (argc,); WORD/PAIR: u32s


class Reader:
    def __init__(self, data):
        self.d, self.p = data, 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError(f"truncated at {self.p:#x}")
        self.p += n
        return self.d[self.p - n:self.p]

    def u8(self):
        return self.take(1)[0]

    def u32(self):
        return struct.unpack("<I", self.take(4))[0]

    def varint(self):
        b = self.u8()
        if b == 0xFF:
            return self.u32()
        if b == 0xFE:
            return struct.unpack("<H", self.take(2))[0]
        return b


def parse(data):
    """({hash: symbol name}, [Op]) of the whole file; ValueError unless it ends exactly at EOF."""
    r, symbols, ops, blocks = Reader(data), {}, [], [0]

    def block():
        number = blocks[0]
        blocks[0] += 1
        for _ in range(r.varint()):
            r.take(5)
        for _ in range(4):
            r.varint()
        while code := r.u8():
            if not 0x29 <= code <= 0x6F:
                raise ValueError(f"unknown opcode {code:#x} at {r.p - 1:#x}")
            r.u32()  # meta: flags + debug line
            at, args = r.p, ()
            if code == STRING:
                args = (bytes(r.take(r.u8())),)
            elif code in WORD:
                args = (r.u32(),)
            elif code in PAIR:
                args = (r.u32(), r.u32())
            elif code in CALL:
                args = (r.u32(), r.u32(), r.varint())
            elif code == CALLV:
                args = (r.varint(),)
            ops.append(Op(number, code, at, args))

    for _ in range(r.varint()):
        key = r.u32()
        symbols[key] = r.take(r.u8()).decode("cp932")
    for _ in range(r.varint()):
        r.take(r.u8())
    for _ in range(r.varint()):
        r.take(8)
    for _ in range(r.varint()):
        r.varint()
        r.u32()
    for _ in range(r.varint()):
        r.u32()
        if r.varint():
            r.u32()
            block()
    r.u32()
    block()
    r.u32()
    if r.p != len(data):
        raise ValueError(f"{len(data) - r.p} bytes left after the script")
    return symbols, ops


def strings(ops):
    return [op for op in ops if op.code == STRING]


def rebuild(data, edits):
    """data with literal number i (file order) replaced by edits[i]."""
    ops = strings(parse(data)[1])
    if bad := [i for i in edits if not 0 <= i < len(ops)]:
        raise ValueError(f"no such literals: {bad}")
    out, last = bytearray(), 0
    for i in sorted(edits):
        new, op = edits[i], ops[i]
        if len(new) > 255:
            raise ValueError(f"literal {i}: {len(new)} bytes, the VM reads at most 255")
        out += data[last:op.at] + bytes([len(new)]) + new
        last = op.at + 1 + len(op.args[0])
    return bytes(out + data[last:])
