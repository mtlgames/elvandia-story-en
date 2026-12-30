# Font system and text rendering

All findings below are **verified** from disassembly of `0x001FEEF8..0x00201FA0` and direct pixel renders of `DATA/SYSTEM.DAT` font files (`work/re/fonts/`).

## Font assets in `DATA/SYSTEM.DAT`

Loaded unconditionally at boot by `0x001FEEF8` (called from `0x00100A50`):

| File | Size | RAM / GS target | Format & contents |
|---|---|---|---|
| `system/kantable.dat` | 15,120 B | `*(0x00472BF0)` (`-0x2900($gp)`) | 7,560 `u16` Shift-JIS → glyph index lookup (`0xFFFF` = unmapped). Index formula at `0x001FF0F0`: `(lead * 189 + trail) - 0x5F7D` (with gap adjustment above `0x9F40`). 1,657 mapped glyphs (`0..1656`). |
| `system/kanji.dat` | 165,800 B | `*(0x00472B48)` (`-0x29A8($gp)`) | 1,658 glyphs × 100 bytes (**20×20 px, 2bpp**), dynamically cached into GS VRAM on demand (`0x001FFE00`). |
| `system/eng.dat` | 32,768 B | GS VRAM TBP `0x3DC0` (`256×256`, PSMT4) | **Dual-layer 2bpp packed into 4bpp** (even glyphs in bits 0–1, odd glyphs in bits 2–3, selected via CLUT). 20×20 px cells, 24 glyphs/row: full printable ASCII `0x20..0x7E`, extended Latin-1 (`0x80..0xFF`), and PlayStation button icons in the bottom 2 rows. |
| `system/eng_pro.dat` | 248 B | `*(0x00472BF4)` (`-0x28FC($gp)`) | **Proportional pixel advance widths** for `eng.dat` entries `0x20..0xFF` (e.g. `' '=10`, `'!'=5`, `'A'=14`, `'I'=11`, `'W'=20`, `'a'=11`, `'i'=5`, `'m'=15`, `'w'=14`, button icons = `20`). |
| `system/dbg_han.dat` | 16,384 B | GS VRAM TBP `0x3E40` (`256×128`, PSMT4) | Same dual-2bpp-in-4bpp format: small debug ASCII + 16×16/halfwidth ASCII glyphs. |

Unused backup/viewer copies also sit in `SYSTEM.DAT` (`_kantable.dat`, `_kanji.dat`, `_eng.dat`, `_eng_pro.dat`, `_dbg_han.dat`, `vw_kantable.dat`, `vw_kanji.dat`) and are never referenced by `SLPM_665.85`.

## Built-in proportional English (VWF) engine (verified)

`0x00200838` initializes **three** glyph-descriptor tables (40 bytes / `0x28` per entry) at boot:
- `font_id == 2` (`0x003AB070`, built by `0x00200360`): 16×16 debug ASCII (`dbg_han.dat`, advance 12×16).
- `font_id == 5` (**`0x003C4D50`**, built by `0x00200430`): **224 proportional English glyphs (`0x20..0xFF`) from `eng.dat` + `eng_pro.dat`** (20×20 cells, each entry's `+0x1C` float advance width populated directly from `eng_pro.dat`).
- `font_id == 0` (`0x003ACE70`, built by `0x00200510`): standard Japanese mode — ASCII `0x20..0x7E` & halfwidth katakana `0xA0..0xDF` drawn fixed-width (10 px), 2-byte Shift-JIS looked up in `kantable.dat` → `kanji.dat` (20 px).

### Core text functions

| Function | Role | Key behavior |
|---|---|---|
| `0x00200B48(out_desc, ch, font_id)` | Glyph lookup | Dispatches `font_id == 5` to `0x003C4D50` (proportional English), `font_id == 2` to `0x003AB070`, `font_id == 4` to `0x003ABF70`, `font_id == 0` to `0x003ACE70` (ASCII) or `kantable`/`kanji.dat` (SJIS). |
| `0x00201538(ctx, pos, str)` | Main string drawer | Reads `font_id = *(u8*)style`, loops bytes of `str` (if `font_id == 5`, treats every byte as 1-byte Latin; otherwise checks SJIS lead byte), calls `0x00200B48`, advances cursor by `desc.width (+0x1C) * scale_x + spacing`. If `desc.draw_type (+0x26) == 2`, invokes special icon callback `0x00216820`. |
| `0x00201EF0(str, is_prop)` (65 callers) | String pixel width | If `is_prop != 0`, sums `eng_pro[ch - 0x20]` across `str`. If `is_prop == 0`, returns `strlen(str) * 10`. |
| `0x00201F78(ch, is_prop)` | Single-char pixel width | If `is_prop != 0`, returns `eng_pro[ch - 0x20]`; else returns `10`. |
| `0x00200F50` (19 callers), `0x002011D0` (9 callers), `0x00201A68` | High-level `sprintf` + draw wrappers | Format varargs via `0x002B9208` (`vsprintf`) into a stack buffer (`0x400` bytes) and draw. |

## Phase 5 engine spike plan

Because `eng.dat` and `eng_pro.dat` are **already loaded into VRAM and initialized at `0x003C4D50` on every boot**:
1. Hook `0x00200B48` so when `font_id == 0` receives ASCII (`0x20..0x7E`), it returns the proportional glyph descriptor from `0x003C4D50` (instead of fixed-width `0x003ACE70`), while keeping Shift-JIS (`>= 0x81`) and special icon hooks working.
2. Hook `0x00201EF0` / `0x00201F78` to measure ASCII bytes via `eng_pro.dat` (still returning `20` for any remaining 2-byte Shift-JIS or `@ X` icon escapes) so centered labels, boxes, and choice menus automatically measure proportional English widths accurately.
3. Optional font polish: if `eng.dat`'s Cowboy Bebop styling looks out of place or needs tighter widths for Elvandia Story's fantasy UI, we can replace `system/eng.dat` + `system/eng_pro.dat` cleanly with an OFL serif/sans font rendered in the exact same dual-2bpp-in-4bpp format.
