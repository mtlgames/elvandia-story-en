# Skill gotchas

- `scripts/doctor.py` - `rom_sha1()` reads the whole dump with `read_bytes()`, so a DVD image needs its full size in free RAM (3.7 GB here). `hashlib.file_digest`, as in `tools/check_rom.py`, does it in constant memory.
- `assets/warp.lua.template` (`references/platform-ps2.md`) - `peek`/`poke` fall through to `PCSX.getMemPtr()` when `SYSTEM == "ps2"`; PS2 warp scripts need `pcsx2.read8(a)` / `pcsx2.write8(a, v)`.
- `references/platform-ps2.md` - armips' `.ps2` `move` keeps only the low 32 bits: use `daddu rd, rs, zero` for arguments that pack two floats (a scale or position in one register), else the text is drawn with no height.
- `references/platform-ps2.md` - mkps2iso v1.1.1 round-trips UDF `DI` as ISO9660 `DI;1`, losing the dot in the original `DI.;1`. Check the directory record's identifier length and padding as well as the file LBAs.
