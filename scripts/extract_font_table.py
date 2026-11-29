#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract the default Japanese font table from AppConfig.cs into JSON.

The patcher's FontTable maps a 16-bit font index -> list of aliases (strings).
This script produces build/recon/jp_font_table.json:
  {"012": ["あ"], "0A2": ["０","0"], ...}
plus a reverse map char -> index (first alias wins) at build/recon/jp_reverse.json.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'KlonoaHeroesPatcher', 'src',
                   'KlonoaHeroesPatcher', 'App', 'AppConfig.cs')
OUT_DIR = os.path.join(ROOT, 'build', 'recon')

ENTRY_RE = re.compile(r'\[0x([0-9A-Fa-f]{3})\]\s*=\s*new string\[\]\s*\{([^}]*)\}')
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


def main():
    text = open(SRC, 'r', encoding='utf-8-sig').read()
    table = {}
    for m in ENTRY_RE.finditer(text):
        idx = int(m.group(1), 16)
        aliases = [s.replace('\\"', '"').replace('\\\\', '\\') for s in STR_RE.findall(m.group(2))]
        table[f'{idx:04X}'] = aliases
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, 'jp_font_table.json'), 'w', encoding='utf-8') as f:
        json.dump(table, f, ensure_ascii=False, indent=1)

    reverse = {}
    for key, aliases in table.items():
        idx = int(key, 16)
        for a in aliases:
            if len(a) == 1 and a not in reverse:
                reverse[a] = idx
    with open(os.path.join(OUT_DIR, 'jp_reverse.json'), 'w', encoding='utf-8') as f:
        json.dump(reverse, f, ensure_ascii=False, indent=1)
    print(f'entries={len(table)} chars={len(reverse)}')


if __name__ == '__main__':
    main()
