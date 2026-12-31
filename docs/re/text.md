# Text encoding, script format (`.rtb`), ranges, and control codes

## Encoding (verified)

- **Plain Shift-JIS (CP932)** everywhere — no custom character table or compression.
- **ELF strings (`SLPM_665.85`)**: standard NUL-terminated (`0x00`) Shift-JIS C strings in `.rodata`, `.sdata`, and `.data`.
- **Event & battle scripts (`DATA/DMAP.DAT` -> `dmap/script/*.rtb`)**: length-prefixed (`u8`) raw Shift-JIS literals inside Ratonga bytecode (`op_load_string`), **not** NUL-terminated.
- Single-kanji strings exist in `.sdata` (e.g. `剣`, `槍`, `斧`, `弓`, `盾`, `服`, `毒`, `横`) because MIPS `-G 8` places strings ≤ 7 bytes (+ NUL) in `.sdata`. Extractors must follow pointer tables and code xrefs (not only multi-char regexes) so 1-kanji labels are never missed.

## Text sources and ranges (verified: full scan of all 7 archives + ELF)

All player-visible text lives in **two binary sources** (plus graphics text in `graphics.md`):

1. **`DATA/DMAP.DAT` -> `dmap/script/*.rtb` (167 files, 7,945,752 bytes total):**
   - **10,284 Japanese `op_load_string` literals** across 162 files (5 files have none, e.g. `hello.rtb`).
   - Max original Japanese string length: **144 bytes** (hard VM limit: **255 bytes** per literal).
   - Almost all Japanese strings flow into **6 Ratonga native functions** (verified by static call-site scan):
     - `msg` (4,172 calls) — main dialogue window (speaker name + dialogue body)
     - `evsprt` (1,549 calls) — event portrait / nametag setup
     - `SetChapterTitle` (72 calls) — chapter title display
     - `easy_msg` (69 calls) — compact map/battle message banner
     - `SetClearCondition` (33 calls) — map victory condition
     - `SetLoseCondition` (24 calls) — map defeat condition
     - (`print`: 2 debug calls; `uadsprt.nametag_set`: 1 call)
2. **`SLPM_665.85` (EE ELF):**
   - **`.rodata` game text ranges**:
     - `0x0043B128..0x0043B190`: terrain names (part 1)
     - `0x0043BA78..0x0043C450`: battle & map messages (`%dＧを手に入れました`, `%sを手に入れました`, status ailment messages, etc.)
     - `0x0043CE08..0x004440B1`: prep/map/camp menus, place names, terrain/class/skill/effect labels, Nicholas lab dialogue, options menu + descriptions, shop & procurement dialogue (all character lines), status screen help, class descriptions, defeat conditions, `@ 0`–`@ 9` button help bars, character/enemy unit names, weapon/magic/armor/shield/item names & descriptions, stat comparison format strings
     - `0x004467D8..0x00448633`: tutorial / dictionary topics and full articles
     - `0x00448B18..0x00449CB5`: shop alerts, Nicholas lore codex (`大地創造`..`秘密の力`), level-up stat format strings
     - `0x0044A258..0x0044A342`: equipment comparison format strings (`威力   %2d→`, etc.)
     - `0x00459CA0..0x0045AF5A`: Memory Card (PS2) UI messages and prompts
   - **`.sdata` game text ranges**:
     - `0x0046E115..0x0046E434`: direction & short terrain names (`正面`, `後ろ`, `平地`..`水域`)
     - `0x0046EB30..0x0046FAF0`: short menu commands, classes, weapon/armor/item categories, short character/weapon/armor/item names (`武器`, `魔法`, `ルネ`, `カイ`, `大剣`, etc.)
     - `0x00470900..0x00470DFC`: short dictionary titles & shop column headers
     - `0x00471790..0x00471B50`, `0x00473048`, `0x004738D8`, `0x00473AB0..0x00473AD0`: short stat labels, `通常`, `エラー`, `はい`/`いいえ`
   - **`.data` game text ranges**:
     - `0x0037A9C0..0x0037AA50`: DualShock 2 controller disconnected messages
     - `0x00384AA0`, `0x003893E0`: inline victory/defeat defaults (`ボス撃破`, `アシュレイの死亡`)
   - **Non-game / developer-only ELF strings (exclude from translation, mark `data`):**
     - `0x004352C0..0x00438004`: model/scene viewer help text (`TEST佐野国芳でーん`, `ビュワー開始`, etc.)
     - `0x0043CB78..0x0043CD20`: debug unit/item editor strings
     - `0x0044A3A8..0x0044AE42` and `0x00454A50..0x0045BC00`: MIPS exception handler & printf debug logs (`UPSデータではありません`, `VRAMに確保しようとした!!`, Ratonga runtime errors)
- **Other files checked and verified to have NO game text:**
  - `DATA/SYSTEM.DAT`: `system/us/name.db` and `system/us/pmsg.db` are unused leftovers from *Cowboy Bebop*.
  - `DATA/DMAP.DAT`: `dmap/startmap.txt` is the developer map list (debug only); `DI` (90), `.scp` (636), `.dat` (`MINFO*`, 81), `.upm`/`.upl`/`.ups`/`.uad` contain no game dialogue.

## Extraction (`tools/extract.py` -> `script/`, proof `tests/test_extract.py`)

- `script/elf.json` 1,688 ELF strings, `script/rtb/*.json` 4,392 lines in 155 scripts, `script/names.json` 80 nameplates. Re-running keeps the English.
- Exact ELF ranges are `elftext.RANGES` (they add, to the lists below: help bars `0x0037B720`, `ＣＬＥＡＲ` `0x00449DB8`, `%-4s %s→` `0x004444D0`, full-width digits `0x004702C8`/`0x00471568`, `ＨＰ` `0x00471788`, `未使用` `0x00473B20`); developer-only Japanese is `elftext.DEBUG`.
- `msg(nameplate, body)` is always two literals (4,172 calls). `evsprt(image, nameplate)` carries the same Japanese name, so both take their English from `names.json`: insert them identically.
- `print` literals are the developers' log, not extracted. Full-width digits in `fh2200`/`fy2000` are box `digit` (number built by concatenation); two `easy_msg` calls concatenate fragments around a variable.
- ELF multi-line blocks (class descriptions, memory card messages) are consecutive NUL-terminated strings where only some lines have a pointer; their entries share `dup` so one translator gets the block. Relocating an unreferenced line needs the code that steps to it (check in phase 5).

## Ratonga `.rtb` binary format (verified: 167/167 files parsed to exact EOF)

Deserialized sequentially from a memory stream by `0x00255A78` → `0x00256168` + `0x00251650`.

### Primitive stream readers

| Helper | Format |
|---|---|
| `u8` (`0x002DC8A0`) | 1 byte unsigned |
| `u32` / `s32` / `f32` (`0x002DC930`, `0x002DC900`, `0x003025F8`, `0x00305A78`, `0x00302CF8`) | 4 bytes little-endian |
| `varint` (`0x003022F0`) | `b = u8`; if `b == 0xFF` → `u32`; elif `b == 0xFE` → `u16`; else `b` |

### File layout (byte 0 to EOF)

1. **Symbol table (`0x00256168`)**: `n_sym = varint`, then `n_sym × (u32 hash, u8 len, bytes[len])`.
2. **Source filenames (`0x00251688`)**: `n_files = varint`, then `n_files × (u8 len, bytes[len])`.
3. **Class map & defs (`0x0024E4D8`)**:
   - `n_cmap = varint`, then `n_cmap × (u32 hash, s32 idx)`.
   - `n_cdef = varint`, then `n_cdef × (varint val, u32 hash)`.
4. **Global table (`0x0024E830` → `0x00253D20`)**:
   - `n_glob = varint`, then `n_glob × (u32 hash, varint is_internal)`; if `is_internal != 0`: `u32 func_hash` + `code_block`.
5. **Entry function (`0x002517F0` → `0x00244348`)**: `u32 entry_hash` + `code_block`.
6. **Trailing word (`0x00251910`)**: `u32` (initial global slot count).

### `code_block` (`0x002542B0`) and opcodes (`0x0045BBF0` jump table)

- `n_loc = varint`, then `n_loc × (s32 slot, u8 flag)`.
- 4 `varint` counts: `v1`, `v2`, `op_count` (vector capacity), `pool_bytes` (C++ `op_*` arena size — independent of string byte lengths).
- Loop reading `op = u8` until `op == 0x00`:
  - Every non-zero opcode (`0x29..0x6F`, 71 opcodes) begins with `u32 meta` (flags + debug line info), followed by:
    - `0x33` (`op_load_string`, deser `0x0025CA38`): **`u8 len` + `bytes[len]`** (hard max **255 bytes**: `lbu` + 256-byte stack buffer).
    - `0x31` (`op_load_integer`), `0x32` (`op_load_float`), `0x2A` (`op_new_array`): `u32` (4 B).
    - `0x2C`, `0x34..0x3B`, `0x3D..0x3F` (12 local/global/ref/this ops): `u32` + `u32` (8 B).
    - `0x67` (`op_call`): `varint` (arg count).
    - `0x29` (`op_new`), `0x68` (`op_immediate_call_global`), `0x69` (`op_immediate_call_this`), `0x6A` (`op_immediate_call`): `u32` + `u32` + `varint`.
    - `0x6B` (`op_j`), `0x6C` (`op_jz`), `0x6D` (`op_jne`): `s32 delta` (**instruction index delta**, NOT byte offset; `0x0025C5D8` computes `PC += delta * 4`).
    - All other 47 opcodes in `0x29..0x6F`: 0 extra bytes.

**Relocation/resizing takeaway (verified):** Because `.rtb` is deserialized sequentially into C++ objects and all jumps are instruction index deltas, **editing any `op_load_string` literal's byte length (0..255 bytes) requires zero offset or header fixups anywhere in the `.rtb` file.**

## Control codes (verified)

- **In `.rtb` Japanese strings**: ONLY `\n` (`0x0A`, 2,983 occurrences). No embedded binary control codes.
- **In ELF strings**:
  - `\n` (`0x0A`): line break.
  - Standard C `printf` specifiers (`%s`, `%d`, `%2d`, `%3d`, `%1d-%d`, `%%`, and `%KB` in memory card messages).
  - **`@ <digit>` button icon escapes** (verified across ELF help bars; icons live in the bottom rows of `system/eng.dat`):
    - `@ 0` Circle (confirm), `@ 1` Cross (cancel), `@ 2` Triangle, `@ 3` Square, `@ 4` L1, `@ 5` L2, `@ 6` R1, `@ 7` R2, `@ 8` D-Pad (all), `@ 9` D-Pad (L/R or U/D).
  - Leading/trailing spaces (ASCII ` ` and fullwidth `　` `0x81 0x40`) are used for spacing/alignment and must be preserved or linted carefully.
