#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify the Arabic title graphic actually lives in the built ROM."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
EXTRACT = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'verify_title.bp')
DEC = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'verify_title.ct')
EXPECT = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1_ar.ct')
TOOL = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'
OFF, SIZE = 0xA28028, 9144


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data = open(ROM, 'rb').read()[OFF:OFF + SIZE]
    open(EXTRACT, 'wb').write(data)
    subprocess.run(['dotnet', TOOL, '-d', EXTRACT, DEC], check=True,
                   stdout=subprocess.DEVNULL)
    a, b = open(EXPECT, 'rb').read(), open(DEC, 'rb').read()
    print('expected', len(a), 'decompressed', len(b), 'identical', a == b)
    assert a == b, 'title graphic in ROM differs'
    print('TITLE IN-ROM PASS — Arabic title at 0x%X' % OFF)


if __name__ == '__main__':
    main()
