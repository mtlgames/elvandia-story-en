"""Elvandia's HED directory trees and 16 KiB aligned DAT payloads."""
import struct
from typing import BinaryIO, NamedTuple

RECORD = struct.Struct("<II32sI")
ALIGN = 0x4000


class Entry(NamedTuple):
    offset: int  # first child index for directories
    size: int    # child count for directories
    path: str
    stamp: int   # zero for directories and their control records


def unpack(hed: bytes, dat_size: int) -> list[Entry]:
    """Resolve paths but keep HED order, which also determines DAT order."""
    records = [Entry(a, b, name.rstrip(b"\0").decode("cp932"), stamp)
               for a, b, name, stamp in RECORD.iter_unpack(hed)]
    visited = set()
    paths = set()

    def directory(start, count, prefix):
        end = start + count
        if not count or end > len(records) or records[end - 1].path != "--DirEnd--":
            raise ValueError(f"invalid directory extent at {start}")
        if prefix and records[start].path != "..":
            raise ValueError(f"missing parent at record {start}")
        for i in range(start, end):
            if i in visited:
                raise ValueError(f"overlapping directories at record {i}")
            visited.add(i)
            a, b, name, stamp = records[i]
            path = prefix + name
            if not name or "/" in name or "\0" in name or path in paths:
                raise ValueError(f"invalid or duplicate path {path!r}")
            paths.add(path)
            records[i] = Entry(a, b, path, stamp)
            if not stamp and name not in ("..", "--DirEnd--"):
                directory(a, b, path + "/")

    directory(0, 2, "")  # archive name followed by --DirEnd--
    if len(visited) != len(records):
        raise ValueError("unreachable HED records")
    pos = 0
    for entry in records:
        if entry.stamp:
            if entry.offset != pos:
                raise ValueError(f"{entry.path}: DAT offset {entry.offset}, expected {pos}")
            pos += entry.size + (-entry.size % ALIGN)
    if pos != dat_size:
        raise ValueError(f"DAT size {dat_size}, expected {pos}")
    return records


def pack(entries: list[Entry], source: BinaryIO, dest: BinaryIO,
         edits: dict[str, bytes] | None = None) -> bytes:
    """Stream members to a fresh DAT and return a newly encoded HED."""
    pending = dict(edits or {})
    hed = bytearray()
    for offset, size, path, stamp in entries:
        if stamp:
            original = offset
            offset = dest.tell()
            if path in pending:
                data = pending.pop(path)
                size = len(data)
                dest.write(data)
            else:
                source.seek(original)
                left = size
                while left:
                    chunk = source.read(min(left, 1024 * 1024))
                    if not chunk:
                        raise ValueError(f"short DAT reading {path}")
                    dest.write(chunk)
                    left -= len(chunk)
            dest.write(bytes(-size % ALIGN))
        name = path.rsplit("/", 1)[-1].encode("cp932")
        hed.extend(RECORD.pack(offset, size, name, stamp))
    if pending:
        raise ValueError(f"no such archive members: {sorted(pending)}")
    return bytes(hed)
