#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse `mgba -d` examiner output and assert the Arabic build is live."""
import re
import sys

text = open(sys.argv[1], encoding='utf-8', errors='replace').read()
lines = {}
for m in re.finditer(r'^(0x[0-9A-Fa-f]+):\s*([0-9A-Fa-f ]+)$', text, re.M):
    lines[int(m.group(1), 16)] = bytes.fromhex(m.group(2))

checks = {
    'title': (0x080000A0, b'KLONOAHEROES'),
    'VWF patch': (0x0802E84A, bytes.fromhex('044838f0c4fc0000')),
    'Font_0 CT header': (0x0829666C, b'CT'),
}
ok = True
for name, (addr, expected) in checks.items():
    data = lines.get(addr, b'')
    passed = data.startswith(expected)
    print(('PASS' if passed else 'FAIL'), name, addr, data[:16].hex())
    ok = ok and passed
if not ok:
    sys.exit(1)
print('RUNTIME PASS — live mGBA holds the Arabic build')
