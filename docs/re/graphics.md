# Graphics-text survey (Phase 1)

Surveyed by unpacking and decoding TIM2 textures across `STATUS`, `DMAP`, and `SYSTEM`, running `ocr_jp.py` across all 315 PNGs in `STATUS` (including all 278 world-map tiles) + `DMAP/title`, visually inspecting contact sheets (`work/re/gfx_survey/status_non_wmap_sheet.png`, `work/re/boot_tour/sheet.png`, `work/re/ng_tour/sheet_2.png`), and extracting movie contact sheets (`work/re/movies/*_sheet.png`).

Per `docs/decisions.md` D3 and D5: **all Japanese graphics text and credits are in scope**; keep the original title logo only if no official English version exists (here `logo.tm2` already has English `Elvandia Story` lettering with a small katakana subtitle).

## TIM2 format (verified: decoded 320+ textures)

Standard Sony PS2 `TIM2` v4 (`fmt = 0`, 16-byte header + 48-byte picture header). Almost all UI/title/telop textures are `img_type = 5` (8bpp indexed) with `clut_type = 3` (256-entry RGBA32, PS2 CSM1 swizzled — swap entries `8..15` ↔ `16..23` in each 32-entry block — and half-range GS alpha `0..128` where `128 = opaque`).

## Japanese graphics text in scope

| # | Archive / Path | Files (unique) | Format / Size | Screen / Contents | Plan (Phase 6–7) |
|---|---|---|---|---|---|
| 1 | `STATUS` `status/title_1.tm2` | 1 (1) | TIM2 8bpp, 512×256 | Title menu: `コンティニュー`, `ロード`, `ニューゲーム`, `オプション` (normal + selected states). `Press START button` & `© 2007 Spike` already English. | Redraw Japanese buttons in English |
| 2 | `STATUS` `status/win02.tm2` | 1 (1) | TIM2 8bpp, 256×256 | Prompt buttons: `はい`, `いいえ`, `買う`, `売る` (4 highlight states each). | Redraw as `Yes`, `No`, `Buy`, `Sell` |
| 3 | `DMAP` `dmap/title/logo.tm2` | 1 (1) | TIM2 8bpp, 512×256 | Title logo: large English `Elvandia Story` with small katakana subtitle `エルヴァンディア ストーリー`. | Cleanly remove katakana subtitle (keep official English `Elvandia Story` lettering) |
| 4 | `DMAP` `dmap/stitle/<rr>/<cc>/stitle.tm2` | 72 (72) | TIM2 8bpp, 512×256 | Chapter title cards across all 3 routes (`00`: 28, `01`: 22, `02`: 22; e.g. `1章 全ての始まり`). White serif text on transparent/black with light-streak below. | Batch-render all 72 cards via Python script using an OFL serif font |
| 5 | `DMAP` `dmap/telop/00/01/telop00.tm2` | 1 (1) | TIM2 8bpp, 512×512 | Prologue scrolling narration (verified in-game in `work/re/ng_tour/sheet_2.png`). | Batch-render in English via Python script |
| 6 | `DMAP` `dmap/telop/<rr>/<cc>/terop_a.tm2` | 67 (67) | TIM2 8bpp, 512×512 | Chapter narration cards, page A (white outlined text on transparent). | Batch-render all 67 cards via Python script |
| 7 | `DMAP` `dmap/telop/<rr>/<cc>/terop_b.tm2` | 67 (9 non-blank) | TIM2 8bpp, 512×512 | Chapter narration cards, page B (continuation lines; 58 dirs hold a blank dummy, 9 unique non-blank cards). | Batch-render the 9 non-blank cards via Python script |
| 8 | `MOVIE` `movie/s02.ipu` | 1 (1) | PS2 IPU MPEG-2, 640×448, 7,320 frames (244.2 s) | **Ending staff roll** (`-CAST-`, staff roles & names baked into video). | **Do NOT re-encode 142 MB video** (would trip `patchaudit.py` 16 MB carry limit). Plan runtime English credits overlay/subtitles in the movie player loop (`0x00160D50`) using the loaded EE font engine! |
| 9 | `MOVIE` `movie/m00..m11.ipu`, `s00.ipu`, `s01.ipu` | 14 (14) | PS2 IPU + `.ag` ADPCM | Intro & story FMVs (`s00.ipu` intro cards `SPIKE PRESENT` / `ELVANDIA STORY` are already English). Check `.ag` tracks in Phase 6 for any spoken Japanese lines needing runtime subtitles. | Runtime subtitle overlay if voiced |

Total unique TIM2 graphics with Japanese text: **152 images** (`3` UI/title + `72` chapter title cards + `77` chapter narration telops), plus **`1` credits FMV** (`movie/s02.ipu`).

## Verified clean / no Japanese text (out of redraw scope)

- **`STATUS` UI TIM2s (all visually verified in `status_non_wmap_sheet.png`)**:
  - Already English: `btl_stat_0.tm2` (`POISON`, `SLEEP`, `CONFUSION`, `ATTACK`, `DEFENSE`, `HIT`, `EVASION`, `MOVE`, `CRITICAL`, `MAGIC`, `NO DAMAGE`, `BACK ATTACK`, `SIDE ATTACK`), `g_cmp00.tm2` (`GLAESUM`), `l_win00.tm2` (`Lv.`, `Ex.`, `HP`), `state.tm2` (`CT`, `AT`, `DF`, `HIT`, `EV`, `MV`, `SP`, `Zz`), `sys00.tm2` (`R1 R2 L1 L2 +- 0-9:/ E %`), `win03.tm2` (`HP`, `Ex.`, `Lv.`, `NEW`, `E`), `win05.tm2` (`PLAYER TURN`, `ENEMY TURN`, `OTHER TURN`, `LEVEL UP`, `MAP CLEAR !`), `win06.tm2` (`CONGRATULATIONS`, `GAME OVER`), `12_20num.tm2`.
  - Art/icons only (no text): `g_lgt00..01`, `g_pic00..01`, `g_waku00..01`, `ka00`, `l_win01`, `lv_up`, `mapicon1..3`, `sface0..2`, `win00`, `win01`, `win04`, `win09`, `win0A`, `win0B`, `wipe`, `wipe2`.
- **`STATUS` world map tiles (`wmap*.tm2`, 278 files)**: scanned by `ocr_jp.py` + sample visual check — terrain art only, **zero painted place names**.
- **`DMAP/title` backgrounds**: `bg00.tm2`, `bg01.tm2`, `chr00.tm2`, `pan00.tm2`, `pan01.tm2` — artwork only.
- **`DMAP/stitle` & `DMAP/telop` shared effects**: `belt.tm2` (gradient wipe), `bg_fire.tm2`, `clowd.tm2`, `flag.tm2`, `smk.tm2`, `bg00.tm2`, `ef10.tm2`, `fire_00.tm2`, `fire_01.tm2`, `fog.tm2`, `light.tm2`, `ring.tm2` — identical across dirs, visual effects only.
- **`DMAP/sfb/*.tm2` (27 files)**: character status portraits, no text.
- **`DMAP/ev/tgs_cout00.tm2`, `tgs_cout01.tm2`**: unused Tokyo Game Show demo end cards (`本Verはここまでとなります。続きは製品版でお楽しみください。`) — unused in retail build.
- **`STATUS/copyright.vly` (`VLZ3`)**: Spike boot logo (verified English on boot in `work/re/boot_tour/sheet.png`).
- **`STATUS/nload_00.vly` (`VLZ3`)**: loading indicator — verify visually in Phase 2/5 to confirm whether it is English (`NOW LOADING`) or icon-only.
- **Note for Phase 5 marker tour**: re-check any dynamically loaded screens (shop, Nicholas lab, class change, battle, ending) during the marker tour to catch any unexpected texture not in the directories above.
