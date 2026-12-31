# Elvandia Story English translation

Unofficial English fan translation of **Elvandia Story** (エルヴァンディアストーリー, PlayStation 2, Spike, 2007, `SLPM-66585`):
the source text, redrawn graphics, engine hooks, and tools that build the `.xdelta` patch.

**Just want to play?** Download the latest patch zip from [Releases](../../releases) and follow its README. This
repository holds no game data you can play; you need your own dump of the Japanese DVD-ROM. **Do not share pre-patched
ISOs.**

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a PS2
memory card save or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story (Common, True, Shine, Dark routes; all 156 scripts, 4,392 lines + 80 nameplates) | Translated (100%) |
| Menus, items, skills, Nicholas's Lab, Dictionary, system messages (1,622 ELF strings) | Translated (100%) |
| Title screen, logo, menus, prompts, prologue scroll, and chapter cards (151 TIM2 textures) | Translated (100%) |
| Voiced cutscenes (`m00`–`m11`) and ending staff roll (`s02`) | English subtitles and credits overlay (original Japanese voice audio kept) |
| Name entry | N/A (fixed protagonist name: Ashley) |

Progress: [docs/status.md](docs/status.md).

## Supported disc image

Needs Python 3.12+ and your own unmodified Redump dump of **Elvandia Story (Japan)** (`SLPM-66585`,
[Redump](http://redump.org/discs/quicksearch/SLPM-66585/)), copied to `rom/Elvandia Story (Japan).iso`:

- size: 3,714,514,944 bytes
- CRC32: `F8DCC26F`
- MD5: `904e2647b4fda4f0a1dc49753005f956`
- SHA-1: `34c73a4259d87b899bfac23539e7053120e520eb`

## Emulator, boot notes & known issues

- **Tested in:** PCSX2 v2.8.2 (`pcsx2-headless` qa-3) with a Japanese PS2 BIOS (`ps2-0230j-20080220.bin`), Software GS
  renderer, no cheats, no texture packs.
- **Cold boot:** Always cold-boot the patched ISO. Savestates from the original Japanese disc or an earlier patch build
  carry old code and VRAM and will fail or misdisplay text; standard PS2 memory card saves work across builds.
- **Style & notes:**
  - Japanese honorifics (`-san`, `-sama`, `-kun`, `-chan`, `-dono`) are kept with Western name order (`docs/decisions.md` D1).
  - Narrow table headers and shop tabs are horizontally condensed via font scaling rather than abbreviated (D4).
  - During the ending staff roll (`s02`), the original Japanese video is scaled into the upper `460x322` frame and the
    English credits render in the black band below, so the patch carries zero original video data.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (`elf.json`, `names.json`, `rtb/*.json`). Translation fixes go here. |
| `gfx/` | Source TSVs for redrawn narration/chapter cards (`gfx/telop/`), movie subtitles (`gfx/movies.tsv`), and credits (`gfx/credits.tsv`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, font, gfx, movies, lint, fit, QA tours, release (`tools/release.py`). |
| `tests/` | pytest suite. The full DVD identity test requires the supported dump. |
| `docs/re/` | Reverse-engineering notes (`disc.md`, `elf.md`, `text.md`, `font.md`, `graphics.md`, `movies.md`, `debug.md`). |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used (ParaType PT Serif, Almendra Bold — OFL 1.1) and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Build from source

Install [mkps2iso v1.1.1](https://github.com/N4gtan/mkps2iso/releases/tag/v1.1.1) (`dumps2iso` and `mkps2iso` under
`tools/mkps2iso/`), [armips v0.11.0](https://github.com/Kingcom/armips/releases/tag/v0.11.0) under `tools/armips/`, and
[xdelta3 v3.1.0](https://github.com/jmacd/xdelta-gpl/releases/tag/v3.1.0) under `tools/xdelta3/`. Allow about 10 GB of
free space for the unpacked staging folder and rebuilt DVD image.

```sh
git clone https://github.com/mtlgames/elvandia-story-en
cd elvandia-story-en
git config core.hooksPath tools/hooks
python -X utf8 tools/check_rom.py                            # verify the dump matches rom.sha1
python -X utf8 tools/check.py                                # unit tests + text lint + width gate + movies
python -X utf8 tools/build.py                                # build/elvandia_en.iso
python -X utf8 tools/check.py --disc                         # verify built disc, jp_left, story/polish gates
python -X utf8 tools/release.py --version 1.0                # full gate + xdelta3 patch + verify + release zip
```

See [disc layout and rebuild notes](docs/re/disc.md) for the archive and ISO9660/UDF format.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & Licence

- **Fonts:** ParaType PT Serif (Regular and Bold) and Almendra Bold (SIL Open Font License 1.1; see [docs/fonts.md](docs/fonts.md)).
- **Tools:** mkps2iso, armips, xdelta3, PCSX2.
- **Licence:** Tools and English translation: MIT. The original Japanese text in `script/` is Spike's and is included
  only so the translation can be checked against it. Elvandia Story is (c) 2007 Spike; this project is not affiliated
  with them. Unofficial fan translation; do not share pre-patched ROMs or ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections are very welcome.
