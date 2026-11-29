#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inventory CT graphics files in Klonoa archives, one nesting level deep."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_io import parse_archive, gba_to_file

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
PACKS = {'MenuPack': 0x267940, 'GameplayPack': 0x8FDA70, 'UIPack': 0x28FD20,
         'StoryPack': 0x73D350, 'ItemsPack': 0x25C880}


def ct_info(data, off):
    if data[off:off + 2] != b'CT':
        return None
    w, h = struct.unpack_from('<HH', data, off + 2)
    bpp, pals = data[off + 6], data[off + 7]
    ts_len, = struct.unpack_from('<I', data, off + 16)
    return (w, h, bpp, pals, ts_len // (32 if bpp == 4 else 64))


def main():
    data = open(ROM, 'rb').read()
    rows = []
    for name, ptr in PACKS.items():
        base = ptr
        outer = parse_archive(data, base, 0x2000000 - base)
        for i, (start, size) in enumerate(outer.files):
            if start <= 0 or start >= len(data) or size <= 4:
                continue
            info = ct_info(data, start)
            if info:
                rows.append((name, str(i), start, size, info))
                continue
            # nested archive: detect Pf/TP or plain u32 count
            head = data[start:start + 4]
            if head[:2] in (b'Pf', b'TP') or (len(head) == 4 and struct.unpack('<I', head)[0] < 200):
                try:
                    inner = parse_archive(data, start, min(size, 0x100000))
                except Exception:
                    continue
                for j, (s2, sz2) in enumerate(inner.files):
                    if s2 <= 0 or s2 >= len(data):
                        continue
                    i2 = ct_info(data, s2)
                    if i2:
                        rows.append((name, f'{i}[{j}]', s2, sz2, i2))
    for r in rows:
        print(f'{r[0]:14} {r[1]:10} 0x{r[2]:07X} size={r[3]:7} w={r[4][0]:4} h={r[4][1]:4} bpp={r[4][2]} pals={r[4][3]} tiles={r[4][4]}')
    print('total CT files', len(rows))


if __name__ == '__main__':
    main()
