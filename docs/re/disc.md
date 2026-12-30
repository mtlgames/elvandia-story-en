# Disc layout and archives

Look at it with `python -X utf8 tools/disc.py ls|hex|text`. Read in phase 0, before any systematic recon.

## Disc (verified: read from the image)

DVD, ISO9660, 2048-byte sectors, 3,714,514,944 bytes. Whether it also has UDF descriptors: not checked.

| File | LBA | Bytes | Holds |
|---|---|---|---|
| `SLPM_665.85` | 324 | 3,735,016 | EE executable (ELF) |
| `DATA/ROOT` | 3194 | 16,384 | one file, `config.txt` |
| `DATA/SYSTEM` | 739120 | 1,294,336 | not looked at |
| `DATA/STATUS` | 700000 | 80,117,760 | first file is a TIM2 image |
| `DATA/DMAP` | 739752 | 901,300,224 | `chr`, `eff`, `ev`, `mag`, `map` ... directories; first file is a plain-text map list |
| `DATA/SOUND` | 1179840 | 798,834,688 | |
| `DATA/MOVIE` | 1569896 | 499,351,552 | |
| `DATA/MODULES` | 2825 | 753,664 | IOP modules |

Each `DATA/X` is a pair: `X.DAT` (contents) and `X.HED` (index). `DATA/SUBDIR.HED` lists the archive names, one per line.
Some LBAs are round numbers (700000), so the disc was laid out by hand. Whether the game opens files by name or by LBA: not checked.

## HED index

Record layout verified by parsing all seven: every one of the 6,778 file records has a 2048-aligned offset, and all but 5
end inside their DAT (DMAP 1, SOUND 1, MOVIE 2, MODULES 1; why is open). The two directory meanings below are guesses.
Directories include `ev` 732, `script` 169, `stitle` 5, `telop` 5, `title` 12, `battle` 438 (DMAP), `us` 4 (SYSTEM), `VOICE/jp` 121 (SOUND).

`u32 2` (version?), then 44-byte little-endian records:

| Offset | Field |
|---|---|
| +0 | u32 size in bytes (directory record: number of entries) |
| +4 | char[32] name |
| +36 | u32 Unix time (0 on directories) |
| +40 | u32 byte offset in the DAT (directory record: probably an index into the records) |

A directory's list starts with `..` and ends with a `--DirEnd--` record. No compression seen so far.

## Leads for phase 1

- **Text is probably plain Shift-JIS** (guess): `config.txt` and the first file of DMAP.DAT are commented text files. `DMAP/ev` (732 entries by its record) is the likely place for the story events.
- **Leftover language switch:** `config.txt` has a language-mode setting, `0:japanese 1:english 2:germany 3:france 4:spain 5:italy 6:korea`. Check what the ELF does with it.
- **Debug tool:** the DMAP map list names every map, test maps included (`000005 "ズーム戦闘確認用"`, `000100 "True route  1"` ...). This looks like the menu of a developer map select; look for the code that reads it.
