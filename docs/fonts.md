# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/PTSerif-Regular.ttf` | ParaType PT Serif Regular, from Google Fonts | OFL 1.1 (`fonts/PTSerif-OFL.txt`) | yes, as rendered glyphs | all English text: `tools/font.py` draws it into `system/eng.dat` and `eng_pro.dat` | rendered at 17 px into 20×20 cells; digits forced to 10 px |
| `fonts/PTSerif-Bold.ttf` | ParaType PT Serif Bold, from Google Fonts | OFL 1.1 (`fonts/PTSerif-OFL.txt`) | yes, as rendered pictures | `tools/gfx.py`: chapter title cards | none |
| `fonts/Almendra-Bold.ttf` | Almendra Bold, from Google Fonts | OFL 1.1 (`fonts/Almendra-OFL.txt`) | yes, as rendered pictures | `tools/gfx.py`: title menu and prompt buttons | none |
