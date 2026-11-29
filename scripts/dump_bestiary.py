#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump text from the BytePair-decompressed MenuPack.Bestiary archive.

Input: build/recon/bp/menu_4.dec (produced by KlonoaBytePairEncoder -d in Docker).
Each of the 96 entries is a Default archive; text lives at indices 2 and 4.
"""
from __future__ import annotations
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_io import parse_archive, load_table, decode_words, read_slot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEC = os.path.join(ROOT, 'build', 'recon', 'bp', 'menu_4.dec')
OUT = os.path.join(ROOT, 'build', 'recon', 'bestiary_dump.jsonl')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data = open(DEC, 'rb').read()
    table, char_to_idx, alias_index = load_table()
    outer = parse_archive(data, 0, len(data))
    entries = []
    n_text = 0
    for i, (start, size) in enumerate(outer.files):
        if size <= 8:
            continue
        inner = parse_archive(data, start, size)
        for idx in (2, 4):
            if idx >= len(inner.files):
                continue
            s, sz = inner.files[idx]
            if s <= 0 or sz <= 0 or s + 4 > len(data):
                continue
            words, used = read_slot(data, s, min(sz // 2, 256))
            if not words or words[-1] != -1:
                continue
            text = decode_words(words, table, alias_index)
            if not any('\u3040' <= c <= '\u30ff' for c in text):
                continue
            entries.append({'file': f'MenuPack.Bestiary[{i}][{idx}]', 'offset': f'0x{s:X}',
                            'words': words, 'text': text, 'used_bytes': used})
            n_text += 1
    with open(OUT, 'w', encoding='utf-8') as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + '\n')
    print(f'entries={len(outer.files)} text_slots={n_text}')
    for e in entries[:5]:
        print(e['file'], repr(e['text'][:70]))


if __name__ == '__main__':
    main()
