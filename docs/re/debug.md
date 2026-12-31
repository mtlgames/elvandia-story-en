# Debug tool, state machine, string viewer, and save editor (Phase 2)

All addresses below are **verified** against `SLPM_665.85` (from `rom.sha1`) via disassembly and live cold-boot PCSX2 (`pcsx2-headless` qa-2) runs.

## Top-level state machine (verified)

| EE RAM | Type | Meaning |
|---|---|---|
| `0x0046D508` (`-0x7FE8($gp)`) | `u32` | Top-level game mode (`set_game_mode` at `0x00100A38`): `0x28` (40) Title (`status/yotitle.c`), `0x2D` (45) World Map (`status/hiworldmap.c`), `0x0B` (11) Tactical Map/Event/Battle (`0x00108958`), `0x01`/`0x08` dev viewers |
| `0x0046D50C` (`-0x7FE4($gp)`) | `u32` | Mode sub-state. In Mode `0x0B`: `0`/`1` map load, `6` active map/event/battle (`0x00108B88`), `7` 3D combat (`0x00108D00`), `16` event skip (`0x00109DD8`), `17` movie, `18`/`19` mid-battle save/load |
| `0x004748AC` (`-0x0C44($gp)`) | `u32` | Copyright-logo-seen flag. Setting `1` when Title `tstate == 1` skips the Spike copyright card cleanly |
| `0x004748B0` (`-0x0C40($gp)`) | `u32` | Pointer to Title context (`title_ctx`): `+0x00` `tstate` (`10` load+movie, `15` load no-movie, `20` start intro movie, `31` Title idle, `0x7D0` Load, `0xBB8` Options, `0x2328` exit Title); `+0xB04` menu choice (`0` Continue, `1` Load, `2` New Game, `3` Options); `+0xB18` intro movie index (`0` = `s00.ipu`, `2` = `s02.ipu` Ending Staff Roll) |
| `0x0046FDD8` (`-0x5718($gp)`) | `u32` | Pointer to World Map context (`wmap_ctx`): `+0x00` `wstate` (`100` = World Map idle), `+0x04` flags (`bit 8` = input ready, `bit 16` = submenu dispatch enabled, `bits 0..3` = active submenu `3..11`), `+0xE4` selected town node ID |
| `0x0046DA7C` (`-0x7A74($gp)`) | `u32` | Mid-battle resume flag (set `0` on Mode `0x0B` entry for a fresh chapter start) |
| `0x0046F670` (`-0x5E80($gp)`) | `u32` | World Map loaded-from-save flag (`1` restores serialized Ratonga state from `0x0036A42C`; `0` starts `W%c%04d.rtb` fresh using route letters `KSHY` at `0x0046F678`) |
| `0x0046F3D0` / `0x0046F3DC` | `u8` / `u32` | Movie player (`0x00160D50`) prefix (`'s'`/`'m'`) and movie number (`0x02` = `movie/s02.ipu` Ending Staff Roll) |
| `0x0035AC60` | `u32` | Currently loaded map ID (`100` = Ch 1, `10900` = Dark Ch 9, `21000` = Shine Ch 10, `2800` = True Ch 28, `5` = zoom battle test) |
| `0x0037A8EC` | `u32` | Options bitfield (`bits 3..4` = dialogue text speed; `2` = instant) |

## Warp hooks (`tools/debug/warp.lua` & `tools/debug/scenes.tsv`)

- **Fast boot**: write `0x004748AC = 1` at `tstate == 1`, then rewrite `tstate` `10 -> 15` to skip the intro movie (`~467` frames to Title, `~647` frames to interactive World Map).
- **Title submenus (`0x0015FD94`)**: hook right after `0x00160258` and set `$v0 = 1` (Load) or `3` (Options).
- **World Map chapters (`0x0015FFC4`)**: hook right after `0x0015EF88` initializes New Game state and write chapter (`0x0036A2EE`), route (`0x0036A2EF`: `0=K`, `1=S`, `2=H`, `3=Y`), gold (`0x0036A2F0`), party recruit mask (`0x00370530`), and sample items (`0x00371B38`).
- **World Map submenus (`0x0017C0EC`)**: set `bit 16` (`0x00010000`) in `wmap_ctx + 4` and set `$v0` to the menu jump-table (`0x004461E0`) index: `1` Status/Party, `2` Nicholas's Lab/Codex, `3` Dictionary, `4` Options, `5` Save, `6` Load, `8` Item Adjust/Upgrade, `9` Weapon/Item Shop (with `wmap_ctx + 0xE4 = 1`).
- **Tactical maps & battles**: write `map_id` to `0x0036A2F4`, exit Title with `tctx+0xB04 = 1`, clear `0x0046DA7C = 0` on Mode `0x0B` entry. Pressing `START` after the first dialogue skips cleanly to the tactical battle map (`TURN 0`).
- **Ending Staff Roll**: at `tstate == 20`, set `tctx + 0xB18 = 2` so the native movie player plays `movie/s02.ipu`.
- **Opt-in cheats**: `--var GOD=1` (pins all 34 party units' current HP to max HP), `--var FAST=1` (instant text), `--var NOENC=1` (auto-skip opening event).

## String viewer (`tools/debug/strview.lua` & `tools/debug/strview.py`)

- **Hook 1 (`0x001622E8` `show_dialogue(speaker, body, 1, 1)`)**: replaces `$a1` (and optionally `$a0`) with scratch EE RAM pointers (`0x01F00000` speaker, `0x01F00100` body) populated from any TSV queue, logging `TEXT <id> f<frame>` for `textcover.py`.
- **Hook 2 (`0x00270720` inside Ratonga `msg` wait loop)**: right after `0x00162550` returns non-zero (box finished), resets `*(s0 + 0x14) = 0` and forces `$v0 = 0` (yield) while more strings remain in the queue. This replays **any number of arbitrary string IDs** sequentially on a single `msg` call from one cold boot (~60 frames per string; verified 5/5 crisp frames in `work/qa/strview_demo/sheet.png`).
- **Ready check**: waits for `*(u32*)(*(u32*)0x004748C8) == 0x190` (+40 settle frames for the box slide-in) before shooting `str_<id>.png` and pulsing `circle`.

## Marker build tours

- `python -X utf8 tools/build.py --marker` makes `build/elvandia_marker.iso`: every string shows its own code, filled to its box's limit. `python -X utf8 tools/marker.py 0K3` looks a code up.
- Its scene states are in `work/states_marker/` (the Warp command with `--rom build/elvandia_marker.iso --out work/states_marker`). A state holds the old code and text, so regenerate them after a build.
- `tools/debug/tour.py SCENE "circle down circle:120" --out DIR`: key presses from a scene, one shot each, as a contact sheet.
- `tools/debug/poke.lua`: sets memory or registers during a tour, for screens no warp opens.
- `tools/debug/put.lua`: the same behind a pointer. Screens it opened:
  - **Goals screen** (chapter title, win and lose goals): scene `ch2_battle_prep`, menu entry 5. The title is a save field, so set it with `save.py edit --title` or poke `0x36A308`; a script's win goal is the text at `[46ff68]+70` and `+91`.
  - **Procurement** (`status/hiobtain*.c`, battle prep menu): `ch2_battle_prep` with `WORD='46f708+4=0@40|46f708+0=1F4@40'`. Add `|470e60+7c=0@200|4711a8+14=2@200|4711a8+18=0@200|4711a8+0=64@200|470e60+0=258@200` for the result and the spoken reply (`+14` unit, `+18` kind of result).
  - **Memory card prompts**: `wmap_save` with `--memcard` and a file of 8,650,752 `FF` bytes.
- The speaker's nameplate only shows when `msg` and `evsprt` carry the same name, so `strview.py` hides it for any other speaker.
- `python -X utf8 tools/debug/boxshots.py work/qa/m4 --sheet DIR` picks each box's shot from logged tours and marks its limit in red. **Look at the sheets after changing a limit**: `tools/fit.py` can't tell that a limit is too wide.
- `tools/debug/drawlog.lua` logs every string drawn with its position; `tools/debug/drawn.py LOGS [--missing]` lists where each string went, or which were never seen.
- `tools/debug/eedis.py`: disassembles the executable by address, function or caller.
- **Class change** runs from the world map's item screen (scene `wmap_upgrade`), not in battle: the item context at `*(u32*)0x00471740` needs a level 10 unit at `+0xC90` and a grasseum (item `03 2E` or `03 2F`) at `+0xC94`, then state 6 at `+4`.

## Save editor (`tools/debug/save.py` & `tools/debug/save_layout.md`)

- Base game-written card captured in-game via World Map -> Save Menu: `work/saves/base.ps2` (`8,650,752` bytes = `16,384 × 528` bytes, `BISLPM-66585/BISLPM-66585-00..12`).
- Checksum (`0x002333D8`): `~CRC-16-CCITT(poly=0x8408, init=0xFFFF)` over bytes `[4 : 0x82F4]`, stored at `+0x00` (`u32`). Verified 13/13 slots on `base.ps2`.
- PS2 Memory Card ECC: 4 × 3-byte Sony PS2 Hamming ECC per 512-byte page recomputed on every modified page.
- Verified end-to-end: edited cards (`test_rich.ps2`, `test_max.ps2`) pass `save.py verify` and load cleanly in PCSX2 via `Title > START > Load > Slot 1` straight onto the World Map (`0x0046D508 == 0x2D`).
