# Visual-QA reviewer brief - Elvandia Story (PS2, SLPM-66585)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 tools/skill.py sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 tools/skill.py inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible (except inside the shrunk upper original-video window of the ending staff roll `s02`, where English credits appear in the band below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- honorifics (`-san`, `-sama`, `-kun`, `-chan`, `-dono`) kept with Western name order (D1), and official/Wikipedia spellings in `glossary.md` (`Kastol`, `Lumen`, `Genes`, `Magdaf`, `Renée`);
- narrow table headers, shop tabs, and shared weapon-type labels (such as `Sword`/`Spear`/`Dagger` from the 32 px Unit List header table, also reused in the `Weapon level went up!` popup) condensed horizontally via font scale instead of abbreviated (D4), provided every letter is legible and nothing overlaps borders or neighboring text;
- original full-width ASCII labels left untouched (`PLAYER`, `ENEMY`, `OTHER`, `SIDE`, `TURN`, `NO DATA`, `CLEAR`, `VOICE`, `?????`) and original English art assets (`PLAYER TURN`, `MAP CLEAR !`, `GAME OVER`, `GLAESUM`, etc.);
- during the ending staff roll (`s02`), the original Japanese video shrunk into the upper frame (`460x322`) while the English credits appear in the black band below (intentional so the patch carries zero video data);
- title logo (`Elvandia Story`) with the Japanese katakana subtitle cleanly removed;
- the animated white feather/quill cursor at the right end of a highlighted menu/list row overlapping the last letter of the row or the first letter of the adjacent column (identical in the original Japanese game);
- the bottom key-help ticker scrolling continuously across the left and right edges of the screen (original continuous marquee behavior).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
