# Pipi & Bibis / Whoopee!! — Family Friendly Patch (FBNeo IPS)

A Motorola 68000 code patch for the Toaplan arcade game **Pipi & Bibis / Whoopee!!** (`pipibibs`) that completely removes all intermission and reward girl screens while keeping the original arcade gameplay **100% intact**.

Even with the built-in censorship jumper/DIP switch enabled, the original game still displays suggestive poses between stages and worlds, making it unsuitable for younger players. This patch makes the game safe to play with kids without altering level design, controls, scoring, or difficulty.

## Features

* **Skips world intro screens** before the first stage of each world.
* **Clean black background (`BG0`)** behind every stage map so no hidden image can ever be revealed.
* **100% faithful gameplay on bomb detonation:**
  * If the bomb timer reaches `0` while one or both players are still running toward the exit, the explosions propagate normally from the center of the screen (against a clean black background), preserving the original last-second escape window.
  * As soon as all active players reach the exit (or finish their death animation), the explosion sequence ends immediately.
* **Short Stage Clear transition:** plays the original *Stage Clear* jingle with a brief ~1.5 second pause (skippable with the action button) before moving straight to the next stage.
* **Skips full-body intermissions** between worlds (after clearing each 4th stage).
* **Clean Ending:** after clearing all 6 worlds (24 stages), skips the 6-girl ending gallery and animated ending sprites, going straight to the final bonus tally and high-score table.

## Target ROM

This patch targets the standard **MAME / FinalBurn Neo parent romset** `pipibibs.zip` (*Pipi & Bibis / Whoopee!! (Z80 sound cpu, set 1)*). **No copyrighted ROM files are included.**

| File inside `pipibibs.zip` | Size | Original CRC32 | Patch file |
| :--- | ---: | :--- | :--- |
| `tp025-1.bin` (68000 even bytes) | 131,072 bytes | `b2ea8659` | `pipibibs_family.tp025-1.ips` |
| `tp025-2.bin` (68000 odd bytes) | 131,072 bytes | `dc53b939` | `pipibibs_family.tp025-2.ips` |

## Installation (RetroArch — FinalBurn Neo Core)

1. Locate your RetroArch **System** directory (*Settings → Directory → System/BIOS*).
2. Create the folder `<RetroArch>/system/fbneo/ips/` if it does not exist.
3. Extract the `ips/pipibibs/` folder from the release archive into `<RetroArch>/system/fbneo/ips/` so the structure looks like:
   ```text
   <RetroArch>/system/fbneo/ips/pipibibs/
     ├── pipibibs_family.dat
     ├── pipibibs_family.tp025-1.ips
     └── pipibibs_family.tp025-2.ips
   ```
4. Launch your unmodified `pipibibs.zip` using the **FinalBurn Neo** core.
5. Open **Quick Menu → Core Options → IPS Patch** and select **Family Friendly (Skip Intermissions)**.
6. Return to the **Quick Menu** and select **Restart** for the patch to take effect.

> Your original `pipibibs.zip` remains untouched; FBNeo applies the IPS patches on the fly in memory.

### Manual Patching (Optional)

If you prefer hard-patching the ROM files (e.g. for other emulators or FBNeo with *Allow patched romsets* enabled), apply `pipibibs_family.tp025-1.ips` to `tp025-1.bin` and `pipibibs_family.tp025-2.ips` to `tp025-2.bin` using **Flips (Floating IPS)**, **Lunar IPS**, or **Rom Patcher JS**.

## Technical Summary (68000 Patch Map)

The Toaplan boot ROM checksum routine (`0x012B58`) is already disabled at the factory (`SUB.W D2,D2`), so no checksum adjustment is required. All modifications target Task 1 (`0x001744`), the game's stage/intermission state machine:

| 68000 Address | Change | Purpose |
| :--- | :--- | :--- |
| `0x0017BE–0x0017C7` | `BCLR #6,(1,A3); NOP; NOP` | Clear world-intro flag and skip State 2 world intro |
| `0x0018A4–0x0018CB` | VRAM clear loop (`BG0` `0x0000–0x03FF = 0`) + `BRA.S $0018F0` | Clear `BG0` to black instead of loading stage girl image |
| `0x00195E–0x001967` | `BSR.W $001AA0; NOP; NOP; NOP` | Hook State 1 explosion frame loop |
| `0x001AA0–0x001AD1` | Smart explosion-skip helper (in unused State 2 space) | Keep explosions running while `($080678 \| $0806D8) < 0` or `($08062A & 6) != 0`; jump to frame `0x200` once all players are done |
| `0x001A22`, `0x001A2A`, `0x001A50` | `#$02C0` → `#$025A` | Shorten post-jingle pause from 192 frames (~3.2s) to 90 frames (~1.5s, button-skippable) |
| `0x001A7C–0x001A99` | `CMPI.W #$18,D0; BCS.W $002218` + clean jump to State 4 (`0x001F6E`) | Skip full-body world intermissions and 6-girl ending gallery |
| `0x001FAA–0x001FAD` | `NOP; NOP` | Disable animated ending girl sprites (`0x003138`) |
