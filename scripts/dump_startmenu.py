#!/usr/bin/env python3
"""Dump StartMenu sub-files (GameplayPack[24]) for decompression."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_io import parse_archive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = open(os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba'), 'rb').read()
gp = parse_archive(data, 0x8FDA70, 0x2000000 - 0x8FDA70)
s, sz = gp.files[24]
inner = parse_archive(data, s, sz)
out = os.path.join(ROOT, 'build', 'recon', 'startmenu')
os.makedirs(out, exist_ok=True)
for i in range(min(8, len(inner.files))):
    fs, fsz = inner.files[i]
    if fs <= 0 or fsz <= 0:
        continue
    open(os.path.join(out, f'sm_{i}.bin'), 'wb').write(data[fs:fs + fsz])
    print(i, hex(fs), fsz, data[fs:fs + 8].hex(' '))
