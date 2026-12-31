# Playtester brief - Elvandia Story (PS2, SLPM-66585)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/elvandia_en.iso`), a session dir of your own, and a goal (e.g. "play from New Game through Chapter 1 dialogue, battle prep, and the first battle turns"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` (generated on the exact same build) to start near the scene. A savestate from an older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (specified in your dispatch, default 40 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names (read `glossary.md` before judging names).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
Run `play.py` via `tools/skill.py`:
```
python -X utf8 tools/skill.py play.py SESSION --rom build/elvandia_en.iso --wait 600   # once: cold boot (or + --sav FILE / --state FILE)
python -X utf8 tools/skill.py play.py SESSION circle                                   # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION down circle --gap 25 --wait 60           # move cursor, confirm
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 60 # cutscene: several pages, sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                                 # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (and contact sheet paths first when `--every` is used). Read those PNGs with your file-read tool, then decide the next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- Do not pipe `play.py` through `tail`/`head`. Run it directly.
- PS2 buttons: `circle`, `cross`, `triangle`, `square`, `start`, `select`, `up`, `down`, `left`, `right`, `l1`, `r1`, `l2`, `r2`.
- **Japanese PS2 confirm/cancel:** `circle` confirms/advances dialogue; `cross` cancels/backs out; `triangle` opens unit status or auxiliary menus; `start` skips movies/cutscenes or opens the battle system menu; `select` toggles overlays/help where supported.
- One to four presses per call. Batch presses only on a screen you understand (e.g. advancing dialogue pages or moving through a known menu); on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types completes the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 120` to `--gap 180` and `--every 45` or `--every 60` so every page is readable in a contact sheet. Read all printed sheets.
- `--back` then a replay reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `circle`, `start`, then `--back` and take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (except inside the shrunk upper original-video frame of the ending staff roll `s02`, where English credits appear in the black band below);
- garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where text belongs;
- English that reads wrong: typos, a name that differs from `glossary.md` (note: D1 keeps honorifics `-san`/`-sama`/`-kun`/`-chan`/`-dono` with Western name order; D9 official spellings `Kastol`, `Lumen`, `Genes`, `Magdaf`, `Renée`), a menu label that doesn't say what the option does (check by choosing it), a choice whose answer doesn't match the question;
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

Standing non-bugs (do NOT report these):
- Narrow table headers, shop tabs, and shared weapon-type labels horizontally condensed via font scale instead of abbreviated (D4), as long as every letter is legible and nothing overlaps borders or neighboring text.
- Original full-width ASCII labels left untouched (`PLAYER`, `ENEMY`, `OTHER`, `SIDE`, `TURN`, `NO DATA`, `CLEAR`, `VOICE`, `?????`) and original English art assets (`PLAYER TURN`, `MAP CLEAR !`, `GAME OVER`, `GLAESUM`).
- The animated white feather/quill cursor at the right end of a highlighted menu/list row overlapping the last letter of the row or adjacent column (identical in the original Japanese game).
- The bottom key-help ticker scrolling continuously across the left and right edges of the screen.

## Genre notes (Elvandia Story — PS2 tactical SRPG)
- **Title screen:** Wait for "PRESS START BUTTON", press `start` to open the title menu (`New Game`, `Continue`, `Options`, `Gallery` when unlocked). Move with `up`/`down`, confirm with `circle`.
- **Prologue & Chapter intros:** After `New Game`, an animated narration scroll (`telop00.tm2`) plays automatically, followed by the Chapter 1 title card and opening dialogue.
- **World Map hub:** Move between map nodes with `up`/`down`/`left`/`right` (or open the World Map menu with `triangle` / `square` / `circle` depending on node). World Map menus include Party/Status, Nicholas's Lab (Lore/Gods), Dictionary, Options, Save, Item Box/Upgrade, and Weapon Shop (on town nodes). Open each submenu and check at least one entry/article/item.
- **Battle Prep & Tactical Map:** Battle Prep lets you inspect Goals/Victory conditions, Unit List, Formation/Sortie, Equip/Items, and Start Battle (`Battle Start` / `Sortie`). On the tactical map, `circle` on an allied unit opens its action menu (`Move`, `Attack`, `Item`, `Wait`, etc.), `triangle` on a unit opens its detailed Status sheet, and `circle` on an empty tile opens the Battle Map menu (`End Turn`, `Save`, `Options`, `Retreat`, etc.).
- **Ending staff roll (`s02`):** The original Japanese video is shrunk into the upper frame (`460x322`) while English credits appear in the black band below; check readability and timing of the English credits.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.p2s`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it (`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage, wrong name), `wording` (reads badly, misleading).
If you found no issues, write `None.` under Issues.
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
