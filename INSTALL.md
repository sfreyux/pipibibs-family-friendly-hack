# Installation Instructions — Pipi & Bibis / Whoopee!! Family Friendly Patch

## Target ROM

This patch targets the standard **MAME / FinalBurn Neo parent romset** `pipibibs.zip` (*Pipi & Bibis / Whoopee!! (Z80 sound cpu, set 1)*).

| File inside `pipibibs.zip` | Size | Original CRC32 | Patch file |
| :--- | ---: | :--- | :--- |
| `tp025-1.bin` | 131,072 bytes | `b2ea8659` | `ips/pipibibs/pipibibs_family.tp025-1.ips` |
| `tp025-2.bin` | 131,072 bytes | `dc53b939` | `ips/pipibibs/pipibibs_family.tp025-2.ips` |

## RetroArch (FinalBurn Neo Core) — Recommended

1. Locate your RetroArch **System** directory (*Settings → Directory → System/BIOS*).
2. Extract the `ips/` folder from this archive directly into `<RetroArch>/system/fbneo/` so the resulting structure is:
   ```text
   <RetroArch>/system/fbneo/ips/pipibibs/
     ├── pipibibs_family.dat
     ├── pipibibs_family.tp025-1.ips
     └── pipibibs_family.tp025-2.ips
   ```
3. Launch your unmodified `pipibibs.zip` using the **FinalBurn Neo** core.
4. Open **Quick Menu → Core Options → IPS Patch** and select **Family Friendly (Skip Intermissions)**.
5. Return to the **Quick Menu** and select **Restart** for the patch to take effect.

> Your original `pipibibs.zip` remains untouched; FBNeo applies the IPS patches on the fly in memory.

## Manual Patching (Optional)

If you want to hard-patch the ROM files (e.g., for other emulators or FBNeo with *Allow patched romsets* enabled), apply `pipibibs_family.tp025-1.ips` to `tp025-1.bin` and `pipibibs_family.tp025-2.ips` to `tp025-2.bin` using **Flips (Floating IPS)**, **Lunar IPS**, or **Rom Patcher JS**.
