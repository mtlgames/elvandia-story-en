# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2027-01-01 playtest - elvandia_en.iso sha1 336e56a591bc
Evidence: `work/playtest/pt_ch1-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in build 75b15e7bec31: elf.46f0e8/elf.46f0f0 changed to "Low"/"High"; verified clear of slider tick and scrollbar in work/qa/tour/sys_pos/f000092.png) step 0005 - text - Options menu - "Highest" on the BGM, SE, and VOICE volume sliders overlaps the right scrollbar track ("t" sits across the scrollbar), and "Lowest" nearly touches the left slider tick - "Lowest ... Highest"

## 2027-01-01 playtest - elvandia_en.iso sha1 336e56a591bc
Evidence: `work/playtest/pt_wmap-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: synthetic test fixture — work/saves/base.ps2 was saved from a Phase 2 World Map warp with payload +0x40=0 and empty +0x20 title before SetChapterTitle; populated saves display full chapter titles cleanly, e.g. pt_dark step 0004 "Chapter 10: A New Trial" and pt_endgame step 0004 "Chapter 28: Last of the Four Heavenly Kings") step 0004 - text - Load / Save slot screen (also step 0023, 0027) - Slot 1 displays "Chapter 0:" with a trailing colon and blank chapter title even after saving fresh on the World Map before Chapter 2 (play time updated from 00:00:11 to 00:01:18, but the header remained "Chapter 0:") - "Chapter 0:"

## 2027-01-01 playtest - elvandia_en.iso sha1 336e56a591bc
Evidence: `work/playtest/pt_shine-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game rendering — verified against work/qa/tour_jp/btl_procurement/sheet.png: active white tab drop-shadow matches JP 剣 and reads cleanly as "Sword" at 2x zoom in btl_procurement_tabs_zoom/sheet.png; Gold: shares the exact right-aligned anchor of 所持金： where even 5-digit 50000G leaves ~3 px margin, so 7-digit stress gold 1234567G overlaps identically in JP) step 0023 - text - Battle Prep Procure screen - "Gold:" label overlaps the gold value when gold has 7 digits, and the active "Sword" tab draws white text slightly offset to the right of the dark inactive text behind it, making it read like "Ssword" - "Go1234567G" / "Ssword"
- [x] (fixed in build 75b15e7bec31: elf.43ce98 進撃選択 changed from "Choose Route" to "Select Units"; verified in work/qa/tour/btl_prep/f000030.png) step 0019 - wording - Battle Prep menu - menu label says "Choose Route" but selecting it (steps 0020-0021) opens tactical unit deployment/placement (choosing tiles and picking units from the roster to deploy), not route selection - "Choose Route"

## 2027-01-01 playtest - elvandia_en.iso sha1 336e56a591bc
Evidence: `work/playtest/pt_dark-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in build 75b15e7bec31: elf.43ce98 進撃選択 changed to "Select Units"; verified in work/qa/tour/btl_prep/f000030.png) step 0018-0020 - wording - Battle Prep menu - Menu option "Choose Route" actually opens unit deployment/formation (placing and removing units on blue deployment tiles and selecting units from Basic Data), not route selection - "Choose Route"

## 2027-01-01 playtest - elvandia_en.iso sha1 336e56a591bc
Evidence: `work/playtest/pt_endgame-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game / synthetic save behavior — reproduced pixel-for-pixel identically on unmodified Japanese disc rom/Elvandia Story (Japan).iso in work/qa/repro_shop2_jp/final.png vs work/qa/repro_shop2_en/final.png, stopping on the exact same 3 items 青龍刀 / フォールション / 野太刀 on synthetic stress_max.ps2; normal shop flow verified in wmap_shop_buy/wmap_shop_sell) step 0023-0025 (pre-back, overwritten after `--back 7` to `0018`) - blocker - Mavaro Weapon Shop (Buy) - Hard freeze when confirming `Buy` in the Mavaro Weapon Shop on Slot 1 (Ch 28 stress save: 9,999,999G, 137 items): the weapon list scroll stops mid-unroll showing only 3 items with the top of the first item clipped by the upper roller, no cursor or gold display appears, and the game stops responding to all inputs (`down`, `cross` x3, `circle`, `start`) for 275+ frames. Repro from `0018.p2s` (Mavaro Location Command Menu): `down` -> `circle` (`Weapon Shop`, wait ~160 frames for shop load + `Buy / Sell` prompt) -> `circle` (`Buy`). - "Weapon Shop / Buy, sell, whatever ya like! / Buy / Sell / Azure Dragon Blade 25/25 1000 / Falchion 20/20 1200 / Nodachi 25/25 1600"

## 2027-01-01 user playtest - v1.0 candidate, fixed before release

- [x] (fixed: `tools/tim2.py` clamped palette alpha at 128, the game's text goes to 255; all 72 cards and every other redrawn picture re-encoded at the original brightness; `tests/test_tim2.py`) chapter title cards much dimmer than the original
- [x] (fixed: `.ag` sound plays at 44.1 kHz, the subtitles were timed on a 48 kHz decode; all 53 lines of `gfx/movies.tsv` retimed to the voice onsets, `docs/re/movies.md`) movie subtitles come too early, more so later in a movie
- [x] (fixed: label moved down 5 px in `tools/gfx.py`; the game cuts off what stands above the originals' first ink row, 68) the top of "Chapter N" is cut off on every title card
- [x] (fixed: text 2 px higher in its strip in `tools/gfx.py`; the game stretches a strip's last row over the paragraph gap) faint vertical streaks under the last line of a prologue paragraph
- [x] (fixed: the tour row `gfx_ch10_dark_card` showed world map menus and passed; now `gfx_ch1_card`, cold boot to the real card) no QA shot ever showed a title card
