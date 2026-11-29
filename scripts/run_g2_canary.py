#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build build/KLONOA_AR_canary.gba with the 5 G2 Canary sentences at 0x856D64.

5 G2 Canary types (per arabic-game-localization / gba-arabic-localization):
  1. Long Arabic dialogue (connecting letters + punctuation)
  2. Short choice / Yes-No (نعم / لا)
  3. Numbers embedded in Arabic text (BiDi check)
  4. Two-line dialogue with [LINEBREAK]
  5. Speaker + variable/character name
"""
from __future__ import annotations
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arabic_render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
OUT = os.path.join(ROOT, 'build', 'KLONOA_AR_canary.gba')
PROLOGUE_OFF = 0x856D64
PROLOGUE_CAP = 568

CANARY_TEXT = (
    'مرحبا يا كلونوا! الميدالية تلمع.[PROMPT][CLEAR]'
    'هل أنت مستعد للمغامرة؟[LINEBREAK]نعم / لا[PROMPT][CLEAR]'
    'لديك 12 زهرة و 350 قطعة ذهب![PROMPT][CLEAR]'
    'السطر الأول يظهر هنا بوضوح،[LINEBREAK]والسطر الثاني يظهر أسفله تماما.[PROMPT][CLEAR]'
    '[SPEAKER:0000]هيا بنا يا كلونوا نحو القرية![PROMPT][CLEAR][END]'
)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rom = bytearray(open(SRC, 'rb').read())
    words = arabic_render.encode(CANARY_TEXT, strict=False)
    payload = b''.join(struct.pack('<h', w) for w in words)
    print(f'canary bytes={len(payload)} / cap={PROLOGUE_CAP}')
    assert len(payload) <= PROLOGUE_CAP, f'canary overflow {len(payload)} > {PROLOGUE_CAP}'
    rom[PROLOGUE_OFF:PROLOGUE_OFF + PROLOGUE_CAP] = payload.ljust(PROLOGUE_CAP, b'\x00')
    open(OUT, 'wb').write(rom)
    print('Wrote', OUT)


if __name__ == '__main__':
    main()
