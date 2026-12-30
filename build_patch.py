#!/usr/bin/env python3
"""
Builds the FinalBurn Neo (RetroArch) IPS patch for Pipi & Bibis / Whoopee!! (pipibibs).

Usage:
    python3 build_patch.py /path/to/pipibibs.zip
"""
import argparse
import os
import sys
import zipfile
import zlib

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT_DIR = os.path.join(SCRIPT_DIR, "ips", "pipibibs")


def make_ips(orig: bytes, patched: bytes) -> bytes:
    assert len(orig) == len(patched)
    out = bytearray(b"PATCH")
    i = 0
    n = len(orig)
    while i < n:
        if orig[i] != patched[i]:
            start = i
            while i < n and (orig[i] != patched[i] or (i + 1 < n and orig[i + 1] != patched[i + 1])):
                i += 1
                if i - start >= 0xFFFF:
                    break
            while i > start and orig[i - 1] == patched[i - 1]:
                i -= 1
            chunk = patched[start:i]
            if start == 0x454F46:
                start -= 1
                chunk = patched[start:i]
            out += start.to_bytes(3, "big")
            out += len(chunk).to_bytes(2, "big")
            out += chunk
        else:
            i += 1
    out += b"EOF"
    return bytes(out)


def apply_ips(orig: bytes, ips: bytes) -> bytes:
    assert ips[:5] == b"PATCH"
    buf = bytearray(orig)
    pos = 5
    while True:
        if ips[pos:pos + 3] == b"EOF":
            break
        off = int.from_bytes(ips[pos:pos + 3], "big")
        pos += 3
        size = int.from_bytes(ips[pos:pos + 2], "big")
        pos += 2
        if size == 0:
            rle_len = int.from_bytes(ips[pos:pos + 2], "big")
            val = ips[pos + 2]
            pos += 3
            buf[off:off + rle_len] = bytes([val]) * rle_len
        else:
            buf[off:off + size] = ips[pos:pos + size]
            pos += size
    return bytes(buf)


def patch_bytes(rom: bytearray, addr: int, expected_hex: str, replacement_hex: str):
    exp = bytes.fromhex(expected_hex)
    rep = bytes.fromhex(replacement_hex)
    assert len(exp) == len(rep), f"Length mismatch at 0x{addr:06X}: {len(exp)} != {len(rep)}"
    cur = bytes(rom[addr:addr + len(exp)])
    assert cur == exp, f"Original bytes mismatch at 0x{addr:06X}: got {cur.hex()}, expected {exp.hex()}"
    rom[addr:addr + len(rep)] = rep


def build(src_zip: str, out_dir: str):
    with zipfile.ZipFile(src_zip, "r") as zf:
        orig_even = zf.read("tp025-1.bin")
        orig_odd = zf.read("tp025-2.bin")

    crc_even = zlib.crc32(orig_even) & 0xFFFFFFFF
    crc_odd = zlib.crc32(orig_odd) & 0xFFFFFFFF
    print(f"Original tp025-1.bin: {len(orig_even)} bytes, CRC32={crc_even:08x}")
    print(f"Original tp025-2.bin: {len(orig_odd)} bytes, CRC32={crc_odd:08x}")

    rom = bytearray(b for pair in zip(orig_even, orig_odd) for b in pair)

    # 1. Skip world intro screen before level 1 of each world (0x0017BE..0x0017C7)
    #    BTST #6,(1,A3); BNE.W $001A84  ->  BCLR #6,(1,A3); NOP; NOP
    patch_bytes(rom, 0x0017BE,
                "082b00060001 660002be",
                "08ab00060001 4e714e71")

    # 2. Clear BG0 VRAM (0x0000..0x03FF) to black instead of drawing girl image behind stage (0x0018A4..0x0018CB)
    #    MOVEQ #0,D0; LEA ($140004).L,A0; LEA ($14000D).L,A1; MOVE.W #$3FF,D2;
    #    MOVE.W #$0,(-4,A0); loop: BTST #0,(A1); BNE.S loop; MOVE.L D0,(A0); DBF D2,loop; BRA.S $0018F0; NOP
    patch_bytes(rom, 0x0018A4,
                "30390008064e 3200 34390019c028 41f900002840 0242001f 0c420018 6606 41e80030 600e 02420007",
                "7000 41f900140004 43f90014000d 343c03ff 317c0000fffc 08110000 66fa 2080 51cafff6 6026 4e71")

    # 3. Keep State 1 explosions active while any player is still running in the stage (100% faithful
    #    gameplay when timer hits 0), and jump immediately to frame 0x200 (Stage Clear jingle + short
    #    pause) as soon as all players have reached the exit or finished their death animation.
    # 3a. Hook 0x00195E..0x001967 -> BSR.W $001AA0; NOP; NOP; NOP
    patch_bytes(rom, 0x00195E,
                "7000 302d0004 526d0004",
                "61000140 4e71 4e71 4e71")

    # 3b. Shorten post-jingle pause from 192 frames (0x2C0, ~3.2s) to 90 frames (0x25A, ~1.5s, button-skippable)
    patch_bytes(rom, 0x001A22, "3b7c02c00004", "3b7c025a0004")
    patch_bytes(rom, 0x001A2A, "0c4002c0",     "0c40025a")
    patch_bytes(rom, 0x001A50, "3b7c02c00004", "3b7c025a0004")

    # 4. Skip full-body intermission between worlds AND 6-girl ending gallery (0x001A7C..0x001A99)
    #    CMPI.W #$18,D0; BCS.W $002218;
    #    BSR.W $00228A; ANDI.W #$60,(A3); MOVE.W #$C,(2,A5); CLR.L (8,A5); BRA.W $001F6E
    patch_bytes(rom, 0x001A7C,
                "02400003 66000796 302d0002 0240ffe3 00400008 3b400002 02810000003c",
                "0c400018 65000796 61000804 02530060 3b7c000c0002 42ad0008 600004d6")

    # 4b. Smart explosion-skip helper placed in dead State 2 code at 0x001AA0..0x001AD1 (50 bytes):
    #     MOVEQ #0,D0; MOVE.W (4,A5),D0; ADDQ.W #1,(4,A5); CMPI.W #$200,D0; BCC.S done;
    #     MOVE.W ($080678).L,D1; OR.W ($0806D8).L,D1; BMI.S done;
    #     MOVE.W (A3),D1; ANDI.W #$6,D1; BNE.S done;
    #     MOVE.W #$200,D0; MOVE.W #$201,(4,A5); done: RTS
    patch_bytes(rom, 0x001AA0,
                "30390019c028 0240001f 0c400018 6606 41e80030 600c 02400018 e248 c0fc0003 d1c0 08930000 43f90008066a 0c510003 6516",
                "7000 302d0004 526d0004 0c400200 6420 323900080678 8279000806d8 6b12 3213 02410006 660a 303c0200 3b7c02010004 4e75")

    # 5. Disable animated ending girl sprites in State 4 (0x001FAA: BSR.W $003138 -> NOP; NOP)
    patch_bytes(rom, 0x001FAA,
                "6100118c",
                "4e714e71")

    patched_even = bytes(rom[0::2])
    patched_odd = bytes(rom[1::2])

    ips_even = make_ips(orig_even, patched_even)
    ips_odd = make_ips(orig_odd, patched_odd)

    assert apply_ips(orig_even, ips_even) == patched_even, "IPS round-trip failed for tp025-1.bin"
    assert apply_ips(orig_odd, ips_odd) == patched_odd, "IPS round-trip failed for tp025-2.bin"

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "pipibibs_family.tp025-1.ips"), "wb") as f:
        f.write(ips_even)
    with open(os.path.join(out_dir, "pipibibs_family.tp025-2.ips"), "wb") as f:
        f.write(ips_odd)

    dat_content = (
        f"tp025-1.bin pipibibs_family.tp025-1.ips CRC({crc_even:08x})\n"
        f"tp025-2.bin pipibibs_family.tp025-2.ips CRC({crc_odd:08x})\n"
        "\n"
        "[en_US]\n"
        "Family Friendly (Skip Intermissions)\n"
        "Skips all girl intermission screens (world intros, between stages, between worlds, and ending) keeping a short Stage Clear jingle.\n"
        "\n"
        "[it_IT]\n"
        "Family Friendly (Salta Intermezzi)\n"
        "Salta tutte le schermate con le ragazze (intro mondi, tra livelli, tra mondi e finale) mantenendo un breve jingle di fine livello.\n"
    )
    with open(os.path.join(out_dir, "pipibibs_family.dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dat_content)

    print(f"Generated IPS files in {out_dir}:")
    print(f"  pipibibs_family.tp025-1.ips ({len(ips_even)} bytes)")
    print(f"  pipibibs_family.tp025-2.ips ({len(ips_odd)} bytes)")
    print(f"  pipibibs_family.dat ({len(dat_content)} bytes)")
    print("IPS round-trip verification: PASSED!")


def main():
    parser = argparse.ArgumentParser(description="Build Pipi & Bibis Family Friendly FBNeo IPS patch.")
    parser.add_argument("rom_zip", help="Path to the original pipibibs.zip parent romset.")
    parser.add_argument("-o", "--out-dir", default=DEFAULT_OUT_DIR, help="Output directory for IPS/DAT files.")
    args = parser.parse_args()
    if not os.path.isfile(args.rom_zip):
        print(f"Error: ROM archive not found: {args.rom_zip}", file=sys.stderr)
        sys.exit(1)
    build(args.rom_zip, args.out_dir)


if __name__ == "__main__":
    main()
