#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the relocated Bestiary archive inside the built ROM."""
import os
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
NEW = os.path.join(ROOT, 'build', 'recon', 'bp', 'verify_dec')
MOD = os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.mod')
TOOL = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'
BASE, N, ANCHOR, APPEND = 0x267940, 12, 0x2679A4, 0x0FD6000
SIZE_FIELD, OFFSET_FIELD = BASE + 4 + 16, BASE + 4 + 4 * N + 16
COMP = os.path.join(ROOT, 'build', 'recon', 'bp', 'verify_comp')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rom = open(ROM, 'rb').read()
    size = struct.unpack_from('<i', rom, SIZE_FIELD)[0]
    rel = struct.unpack_from('<I', rom, OFFSET_FIELD)[0]
    print('PF size', size, 'offset delta', rel, '->', hex(ANCHOR + rel))
    assert ANCHOR + rel == APPEND, 'bad relocated offset'
    assert size == os.path.getsize(os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.recomp'))
    open(COMP, 'wb').write(rom[APPEND:APPEND + size])
    subprocess.run(['dotnet', TOOL, '-d', COMP, NEW], check=True,
                   stdout=subprocess.DEVNULL)
    a, b = open(MOD, 'rb').read(), open(NEW, 'rb').read()
    print('decompressed', len(a), len(b), 'identical', a == b)
    assert a == b, 'relocated archive differs from injected archive'
    print('BESTIARY PASS — translated archive live at 0x%X' % APPEND)


if __name__ == '__main__':
    main()
