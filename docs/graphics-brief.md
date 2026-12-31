# Graphics brief - chapter narration cards

Before each chapter the game scrolls a few lines of narration that are drawn as pictures. You transcribe the Japanese
from the pictures and translate it; `tools/gfx.py` renders the English in the original's place. Never edit `tools/`,
`script/`, `glossary.md` or the build, and don't run an emulator.

## Input
`work/gfx/orig/dmap_telop_<folder>_<chapter>_terop_a.png`, continued by `..._terop_b.png` where `work/tmp/gfx.txt` has a
line for it that isn't `dup of` (the others are blank). Open every picture with your image-reading tool. Folder 00 = common
chapters 2-6 and route S, 01 = route Y, 02 = route H. `dmap_telop_00_01_telop00.png` is the prologue (22 centred lines).
Read first: `glossary.md`, `docs/synopsis.md` and `docs/synopsis/<route>.md` (to check names and events, and not to give a
reveal away), the top of `docs/style-reference.md`.

## Output: `gfx/telop/<folder>.tsv`, written with your file-write tool
Header `name<TAB>jp<TAB>en`, then one row per chapter: name `<folder>_<chapter>` (`00_02`), the full Japanese (a + b
joined, no line breaks), the English as one running text. Plain ASCII: straight quotes, `...`, `--`.
For the prologue (`00_01`) separate paragraphs or lines of verse with ` / `; it holds at most 25 lines of ~60 characters.

## Style
The voice of a chronicle: past tense, measured, a little grave, no contractions. Accurate and complete. The scroll has
the Japanese's number of lines, each ~52 characters of English; the tool refuses more lines than the Japanese has.
Kanji you can't read with certainty: zoom (`python -X utf8 tools/skill.py sheet.py --help`), else report it.

## Check
`python -X utf8 tools/gfx.py telop/<folder>` must print the picture count without an error; then open three or four of
the results in `work/gfx/en/` and compare them with the originals.

## Report (only this)
Rows written; then `NEW TERM: jp -> en`, `UNSURE: name - note`.
