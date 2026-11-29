#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inject translated Bestiary text by recompressing the archive and relocating it.

Uses the downloaded KlonoaBytePairEncoder (.NET 10) to rebuild the compressed
archive, appends it at 0x0FD6000, and updates MenuPack's PF table entry 4.
"""
from __future__ import annotations
import json
import os
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_render
from translate_ar import translate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.path.join(ROOT, 'build', 'recon', 'bestiary_dump.jsonl')
DEC = os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.dec')
MOD = os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.mod')
RECOMP = os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.recomp')
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
TOOL = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'

MENU_BASE = 0x267940
N = 12
ANCHOR = MENU_BASE + 4 + 8 * N
SIZE_FIELD = MENU_BASE + 4 + 4 * 4
OFFSET_FIELD = MENU_BASE + 4 + 4 * N + 4 * 4
APPEND = 0x0FD6000


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    entries = [json.loads(l) for l in open(DUMP, encoding='utf-8')]
    dec = bytearray(open(DEC, 'rb').read())
    changed = 0
    for e in entries:
        ar, ok = translate(e['text'])
        if not ok:
            continue
        words = arabic_render.encode(ar, strict=False)
        payload = b''.join(struct.pack('<h', w) for w in words)
        cap = min(e['used_bytes'], 4096)
        if len(payload) > cap:
            payload = payload[:cap]
        start = int(e['offset'], 16)
        dec[start:start + cap] = payload.ljust(cap, b'\x00')
        changed += 1
    with open(MOD, 'wb') as f:
        f.write(dec)

    subprocess.run(['dotnet', TOOL, '-c', MOD, RECOMP], check=True,
                   stdout=subprocess.DEVNULL)
    newdata = open(RECOMP, 'rb').read()
    print(f'translated={changed} recompressed={len(newdata)} bytes')

    rom = bytearray(open(ROM, 'rb').read())
    if APPEND + len(newdata) > len(rom):
        raise SystemExit('appended archive exceeds ROM')
    rom[APPEND:APPEND + len(newdata)] = newdata
    struct.pack_into('<i', rom, SIZE_FIELD, len(newdata))
    struct.pack_into('<I', rom, OFFSET_FIELD, APPEND - ANCHOR)
    with open(ROM, 'wb') as f:
        f.write(rom)
    print(f'relocated MenuPack[4] -> 0x{APPEND:X}, delta={APPEND - ANCHOR}')


if __name__ == '__main__':
    main()
