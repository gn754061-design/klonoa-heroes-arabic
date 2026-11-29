#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reinsert an UNCHANGED dump and prove the rebuilt ROM is byte-identical."""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
OUT = os.path.join(ROOT, 'build', 'recon', 'roundtrip.gba')
DUMP = os.path.join(ROOT, 'build', 'recon', 'text_dump.jsonl')
REPORT = os.path.join(ROOT, 'build', 'recon', 'g1_full_roundtrip.json')


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    shutil.copyfile(BASE, OUT)
    entries = [json.loads(line) for line in open(DUMP, encoding='utf-8')]
    with open(OUT, 'r+b') as f:
        for e in entries:
            f.seek(int(e['offset'], 16))
            f.write(bytes.fromhex(e['orig_hex']))
    base_hash, out_hash = sha256(BASE), sha256(OUT)
    report = {
        'base_sha256': base_hash,
        'rebuilt_sha256': out_hash,
        'identical': base_hash == out_hash,
        'slots_reinserted': len(entries),
        'gate': 'G1' if base_hash == out_hash else 'OPEN',
    }
    with open(REPORT, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
