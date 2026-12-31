# Synopsis - Elvandia Story

Per route, with chapter summaries, Reveals and Relations: `docs/synopsis/S.md`, `H.md`, `Y.md` (route letter = the letter
in the script ids: `WS0008`, `fs0800`). Voices per character: `docs/style-reference.md` and `docs/voices/<route>.tsv`.
A `W...` file holds the scenes both before and after its chapter's battle; the battle's own lines are in `f...`.

## Who and what
- Two gods, Gwyn (light, a goddess: see Reveals) and Gialan (darkness), destroyed each other long ago; their shattered
  bodies became Glaesum, stones of light and dark power that people fight wars over.
- Elvandia is a league of city-states under King Goodwood III in the capital Lumen: Kastol (Lord Morden), Larpas (Lord
  Bluemantle). Kerasos is a neutral kingdom (King Leuschner). Genes is the northern kingdom that invades; its king has
  handed power to the mage Magdaf, who seeks the Glaesum. His aide is Gehring, his generals the Four Heavenly Kings.
- Ashley of Kastol serves Crown Prince Charles. They are twins; nobody in the common chapters knows (revealed in ch. 6).

## Common chapters
- K1 Ashley comes home to a feast; news arrives that Genes has taken Lumen. He slips away with Sachs; Stanley, Weitz and
  Lambant (sent by Morden) join; they beat Oswald, a Genes raider after Kastol's treasure.
- K2 Lumen is in ruins. Captain Valmont tells them the king is dead. They rescue Charles from the woodshed where he used
  to hide as a child; Droysen, the king's killer, lets them go.
- K3 On the way back the reformed bandit Blanc joins; they beat the bounty hunter Talichev.
- K4 Morden sends Ashley and Charles to win Larpas's help. At a convent the healer Tess joins; they beat the bandit
  queen Jarre. Stanley is smitten.
- K5 Starving Frollo joins. Bluemantle refuses talks: his daughter Emilia is held for ransom by Genes. Ashley goes in
  his place, masked, and frees her from Georp; the Morcego assassin Tringer silences Georp.
- K6 On a cliff road Tringer and Roderick ambush them, after Ashley and Charles. The route splits here: who lives
  differs per route.

# Story-pass chapters (tools/batches.py chapters)

## Common 1-3
scripts: rtb/WK0001.json rtb/fk0100.json rtb/WK0002.json rtb/fk0200.json rtb/WK0003.json rtb/fk0300.json
## Common 4-6
scripts: rtb/WK0004.json rtb/fk0400.json rtb/WK0005.json rtb/fk0500.json rtb/WK0006.json rtb/fk0600.json
## Route S 6-8
scripts: rtb/WS0006.json rtb/WS0007.json rtb/fs0700.json rtb/WS0008.json rtb/fs0800.json
## Route S 9-12
scripts: rtb/WS0009.json rtb/fs0900.json rtb/WS0010.json rtb/fs1000.json rtb/WS0011.json rtb/fs1100.json rtb/WS0012.json rtb/fs1200.json
## Route S 13-16
scripts: rtb/WS0013.json rtb/fs1300.json rtb/WS0014.json rtb/fs1400.json rtb/WS0015.json rtb/fs1500.json rtb/WS0016.json rtb/fs1600.json
## Route S 17-19
scripts: rtb/WS0017.json rtb/fs1700.json rtb/WS0018.json rtb/fs1800.json rtb/WS0019.json rtb/fs1900.json
## Route S 20-23
scripts: rtb/WS0020.json rtb/fs2000.json rtb/WS0021.json rtb/fs2100.json rtb/WS0022.json rtb/fs2200.json rtb/WS0023.json rtb/fs2300.json
## Route S 24-28
scripts: rtb/WS0024.json rtb/fs2400.json rtb/WS0025.json rtb/fs2500.json rtb/WS0026.json rtb/fs2600.json rtb/WS0027.json rtb/fs2700.json rtb/WS0028.json rtb/fs2800.json
## Route H 6-9
scripts: rtb/WH0006.json rtb/WH0007.json rtb/fh0700.json rtb/WH0008.json rtb/fh0800.json rtb/WH0009.json rtb/fh0900.json
## Route H 10-12
scripts: rtb/WH0010.json rtb/fh1000.json rtb/WH0011.json rtb/fh1100.json rtb/WH0012.json rtb/fh1200.json
## Route H 13-16
scripts: rtb/WH0013.json rtb/fh1300.json rtb/WH0014.json rtb/fh1400.json rtb/WH0015.json rtb/fh1500.json rtb/WH0016.json rtb/fh1600.json
## Route H 17-20
scripts: rtb/WH0017.json rtb/fh1700.json rtb/WH0018.json rtb/fh1800.json rtb/WH0019.json rtb/fh1900.json rtb/WH0020.json rtb/fh2000.json
## Route H 21-24
scripts: rtb/WH0021.json rtb/fh2100.json rtb/WH0022.json rtb/fh2200.json rtb/WH0023.json rtb/fh2300.json rtb/WH0024.json rtb/fh2400.json
## Route H 25-28
scripts: rtb/WH0025.json rtb/fh2500.json rtb/WH0026.json rtb/fh2600.json rtb/WH0027.json rtb/fh2700.json rtb/WH0028.json rtb/fh2800.json
## Route Y 6-9
scripts: rtb/WY0006.json rtb/WY0007.json rtb/fy0700.json rtb/WY0008.json rtb/fy0800.json rtb/WY0009.json rtb/fy0900.json
## Route Y 10-12
scripts: rtb/WY0010.json rtb/fy1000.json rtb/WY0011.json rtb/fy1100.json rtb/WY0012.json rtb/fy1200.json
## Route Y 13-16
scripts: rtb/WY0013.json rtb/fy1300.json rtb/WY0014.json rtb/fy1400.json rtb/WY0015.json rtb/fy1500.json rtb/WY0016.json rtb/fy1600.json
## Route Y 17-20
scripts: rtb/WY0017.json rtb/fy1700.json rtb/fy1710.json rtb/WY0018.json rtb/fy1800.json rtb/WY0019.json rtb/fy1900.json rtb/fy1910.json rtb/WY0020.json rtb/fy2000.json
## Route Y 21-23
scripts: rtb/WY0021.json rtb/fy2100.json rtb/WY0022.json rtb/fy2200.json rtb/WY0023.json rtb/fy2300.json
## Route Y 24-28
scripts: rtb/WY0024.json rtb/fy2400.json rtb/WY0025.json rtb/fy2500.json rtb/WY0026.json rtb/fy2600.json rtb/WY0027.json rtb/fy2700.json rtb/WY0028.json rtb/fy2800.json
## Free maps, menus and tables
scripts: rtb/ft*.json rtb/fz*.json names.json elf.json
