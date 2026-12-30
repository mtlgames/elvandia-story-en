"""Read-only look at the original disc: python -X utf8 tools/disc.py ls | hex PATH [OFFSET [LENGTH]] | text PATH [OFFSET [LENGTH]]

ls prints every ISO9660 file as path, LBA, size, first 16 bytes. hex and text (Shift-JIS) show part of one file."""
import struct
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1] / "rom/Elvandia Story (Japan).iso"


def files(f, lba=None, size=None, path=""):
    """[(path, lba, size)] of every file, in directory order."""
    if lba is None:
        f.seek(16 * 2048 + 156)
        root = f.read(34)
        lba, size = struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]
    f.seek(lba * 2048)
    data, i, out = f.read(size), 0, []
    while i < len(data):
        n = data[i]
        if not n:  # records never cross a sector: skip the padding
            i = (i // 2048 + 1) * 2048
            continue
        at, length = struct.unpack_from("<I", data, i + 2)[0], struct.unpack_from("<I", data, i + 10)[0]
        name = data[i + 33:i + 33 + data[i + 32]]
        if name not in (b"\0", b"\1"):
            name = path + name.decode("ascii").split(";")[0]
            out += files(f, at, length, name + "/") if data[i + 25] & 2 else [(name, at, length)]
        i += n
    return out


def read(f, path, offset=0, length=None):
    lba, size = next((a, s) for p, a, s in files(f) if p == path)
    f.seek(lba * 2048 + offset)
    return f.read(max(0, min(size - offset, size if length is None else length)))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("ls", "hex", "text") or (sys.argv[1] != "ls" and len(sys.argv) < 3):
        sys.exit(__doc__)
    with open(DISC, "rb") as disc:
        if sys.argv[1] == "ls":
            for p, a, s in files(disc):
                print(f"{p:24} {a:8} {s:10} {read(disc, p, 0, 16).hex(' ', 4)}")
        else:
            start = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
            chunk = read(disc, sys.argv[2], start, int(sys.argv[4], 0) if len(sys.argv) > 4 else 256)
            if sys.argv[1] == "text":
                print(chunk.decode("cp932", "replace"))
            else:
                for i in range(0, len(chunk), 16):
                    row = chunk[i:i + 16]
                    print(f"{start + i:08x}  {row.hex(' ', 4):36} {''.join(chr(c) if 32 <= c < 127 else '.' for c in row)}")
