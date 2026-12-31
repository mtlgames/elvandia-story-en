# Elvandia Story (PS2) — English Translation Patch v{VERSION}

Unofficial English fan translation patch for **Elvandia Story** (エルヴァンディアストーリー, PlayStation 2, Spike, 2007, `SLPM-66585`).

**Do not share pre-patched ISOs.** You need your own clean dump of the original Japanese DVD-ROM.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (Common, True, Shine, and Dark routes; all 156 event/battle scripts) | Translated (100%) |
| Menus, items, weapons, armor, classes, Nicholas's Lab, Dictionary, system messages | Translated (100%) |
| Title screen, logo, menus, prompts, prologue scroll, and all chapter title cards (151 textures) | Translated (100%) |
| Voiced cutscenes (`m00`–`m11`) and ending staff roll (`s02`) | English subtitles & credits overlay (original Japanese voice audio preserved) |
| Name entry | N/A (protagonist name is fixed as Ashley) |

## Supported disc image (Redump)

Apply the `.xdelta` patch to an unmodified dump of `Elvandia Story (Japan).iso` (`SLPM-66585`, Redump):

- **Original ISO:** {BASE}
- **Patched ISO:** {PATCHED}

## How to patch

Using **Delta Patcher** (GUI) or **xdelta3** (CLI):

```sh
xdelta3 -d -s "Elvandia Story (Japan).iso" Elvandia_Story_EN_v{VERSION}.xdelta "Elvandia Story (English).iso"
```

## Emulator & boot notes

- **Tested in:** PCSX2 v2.8.2 (`pcsx2-headless` qa-3) with a Japanese PS2 BIOS (`ps2-0230j-20080220.bin`), Software GS renderer, no cheats, no texture packs.
- **Cold boot required:** Always cold-boot the patched ISO. Do not load savestates created on the Japanese disc or an earlier patch version (savestates carry old executable code and VRAM). Standard PS2 memory card saves (`.ps2`) work across builds.

## Style & known notes

- Japanese honorifics (`-san`, `-sama`, `-kun`, `-chan`, `-dono`) are kept with Western name order.
- Narrow table headers and shop tabs are horizontally condensed via proportional font scaling rather than abbreviated.
- During the ending staff roll (`s02`), the original Japanese video is scaled into the upper frame (`460x322`) so the English credits appear cleanly in the band below without modifying or redistributing video data.

## Credits & licence

- **Original game:** Elvandia Story (c) 2007 Spike. This project is unofficial and not affiliated with Spike or Spike Chunsoft.
- **Fonts:** ParaType PT Serif (Regular/Bold) and Almendra Bold, licensed under the SIL Open Font License 1.1.
- **Tools:** mkps2iso, armips, xdelta3, PCSX2.
- **Translation & engineering:** Produced with extensive AI assistance (Claude by Anthropic and Gemini by Google). Tools and English translation text are released under the MIT License; source repository at https://github.com/mtlgames/elvandia-story-en.
