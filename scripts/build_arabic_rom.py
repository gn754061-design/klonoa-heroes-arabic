#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build build/KLONOA_AR_canary.gba: Arabic Font_0 + VWF patch + 5 canary strings."""
from __future__ import annotations
import json
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
OUT = os.path.join(ROOT, 'build', 'KLONOA_AR_canary.gba')
FONTS = os.path.join(ROOT, 'build', 'fonts')
DUMP = os.path.join(ROOT, 'build', 'recon', 'text_dump.jsonl')
FONT0_OFFSET = 0x29666C
VWF_FUNC_PATCH_ADDR = 0x002E84A
VWF_PTR_ADDR = 0x002E85C
APPEND_ADDR = 0x0FD5440
ROM_SIZE = 0x2000000

PATCH_BYTES = bytes.fromhex('0448 38f0 c4fc 0000'.replace(' ', ''))
NEW_FUNC = bytes.fromhex(
    '00B5 40B4 0449 2688 895d 6d18 0221 8a44 0248 40bc 00bd'.replace(' ', ''))

CANARY = [
    ('GameplayPack[23][1]', 'نعم'),                       # yes
    ('GameplayPack[23][2]', 'لا'),                        # no
    ('GameplayPack[23][0]', '١٢ ٣٤٥'),                    # numbers
    ('GameplayPack[23][7]', 'هيا بنا إلى المغامرة!'),      # short phrase
    ('GameplayPack[23][8]', 'أحسنت! واصل[END]'),           # exclamation + END token
]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data = bytearray(open(BASE, 'rb').read()) + bytearray(ROM_SIZE - os.path.getsize(BASE))

    # 1) replace Font_0 in place
    font = open(os.path.join(FONTS, 'ar_font0.bin'), 'rb').read()
    data[FONT0_OFFSET:FONT0_OFFSET + len(font)] = font

    # 2) VWF patch
    data[VWF_FUNC_PATCH_ADDR:VWF_FUNC_PATCH_ADDR + len(PATCH_BYTES)] = PATCH_BYTES
    struct.pack_into('<I', data, VWF_PTR_ADDR, (APPEND_ADDR + 0x08000000) | 1)
    p = APPEND_ADDR
    data[p:p + len(NEW_FUNC)] = NEW_FUNC
    p += len(NEW_FUNC)
    p += (-p) % 4
    struct.pack_into('<I', data, p, p + 12)       # width table pointer
    struct.pack_into('<I', data, p + 4, 0x3FF)    # max tile index
    widths = open(os.path.join(FONTS, 'vwf_widths.bin'), 'rb').read()
    struct.pack_into('<i', data, p + 8, len(widths))
    data[p + 12:p + 12 + len(widths)] = widths

    # 3) canary strings
    entries = {e['file']: e for e in
               (json.loads(l) for l in open(DUMP, encoding='utf-8'))}
    for label, text in CANARY:
        e = entries[label]
        words = arabic_render.encode(text, strict=False)
        payload = b''.join(struct.pack('<h', w) for w in words)
        start = int(e['offset'], 16)
        cap = min(e['slot_bytes'] or len(payload), 4096)
        payload = payload[:cap].ljust(cap, b'\x00')
        data[start:start + cap] = payload
        print(f'{label}: {text!r} -> {len(words)} words @0x{start:X}')

    with open(OUT, 'wb') as f:
        f.write(data)
    import hashlib
    print('saved', OUT, len(data), hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main()
