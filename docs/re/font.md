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

## The English engine (phase 5, proven in the marker build)

Everything is in `tools/asm/hooks.asm`; `tools/font.py` draws PT Serif into the game's own `eng.dat`/`eng_pro.dat`.

- **Glyphs**: `0x00200B48` hands every ASCII byte of the normal font to the proportional glyph table at `0x003C4D50`. Shift-JIS and the `@ n` button icons still work. `“ ” — … ’ é` sit on ASCII codes the game never prints (`font.SLOTS`).
- **Blanks**: `0x7F` is a blank as wide as a digit (10 px), used by printf's padding so number columns line up; `0x7E` is a 1 px blank.
- **Widths**: `str_width` replaces `0x00201EF0` (icons count 30 px).
- **Squeezed labels**: control bytes `0x10..0x1F` draw the text after them at (c + 1)/32 of its width, `0x1F` ends that (`squeeze_ctl`, hooked at `0x0020166C`). The build puts them around one-line executable labels wider than their box (`fit.squeezed`, never under 17/32), so names stay whole instead of being abbreviated (D4). Seen working in the weapon shop's tabs.
- **"Chapter 28: Title"** (第N章): the save slot draws word, number, colon and title at the offsets `0x004719B4`..`C4` (word, number, colon after one digit, colon after two, middle of the title and of the level), moved in `hooks.asm` for the longer word; `slot_number` draws the number in proportional digits and `slot_title` shifts the title 12 px. The goals screen joins them into one line in a 48-byte buffer; `ribbon_width` squeezes it when it is wider than the ribbon (316 px).
- **Byte counts used as widths.** The Japanese code takes 10 px a byte, which is wrong for proportional text. Fixed places:
  - `0x001789E0(str, *cells, *lines)`, 7 callers: windows that size themselves (system messages, item help, articles). Unfixed, a 67-byte message slid off the left edge.
  - `strlen` at `0x00161884`, `0x001618D8`, `0x0016A42C`, `0x0017D7F8`: centred banners, list rows, the item message window.
  - `0x001B2658` in the item comparison, where coloured copies of the changed numbers are drawn over the text (`pad_like`).
- **Line buffers sized for Japanese**, enlarged in bigger stack frames:
  - article popup `0x0018EA48`: cut lines at 48 bytes, now 80;
  - system message and item help `0x00178A40`: copied a line into 64 bytes with no check, now 96;
  - dialogue window: see the hooks from `0x001621FC`.
- **System messages** go through `0x00178770(str)`, 512 bytes at most.
- `printf` at `0x0029B6B8` goes to the developers' console, never the screen: `elf.43ba78` and `elf.43c078..43c0f0` are such lines.
- **Limits**: `docs/boxes.tsv` has every box, measured. `python -X utf8 tools/fit.py` checks the English against it.
