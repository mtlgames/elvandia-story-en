# Translator brief - Elvandia Story (PS2, 2007)

You translate part of the Japanese script of Elvandia Story into English for a fan patch. A tactical RPG in the Fire
Emblem mould: a sincere medieval war story about Ashley, a lord's son, with warm banter between friends, scheming
generals and some broad comedy. After chapter 6 it splits into three routes (S, H, Y).
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself: never a machine-translation library or script. Do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit, ~60 lines a call); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `glossary.md` - binding names, terms and style rules, with its last section.
3. `docs/synopsis.md` (first part), then for a dialogue batch `docs/synopsis/<route>.md`: Reveals, Relations and the
   chapters your batch covers; and `docs/voices/<route>.tsv`, the row of every speaker you translate. The route is the
   letter in the ids: `WS0008`, `fs0800` = S. Don't give a reveal away early.
   A `W...` file holds the scenes before **and after** the battle; the battle's own lines are the next `f...` ids.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. The id names the scene: `WS0008.12` is a world map scene of route S
chapter 8, `fs0800.40` the battle map after it, `elf.*` menus and tables, `name.*` nameplates. Lines are in story order:
use neighbours for context. `\n` in the Japanese is only its line wrap.
form: msg (dialogue) | banner (event notice) | title (chapter title) | clear, lose (win and defeat goals) | menu, short,
compare, tutorial, codex, memcard... (interface). limit is `characters per line x lines`, approximate (8 px a character).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`; the tool makes them typographic.
- msg: one running text, **no `\n`**: the tool wraps it to 3 lines of ~65 characters. Aim for 170 characters at most.
- Other boxes of more than one line: the tool wraps them too if you write no `\n`; write `\n` where separate items need
  their own line (goals: one per line, as in the Japanese). One-line boxes can't wrap: be concise, never cryptic.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id ID`.
A glossary complaint about a name you replaced by a pronoun on purpose: put the name back if the sentence still reads well.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Drop the outer 「」 of a spoken line: the nameplate shows the speaker. Inner quotes stay as "...".
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish:
  old men's じゃ/のう/わし ("eh?", "my boy", "I daresay"), rough men's ぜ/ねぇ/オレ ("ain't", "ya", "dammit", clipped
  grammar), feminine かしら/わよ/のね ("I wonder...", "you know"), whines and drawls (stretched words). A line any
  speaker could have said is a mistake.
- Stammers and broken-off speech stay ("も、申し訳" -> "I-I'm so sorry"). A lone 「…」 is `...`; 「？！」 is `!?`.
- Use names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep
  the meaning and report it as `LONG: id`.
- Honorifics stay: シャルル様 -> Charles-sama, テスさん -> Tess-san. Titles are translated: 陛下 Your Majesty, 殿下 Your
  Highness, 皇太子 Crown Prince, 〜公 Lord, 先生 (Weitz as sword teacher) Master Weitz, 将軍 General, 閣下 my lord/Your Excellency.
  In dialogue an honorific the English sentence drops with its name needs nothing.
- printf codes (`%s`, `%3d`, `%-4s`) and button icons (`@ 0`) are copied exactly, conversions in the same order. No a/an
  or plural s glued to a variable.
- The same Japanese gives the same English in menus.

## Consistency
Never edit `glossary.md`, `script/` or `tools/`. For a recurring name or term not in the glossary, pick a form, use it
consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
