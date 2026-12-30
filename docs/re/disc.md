# Disc layout, archives, and prior work

Inspect read-only with `python -X utf8 tools/disc.py ls|hex|text`.

## Prior work (verified: web search, 2026-12-31)

- No public English, Korean, or Chinese fan translation patch, script dump, or dedicated romhacking tool exists for *Elvandia Story* (`SLPM-66585`, Spike, 2007).
- The game shares its engine with Spike's earlier PS2 title *Cowboy Bebop: Tsuioku no Serenade* — leftover English localization files (`system/us/name.db`, `system/us/pmsg.db`) and an active proportional English font (`system/eng.dat`, `system/eng_pro.dat`) remain on the disc.
- Official in-game English spelling verified on disc: `status/g_cmp00.tm2` spells グラセウム as **`GLAESUM`**; `dmap/title/logo.tm2` spells the title **`Elvandia Story`**.

## Disc format (verified: read from `rom/Elvandia Story (Japan).iso`)

- **PS2 DVD-5**, 3,714,514,944 bytes (1,813,728 × 2,048-byte sectors).
- **Hybrid ISO9660 + UDF 1.02** (verified: sector 16 `CD001` PVD, sector 17 `CD001` terminator, sectors 18–20 `BEA01`/`NSR02`/`TEA01`, sector 256 UDF AVDP `tag_id=2`). Rebuild with `tools/mkps2iso/` (Phase 3 identity test).
- **File access is by ISO9660 filename, not hardcoded LBAs** (verified: `0x001B6A54` opens `cdrom0:\DATA\SUBDIR.HED;1` and `cdrom0:\DATA\`; zero u32 hits for `STATUS`/`SYSTEM`/`DMAP`/`MOVIE` LBAs in `SLPM_665.85`).
- `SYSTEM.CNF` (LBA 323, 57 bytes): `BOOT2 = cdrom0:\SLPM_665.85;1`, `VER = 1.01`, `VMODE = NTSC`.

| ISO path | LBA range | Size (bytes) | Contents |
|---|---|---|---|
| `SLPM_665.85` | 324..2,148 | 3,735,016 | EE executable (unencrypted MIPS R5900 ELF) |
| `MODULES/...` & `DATA/MODULES/...` | 2,148..2,824 | ~753 KB × 2 | IOP `.IRX` modules + `IOPRP300.IMG` |
| `DATA/SUBDIR.HED` | 2,824..2,825 | 44 | Archive list (`dmap`, `modules`, `movie`, `sound`, `status`, `system`, `root`) |
| `DATA/MODULES.DAT` / `.HED` | 2,825 / 3,193 | 753,664 / 836 | 12 IOP modules |
| `DATA/ROOT.DAT` / `.HED` | 3,194 / 3,202 | 16,384 / 220 | 1 file: `root/config.txt` |
| `DATA/STATUS.DAT` / `.HED` | 700,000 / 3,203 | 80,117,760 / 15,928 | 358 files: UI TIM2s (312), `.uad` (36), `.upm`/`.ups`/`.upl`, `.vly` (2), `file.ico` |
| `DATA/SYSTEM.DAT` / `.HED` | 739,120 / 3,211 | 1,294,336 / 1,232 | 18 files: fonts (`.dat`), shadow model, leftover Cowboy Bebop `us/*.db` |
| `DATA/DMAP.DAT` / `.HED` | 739,752 / 3,220 | 901,300,224 / 304,216 | 6,076 files: `.tm2` (2,981), `.upm` (751), `.scp` (636), `.uad` (571), `.upl` (540), `.ups` (257), `.rtb` scripts (167), `DI` caches (90), `MINFO*.dat` (81), `flare.vly`, `startmap.txt` |
| `DATA/SOUND.DAT` / `.HED` | 1,179,840 / 3,212 | 798,834,688 / 13,288 | 283 files: BGM `.ag` (34), `.bd`/`.th` (65 each), `VOICE/jp/*.ags` (119) |
| `DATA/MOVIE.DAT` / `.HED` | 1,569,896 / 3,219 | 499,351,552 / 1,496 | 30 files: 15 PS2 `.ipu` MPEG-2 videos + 15 `.ag` audio tracks (`m00`–`m11`, `s00`–`s02`) |
| `DI.` | 1,813,720..1,813,721 | 128 | Disc end marker |

## HED / DAT archive format (verified: 100% of all 7 archives, 6,778 files)

Every `.HED` file is a flat array of **44-byte little-endian records starting at byte 0** (`len(hed) % 44 == 0`; there is **no** 4-byte file header — the Phase 0 note was shifted by 4 bytes).

| Offset | Type | File record | Directory record (`timestamp == 0`) |
|---|---|---|---|
| `+0` | `u32` | Byte offset in `.DAT` (always `0x4000` / 16 KB aligned) | Start record index of directory's children (`..`: parent index; `--DirEnd--`: `0`) |
| `+4` | `u32` | Exact file size in bytes | Child record count including `..` and `--DirEnd--` |
| `+8` | `char[32]` | NUL-terminated CP932/ASCII filename | Directory name (`..`, `--DirEnd--`, or subdir name) |
| `+40` | `u32` | Unix timestamp (non-zero) | `0` |

Verification across all 7 archives (`ROOT`, `SYSTEM`, `STATUS`, `DMAP`, `SOUND`, `MOVIE`, `MODULES`):
- **0 unvisited records**, **0 out-of-bounds files**, **0 unaligned offsets**, **0 packing gaps**.
- Packing rule: files are stored sequentially in `.DAT`, each padded up to a `0x4000` (16,384-byte) boundary; `final_aligned_end == dat_size` holds byte-for-byte for all 7 `.DAT` files.

## Compression (verified)

- **Archives, scripts (`.rtb`), fonts, and TIM2 textures are all uncompressed.**
- Only **3 `.vly` files** (`status/copyright.vly`, `status/nload_00.vly`, `dmap/eff/flare.vly`) use Spike's `VLZ3` bitstream-compressed texture format (loader at `0x001F8600`, bitstream reader at `0x001F8CB8`, `VLZ2`/`VLZ3` magic strings at `0x00472A28`/`0x00472A30`). None of the 3 contains Japanese text needing translation (`copyright.vly` is the Spike boot logo; see `graphics.md`).

## Identity rebuild

`python -X utf8 tools/build.py` checks the base SHA-1, then runs `dumps2iso -l`
from mkps2iso v1.1.1 in a fresh staging directory. The UDF dump preserves
the original timestamps, directory order, forced LBAs and 696,631 dummy sectors.

`tools/archives.py` resolves all paths in each HED listed by `data/subdir.hed`.
File records occur in DAT order across all seven archives. The packer streams
each payload into a new DAT, regenerates zero padding and encodes every record
with fresh file offsets and sizes. Directory indices and timestamps stay intact.
Member edits can change size. If a DAT grows, check the forced LBAs in the XML
for overlap before building an edited disc.

The uncorrected mkps2iso output differed in only sector 261. The 128-byte
end marker is named `DI` in UDF and `DI.;1` in ISO9660. The tool emits `DI;1`
in ISO9660. At sector 261 byte 354 the builder checks the identifier, then
restores its length and dot using the record's padding byte. The UDF name stays
unchanged. The build only installs the image after a full byte comparison.

`python -X utf8 -m pytest -q -m dvd tests/test_identity.py` repeats this
in isolation, checks all seven member counts and verifies the resulting SHA-1.
