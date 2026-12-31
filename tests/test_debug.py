"""Unit tests for Phase 2 debug tools: save editor (CRC-16, PS2 MC ECC, slot edits), scenes.tsv, and warp.lua."""
import re
import struct
from pathlib import Path
from types import SimpleNamespace
import pytest
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as savemod  # noqa: E402


def test_game_crc16_empty_and_known():
    # Verify against a fresh blank 0x82F4 slot with magic 0x0131F245 (matches base.ps2 empty slots = 0xFFFF3E83)
    buf = bytearray(savemod.SAVE_FILE_SIZE)
    struct.pack_into("<II", buf, 4, 0, savemod.SAVE_MAGIC)
    assert savemod.game_crc16(buf) == 0xFFFF3E83


def test_ecc_128_all_zeros():
    # Standard Sony PS2 ECC for 128 zero bytes is 77 7F 7F (verified on base.ps2 page 0)
    assert savemod.ecc_128(b"\x00" * 128) == bytes((0x77, 0x7F, 0x7F))
    spare = savemod.page_spare(b"\x00" * 512)
    assert len(spare) == 16
    assert spare[:12] == bytes((0x77, 0x7F, 0x7F)) * 4


def test_scenes_tsv_matches_warp_lua():
    scenes_tsv = ROOT / "tools/debug/scenes.tsv"
    warp_lua = (ROOT / "tools/debug/warp.lua").read_text(encoding="utf-8")
    lua_scenes = set(re.findall(r"^\s+([a-z0-9_]+)\s*=\s*\{", warp_lua, re.M))
    assert lua_scenes, "No scenes parsed from tools/debug/warp.lua"

    tsv_scenes = []
    for raw in scenes_tsv.read_text(encoding="utf-8").splitlines():
        line = raw.split("#")[0].strip()
        if not line:
            continue
        parts = line.split("\t")
        assert len(parts) in (2, 3), f"Bad scenes.tsv row (expected TAB-separated): {raw!r}"
        name, flag = parts[0], parts[1]
        addr_s, val_s = flag.split("=")
        int(addr_s, 16)
        int(val_s, 16)
        if len(parts) == 3:
            assert int(parts[2]) > 0
        tsv_scenes.append(name)

    assert len(tsv_scenes) >= 20, f"Expected >=20 scenes, got {len(tsv_scenes)}"
    missing = set(tsv_scenes) - lua_scenes
    assert not missing, f"Scenes in scenes.tsv missing from warp.lua: {sorted(missing)}"


def test_save_edit_roundtrip(tmp_path):
    base = ROOT / "work/saves/base.ps2"
    if not base.exists():
        pytest.skip("work/saves/base.ps2 not present (gitignored generated fixture)")
    mc = savemod.PS2MemCard.load(base)
    slot1 = mc.read_save_slot(1)
    info0 = savemod.parse_slot(slot1)
    assert info0["crc_ok"] and info0["magic_ok"] and info0["used"] == 1

    args = SimpleNamespace(
        chapter=10,
        route="S",
        gold=777777,
        title="Fall of the Capital",
        map_id=0,
        playtime_frames=123456,
        clear_flags=0x07,
        recruit_all=True,
        ashley_level=42,
        max_stats=False,
        fill_items=True,
        add_item=["3:5:9"],
    )
    edited = savemod.edit_slot(slot1, args)
    out_card = tmp_path / "edited.ps2"
    mc.write_save_slot(1, edited)
    mc.save(out_card)

    mc2 = savemod.PS2MemCard.load(out_card)
    slot = mc2.read_save_slot(1)
    info1 = savemod.parse_slot(slot)
    assert slot[12 + 0x20:12 + 0x40] == b"Fall of the Capital".ljust(32, b"\0")
    assert info1["crc_ok"] and info1["magic_ok"]
    assert info1["chapter"] == 10
    assert info1["route"] == 1
    assert info1["gold"] == 777777
    assert info1["playtime_frames"] == 123456
    assert info1["clear_flags"] == 0x07
    assert info1["ashley_lv"] == 42
    assert info1["recruit_count"] == 34
    assert info1["item_box_count"] == 131
    assert savemod.cmd_verify(SimpleNamespace(card=str(out_card))) == 0
