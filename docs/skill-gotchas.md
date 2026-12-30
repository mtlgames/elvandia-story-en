# Skill gotchas

- `scripts/doctor.py` - `rom_sha1()` reads the whole dump with `read_bytes()`, so a DVD image needs its full size in free RAM (3.7 GB here). `hashlib.file_digest`, as in `tools/check_rom.py`, does it in constant memory.
