# Executable (`SLPM_665.85`), memory map, free space, and debug leads

All virtual addresses below are for `SLPM_665.85` from `rom.sha1` (3,735,016 bytes).

## ELF structure (verified: parsed ELF32 headers and crt0)

- Unencrypted 32-bit little-endian MIPS III / R5900 EE ELF.
- Entry point: `0x00100134`. Global pointer: **`_gp = 0x004754F0`** (from `.reginfo` at file offset `0x375630` and crt0 `0x001002C4`).
- Single `PT_LOAD` program header: `p_offset = 0x1000`, `p_vaddr = 0x00100000`, `p_filesz = 0x3745D0`, `p_memsz = 0x473900`, `p_flags = RWX`.
- VA ↔ file offset within `PT_LOAD`: `file_off = va - 0x000FF000`.

| Section | VAddr range | File offset | Size | Notes |
|---|---|---|---|---|
| `.text` | `0x00100000..0x0032FE08` | `0x001000` | `0x22FE08` | EE MIPS code |
| `.vutext` | `0x0032FE10..0x00348B70` | `0x230E10` | `0x018D60` | VU microcode |
| `.ctors`/`.dtors` | `0x00348B70..0x00348D98` | `0x249B70` | `0x000228` | C++ static init/fini |
| `.data` | `0x00348E00..0x0041ED50` | `0x249E00` | `0x0D5F50` | Initialized data + string pointer tables + Ratonga/DEBUG_MENU vtables |
| `.eh_frame`/`.jcr` | `0x0041ED50..0x00434F60` | `0x31FD50` | `0x016210` | C++ exception frames |
| `.rodata` | `0x00434F80..0x00464E38` | `0x335F80` | `0x02FEB8` | **Main ELF string pool** (strings ≥ 8 bytes), jump tables, RTTI names |
| `.gcc_except_table` | `0x00464E80..0x0046D4B0` | `0x365E80` | `0x008630` | C++ exception tables |
| `.sdata` | `0x0046D500..0x004745D0` | `0x36E500` | `0x0070D0` | `$gp`-addressed small data + **short ELF strings (≤ 7 bytes + NUL)** |
| `.sbss`/`.bss` | `0x00474600..0x00573900` | (nobits) | `0x0FF300` | Zeroed by crt0 (`0x00100248..0x001002C0`) |

## Free space (verified: crt0 heap setup)

- **Zero-runs inside `.data`** (29 runs ≥ 512 B, up to 118 KB) are **unverified candidates only** — likely zero-initialized static arrays/buffers; do **not** overwrite without proving unused.
- **Recommended clean free space (unlimited, zero collision risk):**
  - crt0 (`0x001002FC..0x0010030C`) initializes the EE heap via syscall `0x3D` (`SetupHeap`):
    - `heap_start = 0x00573900` (`lui $a0, 0x57; addiu $a0, $a0, 0x3900` at `0x001002FC`/`0x00100304`)
    - `heap_size  = 0x01A7C700` (`lui $a1, 0x1A8; addiu $a1, $a1, -0x3900` at `0x00100300`/`0x00100308`, ending at `0x01FF0000`)
  - Only two other instructions in `.text` reference `0x00573900` (`0x0023C5F0`, `0x0023C628` — custom heap/arena init).
  - Adding a second `PT_LOAD` segment at `0x00580000` (e.g. 256 KB–512 KB for relocated English ELF strings and `armips` ASM hooks) and bumping `heap_start` from `0x00573900` to `0x00600000` (and shrinking `heap_size` by `0x8C700`, verifying `0x0023C5F0`/`0x0023C628` in Phase 5) gives **512 KB of guaranteed clean RAM** out of 32 MB.

- **Done in phase 5** (`tools/insert.py`, `tools/asm/hooks.asm`): the second `PT_LOAD` is at `0x00574000..0x00594000` (file offset `0x00390000`), 128 KB, and the heap starts at `0x00594000`. Five places hold the heap start: `0x001002FC`, `0x0020F864`, `0x0023C5F0`, `0x0023C628` and the word at `0x00417BBC`.
- **Strings no player sees** (part of group `-` in `docs/boxes.tsv`): the memory card library's own prompts (`0x45AED0..0x45AF50`, `0x473B20`) show only when no callback is set at `0x4079C0`. Every real save and load screen sets them (`0x165658`); the exception is game modes `0x12`/`0x13`, opened only by a leftover developer window with "load" and "save" buttons (`0x2EBCB0`). `0x4738D8` goes to the console.

## Key subsystems in `.text` (verified: disassembly)

| Subsystem | Address(es) | Notes |
|---|---|---|
| HED/DAT filesystem init | `0x001B6A54` | Opens `cdrom0:\DATA\SUBDIR.HED;1` and mounts all 7 `.HED`/`.DAT` pairs |
| `config.txt` loader | `0x00216938` | Parses `root/config.txt` via handler table at `0x003E4890`; `language={N}` (`0x00216AC0`) writes `-0x2270($gp)` (`0x00473280`), which is **never read anywhere in `.text`** (verified) |
| Font loader | `0x001FEEF8` | Loads `kantable.dat`, `eng_pro.dat`, `kanji.dat`, `dbg_han.dat`, `eng.dat`; initializes glyph tables via `0x00200838` |
| Text draw & width | `0x00200B48`, `0x00201538`, `0x00201EF0` | See `font.md` |
| Ratonga `.rtb` loader & VM | `0x0023EB88`, `0x00251650`, `0x002542B0` | Loads `dmap/script/<name>.rtb`; opcode switch table at `0x0045BBF0` (see `text.md`) |
| `VLZ3` texture loader | `0x001F8600` | Loads `status/copyright.vly` (`0x001B07B8`), `status/nload_00.vly` (`0x0015F778`), `dmap/eff/flare.vly` |
| Movie player (`movie/%c%02d.ipu`) | `0x00160D50` | Formats `movie/%c%02d.ipu` and drives IPU playback; START button (`0x800` in pad state `0x004079FA`) skips when skippable |
| Staff roll trigger (`staffroll`) | `0x00283290` | Ratonga native binding (`0x00283430`), sets bit in `0x0036A2EC` (`evt_staff` vtable `0x004197A8`) |

## Pointer format for ELF strings (verified)

ELF strings are referenced in three standard MIPS ways:
1. **32-bit pointer tables in `.data` / `.rodata`** (1,751 pointer slots in `.data`, ~20 in `.rodata`): direct virtual addresses (`0x0043xxxx`, `0x0044xxxx`, `0x0045xxxx`, `0x0046xxxx`, `0x0047xxxx`).
2. **`lui` + `addiu` pairs in `.text`** (for `.rodata` and `.data` strings loaded directly by code).
3. **`$gp + simm16` in `.text`** (for `.sdata` short strings `0x0046D500..0x004745D0`, where `_gp = 0x004754F0`).

### Major `.data` string pointer tables (verified: pointer scan)

| Table range (`.data`) | Ptr slots | Stride(s) | Contents |
|---|---|---|---|
| `0x0035B260..0x0035B268` | 3 | 4 | Direction labels (`正面`, `横`, `後ろ`) |
| `0x0037AA58..0x0037B828` | 775 | 4, 8, 12, 20 | UI prompts, battle/prep menus, options, procurement lines, help bars, terrain/class/effect labels |
| `0x0037C380..0x0037EA00` | 113 | 88 | Character / unit master records (`アシュレイ`, `シャルル`, ...) |
| `0x0037EDF8..0x0037F320` | 41 | 8..60 | Status screen labels (`基本データ`, `能力値 1`, ...) |
| `0x0037FD1C..0x003805DC` | 81 | 28 | Weapon master records (`ショートソード`, `ロングソード`, `大剣`, ...) |
| `0x00381138..0x003819FC` | 138 | 8, 28, 36 | Weapon descriptions + weapon/item metadata |
| `0x00382210..0x003826F8` | 98 | 8..28 | Magic names + descriptions |
| `0x00382CB8..0x003832B8` | 140 | 8, 16, 24 | Armor, shield, and consumable item names + descriptions |
| `0x00386810..0x00386C38` | 114 | 4..20 | Tutorial / dictionary categories & entries (`基本ルール`, ...) |
| `0x00388CF8..0x00388DB0` | 32 | 4, 8 | Nicholas lore codex titles & articles (`大地創造`, ...) |
| `0x004078E0..0x004079B8` | 50 | 4, 8, 12 | Memory card (PS2) messages |

## Debug tool leads for Phase 2 (verified: strings & xrefs)

- **Developer map list (`dmap/startmap.txt`)**: loaded by `0x0015E14C` inside `0x0015DCA8` (called at `0x00109228` during main game init!). Lists 41 maps including test maps (`000000`–`000010`) and all three story routes (`True route 1..28`, `Dark route 09/15/21/25`, `Shine route 10/16/24`).
- **Built-in C++ `DEBUG_MENU`**: full RTTI hierarchy (`DEBUG_MENU::RootMenuBase`, `Menu`, `ItemLaunchMenu`, `ItemEditableDigit`, etc. at `0x00463658..0x00463B70`), debug menu table at `0x00349B4C` (`[DEBUG]    P.%02d`), `DEBUG MESSAGE` at `0x002E3718`, item/stat editor strings at `0x0043CB78..0x0043CD20` (`ADD ITEM`, `RR : ITEM ADD`, `ID = %3d [%s]`).
- **Stage title & telop loaders**: `/dmap/stitle/%02d/%02d/stitle.ups` (`0x0027B364`), `/dmap/telop/%02d/%02d/telop.ups` (`0x00195C30`).
- **Script launcher**: `0x0023EB88(script_name)` loads any `dmap/script/<name>.rtb` directly.
- **Pad state**: `0x004079FA` (referenced by movie skip check at `0x00160DA4`).
