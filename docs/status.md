# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started. No build yet.
- **Done:** phase 0. Repo wired (hook, check, smoke, instructions); dump identified (SLPM-66585, DVD); emulators, BIOS and disc tools fetched; `emu.py --selfcheck` ok on the original (boot, input, Lua); keyboard input works in `tools/pcsx2/` (L = circle moved the BIOS language screen on); `doctor.py` 10 of 10.
- **Next:** phase 1. Start from the leads in `docs/re/disc.md`: HED/DAT archives with file names, plain-text Shift-JIS files, a leftover language switch in `config.txt`, a developer map list. Still to do: earlier patches, text engine and font in the ELF, `DMAP/ev` and `DMAP/script` formats, graphics-text survey (TIM2 in STATUS, `DMAP/title`, `stitle`, `telop`).
- **Emulator time:** runs are slow when other repos use the machine (900 frames took over 2 minutes with 17 s of CPU). Run them in the background and don't read slowness as a hang.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
