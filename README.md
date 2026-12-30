# Elvandia Story English translation

Unofficial English fan translation of **Elvandia Story** (エルヴァンディアストーリー, PlayStation 2, Spike, 2007): the
source text and tools that build the patch. Work in progress; there is no release yet.

**Just want to play?** When a patch is out it will be in [Releases](../../releases); follow its README. This repository
holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, items, skills, system messages | Not started |
| Title screen, logos, graphics with text | Not started |
| Songs, voiced lines, credits roll | Not started |

Progress: [docs/status.md](docs/status.md).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (from phase 4). Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game (SLPM-66585), copied to `rom/Elvandia Story (Japan).iso`:

- size 3,714,514,944 bytes
- CRC32 `F8DCC26F`
- MD5 `904e2647b4fda4f0a1dc49753005f956`
- SHA-1 `34c73a4259d87b899bfac23539e7053120e520eb`

```sh
git clone https://github.com/mtlgames/elvandia-story-en
cd elvandia-story-en
git config core.hooksPath tools/hooks
python -X utf8 tools/check_rom.py                      # is this the supported dump?
python -X utf8 tools/check.py                          # tests + text lint
```

The build command is added with the identity build (phase 3).

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Spike's and is included only so the
translation can be checked against it. Elvandia Story is (c) Spike; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
