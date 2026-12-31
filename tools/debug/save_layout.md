# Elvandia Story (`SLPM-66585`) Save File Layout

All findings below are **verified** from disassembly of `SLPM_665.85` (`0x0022E1B0`, `0x002333D8`, `0x0015EF88`, `0x00166268`, `0x0016FA00`, `0x0017C2AC`) and verified byte-for-byte against the game-written PS2 Memory Card `work/saves/base.ps2`.

## PS2 Memory Card Container

- Standard 8 MB Sony PS2 Memory Card (`16,384` pages × `528` bytes = `8,650,752` bytes; `512` data + `16` spare/ECC bytes per page, `2` pages/cluster = `1,024` B/cluster).
- Spare area: four 3-byte Sony PS2 Hamming ECC triplets covering `[0:128]`, `[128:256]`, `[256:384]`, `[384:512]` plus 4 zero bytes.
- Directory: `BISLPM-66585/`:
  - `BISLPM-66585-00`: Quick/Interrupt save slot (`33,524` bytes = `0x82F4`)
  - `BISLPM-66585-01` .. `BISLPM-66585-12`: 12 normal save slots (`33,524` bytes each)
  - `BISLPM-66585`: System/options file (`272` bytes)
  - `icon.sys` (`964` bytes), `game.ico` (`33,696` bytes)

## Save Slot File Header (`0x82F4` = 33,524 bytes)

| Offset | Size | Type | Description |
|---|---|---|---|
| `+0x00` | 4 | `u32` | **Checksum** (`0x002333D8`): bitwise NOT (`~crc & 0xFFFFFFFF`) of reflected CRC-16-CCITT (`poly = 0x8408`, `init = 0xFFFF`, table at `0x00407A38`) computed over bytes `[0x04 : 0x82F4]`. |
| `+0x04` | 4 | `u32` | Slot used flag (`0` = empty, `1` = populated). |
| `+0x08` | 4 | `u32` | Format magic/version: `0x0131F245`. |
| `+0x0C` | `0x82E8` | struct | Live game state buffer copied directly to/from EE RAM `0x0036A2E8`. |

## Game State Payload (`0x82E8` = 33,512 bytes, EE RAM `0x0036A2E8`)

| Payload offset | EE RAM | Size | Field |
|---|---|---|---|
| `+0x0000` | `0x0036A2E8` | `u32` | Play time in 60 fps frames |
| `+0x0004` | `0x0036A2EC` | `u8` | Ending clear bitmask (set by `staffroll` `0x00283358`) |
| `+0x0005` | `0x0036A2ED` | `u8` | Clear count / NG+ byte |
| `+0x0006` | `0x0036A2EE` | `u8` | Current chapter (`1..28`) |
| `+0x0007` | `0x0036A2EF` | `u8` | Current route (`0`=`K` Common, `1`=`S` True, `2`=`H` Shine, `3`=`Y` Dark) |
| `+0x0008` | `0x0036A2F0` | `u32` | Gold (`G`) |
| `+0x000C` | `0x0036A2F4` | `u32` | Resume map ID (`0` = World Map, `0xFFFFFFFF` = NG+ clear save, else mid-battle map ID) |
| `+0x0018` | `0x0036A300` | `u8[2]` | Next `(chapter, route)` |
| `+0x001A` | `0x0036A302` | `u8` | Difficulty |
| `+0x0020` | `0x0036A308` | `char[32]` | Chapter title (`SetChapterTitle`), shown on the slot card and the goals screen |
| `+0x0041` | `0x0036A329` | `u8` | Ashley's level (displayed on the Save/Load slot card; synced from unit 0 `+0x08` on save) |
| `+0x0144` | `0x0036A42C` | `0x2000` | Serialized Ratonga VM global flags (`0x23E2D0` / `0x23E618`) |
| `+0x6248` | `0x00370530` | `u32[2]` | Recruited party unit bitmask (`0x1663C0`) |
| `+0x62A8` | `0x00370590` | `34 × 0x58` | Party unit records (unit 0 = Ashley). Name pointers at `+0x00` are re-bound on load by `0x00166F10`. |
| `+0x7850` | `0x00371B38` | `250 × 3` | Item box (250 slots of `(category, item_id, uses/durability)`: `0`=empty, `1`/`5`=weapon, `2`=armor/shield, `3`=consumable) |
| `+0x7B40` | `0x00371E28` | `0x2C8` | Procurement / shop state (`0x16F240`) |
| `+0x7E08` | `0x003720F0` | `0x84` | Auxiliary shop/event records (`0x172CE8`) |
| `+0x7E8C` | `0x00372174` | `f32[6]` | World Map camera/cursor coordinates |
| `+0x7EA4` | `0x0037218C` | `u8[41]` | World Map node unlock states |

### Party Unit Record (`0x58` = 88 bytes, base `+0x62A8 + idx * 0x58`)

- `+0x00`: `u32 name_ptr` (re-bound on load)
- `+0x04`: `u8 unit_id`, `+0x05`: `u8 class_id`
- `+0x08`: `u8 level`, `+0x09`: `u8 max_hp`
- `+0x0A..+0x11`: `u8` stats (`STR`, `MAG`, `DEX`, `AGI`, `LUCK`, `DEF`, `MDEF`, `MOV`)
- `+0x12..+0x19`: `u8[8]` weapon ranks (`0`=`-`, `1`=`C`, `2`=`B`, `3`=`A`, `4`=`S`)
- `+0x1B`: `u8 cur_hp`
- `+0x38..+0x55`: `10 × 3`-byte equipped/carried item slots (`weapon`, `shield`, `armor`, `sub`, `6` bag slots)
