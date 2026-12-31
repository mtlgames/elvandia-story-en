# Elvandia Story (PS2, SLPM-66585) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md and `references/platform-ps2.md` before ROM, text or QA work. `python -X utf8 tools/skill.py <script> ARGS` runs one of its scripts from any shell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/elvandia_en.iso (checks `rom.sha1` first; `--marker`: every string shows its code, `--identity`: no edits)
- Fit:      `python -X utf8 tools/fit.py [ID ...]`  (width gate over `script/` and `docs/boxes.tsv`; with IDs: their box and limit in px)
- Identity: `python -X utf8 -m pytest -q -m dvd tests/test_identity.py` (full rebuild in a temporary directory)
- Extract:  `python -X utf8 tools/extract.py`  (original disc -> `script/`, keeps existing English)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; fresh clone: `git config core.hooksPath tools/hooks`)
- Smoke:    `python -X utf8 tools/smoke.py build/elvandia_en.iso`  (no argument: the original disc)
- Warp:     `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Elvandia Story (Japan).iso" --warp tools/debug/warp.lua --out work/states --jobs 3 --resume --sav-cases "work/saves/test_*.ps2" --sav-route "780 -;8 start;90 -;8 circle;150 -;8 circle;240 -;8 circle;90 -;8 left;30 -;8 circle;450 -" --sav-flag 0x0046D508=2D` (never ask the user for a save or to play to a scene)
- Viewer:   `python -X utf8 tools/debug/strview.py --out work/qa/strview [--tsv FILE | --rtb fk0100.rtb]` (any string ID in the game's dialogue box)
- Save:     `python -X utf8 tools/debug/save.py info|verify|edit work/saves/base.ps2 ...` (`tools/debug/save_layout.md`)
- Release:  `python -X utf8 tools/release.py --version X.Y`  (builds, gates and packages release zip; never publish without the user)
- Disc:     `python -X utf8 tools/disc.py ls|hex|text`  (read-only look at the original's files)
- Clean:    `python -X utf8 tools/skill.py clean.py`  (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/Elvandia Story (Japan).iso` (gitignored DVD image, 3,714,514,944 bytes; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`; all hashes: `tools/hash_rom.py FILE`).
- Emulators, this repo's own copies (gitignored; refetch with `tools/skill.py fetch_emu.py <name> --version <tag>`): `tools/pcsx2-headless/` qa-3 (agent-qa 485b7e68; all automated runs), `tools/pcsx2/` v2.8.2 (playing, Qt debugger; portable: empty `portable.ini` beside the exe, `tools/emu-config/PCSX2.ini` into `inis/`), BIOS `tools/bios/ps2-0230j-20080220.bin` (`ps2-bios`).
- Tools, same way: `tools/mkps2iso/` v1.1.1, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (from phase 4). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's types (`translate-retro-game:translator`, `reviewer`, `visual-qa`, `playtester`, `graphics`; Codex `.codex/agents/`, opencode `.opencode/agents/`), never general-purpose. Independent reviews: the review agent in `docs/decisions.md` D7.
- The user's decisions, with reasons: `docs/decisions.md`. Read it before asking anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- `emu.py` runs queue for machine-wide slots shared with other repos: run them in the background, don't raise `EMU_SLOTS`, never pipe `emu.py` (redirect to a file).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
