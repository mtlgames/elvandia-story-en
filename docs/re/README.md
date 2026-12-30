# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | prior work, ISO9660+UDF layout, HED/DAT archive format (all 7 archives), compression (`VLZ3`) | verified |
| `elf.md` | `SLPM_665.85` sections, free space (crt0 heap), `.data` pointer tables, unused `language` switch, Phase 2 debug leads | verified |
| `text.md` | Shift-JIS encoding, Ratonga `.rtb` bytecode format (167/167 exact EOF), ELF & `.rtb` text ranges, control codes (`\n`, `@ 0..9`) | verified |
| `font.md` | `SYSTEM` font files (`kanji.dat`, `kantable.dat`, `eng.dat`, `eng_pro.dat`), built-in proportional English VWF (`font_id=5`) | verified |
| `graphics.md` | TIM2 format, full graphics-text survey (152 Japanese TIM2s + `s02.ipu` credits roll + clean assets list) | verified |
| `debug.md` | Phase 2 state machine, warp hooks (`warp.lua`/`scenes.tsv`), string viewer (`strview.lua`), PS2 MC save editor (`save.py`) | verified |
