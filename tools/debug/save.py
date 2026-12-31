"""Elvandia Story (SLPM-66585) PS2 Memory Card & Save File Editor.

Reads, verifies, and edits Elvandia Story saves inside an 8 MB PCSX2 PS2 Memory Card
image (.ps2, 16,384 pages x 528 bytes = 8,650,752 bytes). Always starts from a real
game-written card (e.g. work/saves/base.ps2) and updates both the game's CRC-16
checksum (SLPM_665.85 @ 0x002333D8) and the Sony PS2 Memory Card 128-byte Hamming ECC
on every modified page.

Examples:
    python -X utf8 tools/debug/save.py info work/saves/base.ps2
    python -X utf8 tools/debug/save.py verify work/saves/base.ps2
    python -X utf8 tools/debug/save.py edit work/saves/base.ps2 work/saves/test_edit.ps2 \\
        --slot 1 --chapter 10 --route S --gold 999999 --ashley-level 30 --recruit-all --fill-items
"""
import argparse
import os
import struct
import sys
from pathlib import Path

# --- PS2 Memory Card constants & Hamming ECC (verified 100% on work/saves/base.ps2) ---

MC_MAGIC = b"Sony PS2 Memory Card Format "
PAGE_DATA = 512
PAGE_SPARE = 16
PAGE_RAW = PAGE_DATA + PAGE_SPARE  # 528 bytes
SAVE_DIR = "BISLPM-66585"
SAVE_MAGIC = 0x0131F245
SAVE_FILE_SIZE = 0x82F4   # 12-byte header + 0x82E8 payload
SAVE_PAYLOAD_SIZE = 0x82E8

_PARITY = [bin(i).count("1") & 1 for i in range(256)]
_CP_TBL = [
    (_PARITY[v & 0x55] << 0)
    | (_PARITY[v & 0x33] << 1)
    | (_PARITY[v & 0x0F] << 2)
    | (_PARITY[v & 0xAA] << 4)
    | (_PARITY[v & 0xCC] << 5)
    | (_PARITY[v & 0xF0] << 6)
    for v in range(256)
]

ROUTES = {"K": 0, "S": 1, "H": 2, "Y": 3, "0": 0, "1": 1, "2": 2, "3": 3}
ROUTE_NAMES = {0: "K (Common)", 1: "S (True)", 2: "H (Shine)", 3: "Y (Dark)"}

# Offsets inside the 0x82E8-byte game save payload (EE RAM 0x0036A2E8)
OFF_PLAYTIME = 0x0000      # u32 frames (60 fps)
OFF_CLEAR_FLAGS = 0x0004   # u8 ending clear bitmask
OFF_CLEAR_COUNT = 0x0005   # u8 clear count / NG+
OFF_CHAPTER = 0x0006       # u8 chapter (1..28)
OFF_ROUTE = 0x0007         # u8 route (0=K, 1=S, 2=H, 3=Y)
OFF_GOLD = 0x0008          # u32 gold (G)
OFF_MAP_ID = 0x000C        # u32 0=World Map, -1=Clear/NG+, else mid-battle map_id
OFF_NEXT_CH = 0x0018       # u8 next chapter
OFF_NEXT_ROUTE = 0x0019    # u8 next route
OFF_DIFFICULTY = 0x001A    # u8 difficulty
OFF_SHOWN_CH = 0x0040      # u8 chapter number shown on the slot banner and the goals screen
OFF_ASHLEY_LV = 0x0041    # u8 Ashley level shown on Save/Load slot banner
OFF_RECRUIT_MASK = 0x6248  # u32[2] recruited unit bitmask
OFF_UNITS = 0x62A8         # 34 units x 0x58 bytes (index 0 = Ashley, unit_id=1)
UNIT_STRIDE = 0x58
UNIT_COUNT = 34
OFF_ITEM_BOX = 0x7850      # 250 slots x 3 bytes (category, item_id, uses/durability)
ITEM_BOX_SLOTS = 250


def ecc_128(chunk: bytes) -> bytes:
    """Compute Sony PS2 3-byte Hamming ECC for a 128-byte chunk."""
    cp = lp0 = lp1 = 0
    for i, v in enumerate(chunk):
        cp ^= _CP_TBL[v]
        if _PARITY[v]:
            lp0 ^= (~i) & 0x7F
            lp1 ^= i
    return bytes((cp ^ 0x77, lp0 ^ 0x7F, lp1 ^ 0x7F))


def page_spare(data512: bytes) -> bytes:
    """Compute the 16-byte spare area (4 x 3-byte ECC + 4 zero bytes) for a 512-byte page."""
    return b"".join(ecc_128(data512[i * 128 : (i + 1) * 128]) for i in range(4)) + b"\x00\x00\x00\x00"


def game_crc16(buf: bytes) -> int:
    """Compute Elvandia Story save checksum (SLPM_665.85 @ 0x002333D8): ~CRC-16/X-25 over buf[4:]."""
    crc = 0xFFFF
    for b in buf[4:]:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if (crc & 1) else (crc >> 1)
    return (~crc) & 0xFFFFFFFF


class PS2MemCard:
    """Minimal read/write handler for 8 MB Sony PS2 Memory Card (.ps2) images."""

    def __init__(self, data: bytearray):
        self.buf = bytearray(data)
        if not self.buf.startswith(MC_MAGIC):
            raise ValueError("Not a formatted Sony PS2 Memory Card image")
        (
            self.page_len,
            self.ppc,
            self.ppb,
            _,
            self.clusters_per_card,
            self.alloc_off,
            self.alloc_end,
            self.rootdir_cluster,
            self.backup1,
            self.backup2,
        ) = struct.unpack_from("<HHHHIIIIII", self.buf, 0x28)
        if self.page_len != PAGE_DATA:
            raise ValueError(f"Unsupported page_len {self.page_len}")
        self.ifc_list = struct.unpack_from("<32I", self.buf, 0x50)
        self.cluster_bytes = self.page_len * self.ppc

    @classmethod
    def load(cls, path) -> "PS2MemCard":
        return cls(bytearray(Path(path).read_bytes()))

    def save(self, path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(self.buf)

    def read_page(self, p: int) -> bytes:
        o = p * PAGE_RAW
        return bytes(self.buf[o : o + PAGE_DATA])

    def write_page(self, p: int, data512: bytes) -> None:
        assert len(data512) == PAGE_DATA
        o = p * PAGE_RAW
        self.buf[o : o + PAGE_DATA] = data512
        self.buf[o + PAGE_DATA : o + PAGE_RAW] = page_spare(data512)

    def read_cluster(self, abs_c: int) -> bytes:
        return b"".join(self.read_page(abs_c * self.ppc + i) for i in range(self.ppc))

    def write_cluster(self, abs_c: int, data: bytes) -> None:
        assert len(data) == self.cluster_bytes
        for i in range(self.ppc):
            self.write_page(abs_c * self.ppc + i, data[i * PAGE_DATA : (i + 1) * PAGE_DATA])

    def fat_next(self, rel_c: int) -> int:
        fat_c = struct.unpack_from("<I", self.read_cluster(self.ifc_list[rel_c // 65536]), ((rel_c // 256) % 256) * 4)[0]
        return struct.unpack_from("<I", self.read_cluster(fat_c), (rel_c % 256) * 4)[0]

    def cluster_chain(self, start_rel_c: int, length: int) -> list[int]:
        need = (length + self.cluster_bytes - 1) // self.cluster_bytes
        chain = []
        c = start_rel_c
        while len(chain) < need:
            chain.append(c)
            nxt = self.fat_next(c)
            if nxt == 0xFFFFFFFF:
                break
            c = nxt & 0x7FFFFFFF
        if len(chain) < need:
            raise ValueError(f"Short cluster chain ({len(chain)} < {need})")
        return chain

    def read_chain(self, start_rel_c: int, length: int) -> bytes:
        raw = b"".join(self.read_cluster(self.alloc_off + c) for c in self.cluster_chain(start_rel_c, length))
        return raw[:length]

    def write_chain(self, start_rel_c: int, data: bytes) -> None:
        chain = self.cluster_chain(start_rel_c, len(data))
        for idx, rel_c in enumerate(chain):
            chunk = data[idx * self.cluster_bytes : (idx + 1) * self.cluster_bytes]
            if len(chunk) < self.cluster_bytes:
                old = self.read_cluster(self.alloc_off + rel_c)
                chunk = chunk + old[len(chunk) :]
            self.write_cluster(self.alloc_off + rel_c, chunk)

    def list_dir(self, start_rel_c: int, count: int | None = None) -> list[dict]:
        if count is None:
            count = struct.unpack_from("<I", self.read_cluster(self.alloc_off + start_rel_c), 4)[0]
        raw = self.read_chain(start_rel_c, count * 512)
        out = []
        for i in range(count):
            e = raw[i * 512 : (i + 1) * 512]
            mode, _, length, _, cluster = struct.unpack_from("<HHI8sI", e, 0)
            name = e[0x40:0x60].split(b"\0", 1)[0].decode("ascii", "replace")
            if mode & 0x8000:
                out.append({"name": name, "mode": mode, "length": length, "cluster": cluster})
        return out

    def find_file(self, dir_name: str, file_name: str) -> dict:
        for d in self.list_dir(self.rootdir_cluster):
            if d["name"] == dir_name:
                for f in self.list_dir(d["cluster"], d["length"]):
                    if f["name"] == file_name:
                        return f
        raise FileNotFoundError(f"{dir_name}/{file_name} not found in memory card")

    def read_save_slot(self, slot: int) -> bytearray:
        entry = self.find_file(SAVE_DIR, f"{SAVE_DIR}-{slot:02d}")
        if entry["length"] != SAVE_FILE_SIZE:
            raise ValueError(f"Slot {slot}: unexpected size {entry['length']} != {SAVE_FILE_SIZE}")
        return bytearray(self.read_chain(entry["cluster"], entry["length"]))

    def write_save_slot(self, slot: int, data: bytes) -> None:
        if len(data) != SAVE_FILE_SIZE:
            raise ValueError(f"Save data must be {SAVE_FILE_SIZE} bytes, got {len(data)}")
        entry = self.find_file(SAVE_DIR, f"{SAVE_DIR}-{slot:02d}")
        self.write_chain(entry["cluster"], data)


def fix_checksum(slot_bytes: bytearray) -> int:
    """Recompute and store CRC-16 at offset +0x00 of a 0x82F4-byte save slot."""
    crc = game_crc16(slot_bytes)
    struct.pack_into("<I", slot_bytes, 0, crc)
    return crc


def parse_slot(slot_bytes: bytes) -> dict:
    crc, used, magic = struct.unpack_from("<III", slot_bytes, 0)
    calc = game_crc16(slot_bytes)
    pl = slot_bytes[12:]
    playtime = struct.unpack_from("<I", pl, OFF_PLAYTIME)[0]
    clear_flags = pl[OFF_CLEAR_FLAGS]
    clear_count = pl[OFF_CLEAR_COUNT]
    chapter = pl[OFF_CHAPTER]
    route = pl[OFF_ROUTE]
    gold = struct.unpack_from("<I", pl, OFF_GOLD)[0]
    map_id = struct.unpack_from("<I", pl, OFF_MAP_ID)[0]
    ashley_lv = pl[OFF_ASHLEY_LV]
    recruit_lo, recruit_hi = struct.unpack_from("<II", pl, OFF_RECRUIT_MASK)
    items = sum(1 for i in range(ITEM_BOX_SLOTS) if pl[OFF_ITEM_BOX + i * 3] != 0)
    return {
        "crc": crc,
        "crc_ok": crc == calc,
        "used": used,
        "magic_ok": magic == SAVE_MAGIC,
        "playtime_frames": playtime,
        "clear_flags": clear_flags,
        "clear_count": clear_count,
        "chapter": chapter,
        "route": route,
        "gold": gold,
        "map_id": map_id,
        "ashley_lv": ashley_lv,
        "recruit_count": bin(recruit_lo).count("1") + bin(recruit_hi).count("1"),
        "item_box_count": items,
    }


def set_unit_level_stats(pl: bytearray, unit_idx: int, level: int | None = None,
                         max_stats: bool = False, stats: tuple[int, ...] | None = None) -> None:
    """Edit one party unit record (0-based index into the 34-unit table; 0 = Ashley)."""
    if not (0 <= unit_idx < UNIT_COUNT):
        raise ValueError(f"unit_idx {unit_idx} out of range 0..{UNIT_COUNT - 1}")
    base = OFF_UNITS + unit_idx * UNIT_STRIDE
    if level is not None:
        pl[base + 0x08] = max(1, min(99, level))
        if unit_idx == 0:
            pl[OFF_ASHLEY_LV] = pl[base + 0x08]
    if max_stats:
        pl[base + 0x09] = 99  # max HP
        pl[base + 0x1B] = 99  # cur HP
        for off in range(0x0A, 0x11):
            pl[base + off] = 99
        pl[base + 0x11] = 12  # move
        for off in range(0x12, 0x1A):
            pl[base + off] = 3  # S-rank weapons
    if stats is not None:
        # (HP, STR, MAG, DEX, AGI, LUCK, DEF, MDEF, MOV)
        hp = stats[0]
        pl[base + 0x09] = hp
        pl[base + 0x1B] = hp
        for i, v in enumerate(stats[1:9]):
            pl[base + 0x0A + i] = v


def edit_slot(slot_bytes: bytearray, args) -> bytearray:
    """Apply CLI edits to a 0x82F4-byte save slot and update CRC-16."""
    out = bytearray(slot_bytes)
    struct.pack_into("<II", out, 4, 1, SAVE_MAGIC)  # mark slot used + valid magic
    pl = bytearray(out[12:])

    if args.chapter is not None:
        pl[OFF_CHAPTER] = args.chapter
        pl[OFF_NEXT_CH] = args.chapter
        pl[OFF_SHOWN_CH] = args.chapter
    if args.route is not None:
        r = ROUTES[str(args.route).upper()]
        pl[OFF_ROUTE] = r
        pl[OFF_NEXT_ROUTE] = r
    if args.gold is not None:
        struct.pack_into("<I", pl, OFF_GOLD, args.gold)
    if args.map_id is not None:
        struct.pack_into("<I", pl, OFF_MAP_ID, args.map_id & 0xFFFFFFFF)
    if args.playtime_frames is not None:
        struct.pack_into("<I", pl, OFF_PLAYTIME, args.playtime_frames)
    if args.clear_flags is not None:
        pl[OFF_CLEAR_FLAGS] = args.clear_flags & 0xFF
    if args.title is not None:
        raw = args.title.encode("cp932")
        if len(raw) > 31:
            sys.exit(f"--title is {len(raw)} bytes, the game's field takes 31")
        pl[0x20:0x40] = raw.ljust(32, b"\0")
    if args.recruit_all:
        # Units 1..34 correspond to bit indices in the recruit bitmask at +0x6248
        struct.pack_into("<II", pl, OFF_RECRUIT_MASK, 0xFFFFFFFE, 0x00000007)
    if args.ashley_level is not None:
        set_unit_level_stats(pl, 0, level=args.ashley_level)
    if args.max_stats:
        for i in range(UNIT_COUNT):
            set_unit_level_stats(pl, i, level=99, max_stats=True)
    if args.fill_items:
        # Fill item box with valid weapons (cat=1, id=1..60), armor/shields (cat=2, id=1..40), items (cat=3, id=1..30)
        slot_i = 0
        for cat, count, uses in ((1, 60, 50), (2, 40, 50), (3, 30, 9)):
            for item_id in range(1, count + 1):
                if slot_i >= ITEM_BOX_SLOTS:
                    break
                pl[OFF_ITEM_BOX + slot_i * 3 : OFF_ITEM_BOX + (slot_i + 1) * 3] = bytes((cat, item_id, uses))
                slot_i += 1
    for spec in args.add_item or []:
        cat, item_id, uses = (int(x, 0) for x in spec.split(":"))
        for slot_i in range(ITEM_BOX_SLOTS):
            if pl[OFF_ITEM_BOX + slot_i * 3] == 0:
                pl[OFF_ITEM_BOX + slot_i * 3 : OFF_ITEM_BOX + (slot_i + 1) * 3] = bytes((cat, item_id, uses))
                break

    out[12:] = pl
    fix_checksum(out)
    return out


def cmd_info(args) -> int:
    mc = PS2MemCard.load(args.card)
    for s in range(13):
        info = parse_slot(mc.read_save_slot(s))
        if info["used"] or args.all:
            hrs = info["playtime_frames"] / (60 * 3600)
            print(
                f"slot {s:2d}: used={info['used']} crc_ok={info['crc_ok']} magic_ok={info['magic_ok']} "
                f"ch={info['chapter']:2d} route={ROUTE_NAMES.get(info['route'], info['route'])} "
                f"gold={info['gold']} map_id={info['map_id']} ashley_lv={info['ashley_lv']} "
                f"units={info['recruit_count']} items={info['item_box_count']} time={hrs:.2f}h"
            )
    return 0


def cmd_verify(args) -> int:
    mc = PS2MemCard.load(args.card)
    ok = True
    for s in range(13):
        info = parse_slot(mc.read_save_slot(s))
        if not info["crc_ok"] or not info["magic_ok"]:
            print(f"FAIL slot {s:02d}: crc_ok={info['crc_ok']} magic_ok={info['magic_ok']}")
            ok = False
    # Verify ECC on every cluster of every save slot!
    ecc_bad = 0
    for s in range(13):
        entry = mc.find_file(SAVE_DIR, f"{SAVE_DIR}-{s:02d}")
        for rel_c in mc.cluster_chain(entry["cluster"], entry["length"]):
            abs_c = mc.alloc_off + rel_c
            for pi in range(mc.ppc):
                p = abs_c * mc.ppc + pi
                o = p * PAGE_RAW
                if mc.buf[o + PAGE_DATA : o + PAGE_DATA + 12] != page_spare(bytes(mc.buf[o : o + PAGE_DATA]))[:12]:
                    ecc_bad += 1
    if ecc_bad:
        print(f"FAIL ECC: {ecc_bad} save pages have mismatched ECC")
        ok = False
    if ok:
        print(f"OK: {args.card} (13/13 save slots valid CRC-16 + ECC)")
    return 0 if ok else 1


def cmd_edit(args) -> int:
    mc = PS2MemCard.load(args.src)
    # Copy base data from --from-slot (default: same as --slot, or 1 if destination slot is empty)
    src_slot = args.from_slot if args.from_slot is not None else args.slot
    raw = mc.read_save_slot(src_slot)
    edited = edit_slot(raw, args)
    mc.write_save_slot(args.slot, edited)
    mc.save(args.dst)
    info = parse_slot(edited)
    print(
        f"Wrote {args.dst} (slot {args.slot:02d}): crc=0x{info['crc']:08X} "
        f"ch={info['chapter']} route={ROUTE_NAMES.get(info['route'])} gold={info['gold']} "
        f"ashley_lv={info['ashley_lv']} units={info['recruit_count']} items={info['item_box_count']}"
    )
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Display save slots in a PS2 memory card")
    p_info.add_argument("card")
    p_info.add_argument("--all", action="store_true", help="Show empty slots too")
    p_info.set_defaults(fn=cmd_info)

    p_ver = sub.add_parser("verify", help="Verify CRC-16 and ECC across all 13 save slots")
    p_ver.add_argument("card")
    p_ver.set_defaults(fn=cmd_verify)

    p_edit = sub.add_parser("edit", help="Edit a save slot and write a new PS2 memory card")
    p_edit.add_argument("src", help="Base game-written .ps2 memory card (e.g. work/saves/base.ps2)")
    p_edit.add_argument("dst", help="Output .ps2 memory card")
    p_edit.add_argument("--slot", type=int, default=1, help="Target save slot 0..12 (default 1 = Slot 1)")
    p_edit.add_argument("--from-slot", type=int, help="Source slot to clone before editing (default: --slot)")
    p_edit.add_argument("--chapter", type=int, help="Chapter 1..28")
    p_edit.add_argument("--route", help="Route: K/0 (Common), S/1 (True), H/2 (Shine), Y/3 (Dark)")
    p_edit.add_argument("--gold", type=int, help="Gold amount (0..9999999)")
    p_edit.add_argument("--title", help="Chapter title on the save slot and goals screen (31 bytes)")
    p_edit.add_argument("--map-id", type=int, help="0=World Map, -1=NG+ clear, else mid-battle map ID")
    p_edit.add_argument("--playtime-frames", type=int, help="Play time in 60fps frames")
    p_edit.add_argument("--clear-flags", type=lambda x: int(x, 0), help="Ending clear bitmask (hex/int)")
    p_edit.add_argument("--ashley-level", type=int, help="Ashley level (1..99)")
    p_edit.add_argument("--recruit-all", action="store_true", help="Recruit all 34 party units")
    p_edit.add_argument("--max-stats", action="store_true", help="Max HP/level/stats/weapon ranks for all units")
    p_edit.add_argument("--fill-items", action="store_true", help="Fill item box with weapons, armor, and items")
    p_edit.add_argument("--add-item", action="append", help="Add item CAT:ID:USES to first empty item-box slot")
    p_edit.set_defaults(fn=cmd_edit)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
