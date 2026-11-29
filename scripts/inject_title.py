#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""In-place inject the Arabic title graphic into the built ROM."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1_ar.ct')
COMP = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1_ar.bp')
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
TOOL = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'
OFF = 0xA28028
ORIG_SIZE = 9144


def main():
    subprocess.run(['dotnet', TOOL, '-c', CT, COMP], check=True,
                   stdout=subprocess.DEVNULL)
    data = open(COMP, 'rb').read()
    print('compressed', len(data), 'original', ORIG_SIZE)
    if len(data) > ORIG_SIZE:
        raise SystemExit('too large for in-place injection')
    rom = bytearray(open(ROM, 'rb').read())
    rom[OFF:OFF + ORIG_SIZE] = data.ljust(ORIG_SIZE, b'\x00')
    open(ROM, 'wb').write(rom)
    print('TITLE PASS — Arabic title injected in place at 0x%X' % OFF)


if __name__ == '__main__':
    main()
