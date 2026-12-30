# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started. No build yet.
- **Done:**
  - phase 0: repo wired, emulators/BIOS/tools fetched, `doctor.py` 10/10.
  - phase 1: full research and recon documented in `docs/re/` (`disc.md`, `elf.md`, `text.md`, `font.md`, `graphics.md`). Verified: no prior patch; hybrid ISO9660+UDF 1.02 DVD opened by filename (`SUBDIR.HED`, no hardcoded LBAs); exact 44-byte HED/DAT format across all 7 archives (6,778 files, 16 KB alignment, 0 gaps); `SLPM_665.85` ELF sections, pointer tables, unused `config.txt` `language` switch, and clean free-space strategy (bump crt0 `SetupHeap` `0x00573900` → `0x00600000` with a 2nd `PT_LOAD` segment); plain Shift-JIS encoding across ELF (`.rodata`/`.sdata`/`.data`) and Ratonga `.rtb` bytecode (167/167 scripts parsed to exact EOF, 10,284 JP `op_load_string` literals, instruction-delta jumps so string resizing ≤255 B needs zero offset fixups); built-in proportional English font (`system/eng.dat` + `system/eng_pro.dat`, initialized at `0x003C4D50` as `font_id=5`); complete graphics-text survey (152 unique Japanese TIM2s: `status/title_1.tm2`, `status/win02.tm2`, `dmap/title/logo.tm2`, 72 `stitle.tm2`, 77 `telop`/`terop` cards + `movie/s02.ipu` ending staff roll); boot & New Game emulator tours captured in `work/re/boot_tour/` and `work/re/ng_tour/`.
- **Next:** phase 2. Build `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, string viewer, and save editor (`tools/debug/save.py`). Start from the debug leads in `docs/re/elf.md`: built-in `DEBUG_MENU` (`0x00349B4C`), `dmap/startmap.txt` (`0x0015DCA8` called from `0x00109228`), script loader `0x0023EB88`, `stitle`/`telop` loaders, `staffroll` (`0x00283290`), and pad state `0x004079FA`.
- **Emulator time:** runs are slow when other repos use the machine (900 frames took over 2 minutes; 4,700 frames took ~11 min including slot wait). Run them in the background and don't read slowness as a hang.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
