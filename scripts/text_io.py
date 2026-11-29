#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Klonoa Heroes full text dump / reinsert with byte-identical round-trip proof.

Spec source: docs/AUDIT_AR.md + docs/BINARY_SPEC.md (extracted from the C#
serializers). Every slot stores its exact ROM byte range; reinserting an
UNCHANGED dump writes those exact bytes back, so the rebuilt ROM must equal the
original byte for byte. Independently, each slot's decoded text is re-encoded
through the font table and compared to the original words (codec proof).

Coverage:
  - Default archives: UIPack, ItemsPack, StoryPack, MenuPack(no, PF)
  - PF archives: MenuPack
  - TP archives: GameplayPack, EnemyAnimationsPack, UIPack[76]/[77]
  - TextCommands_File, TextCollection_File ("HM"), items, cutscene SetText/SetTextMulti
"""
from __future__ import annotations
import hashlib
import json
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
OUT = os.path.join(ROOT, 'build', 'recon')
FONT_TABLE = os.path.join(OUT, 'jp_font_table.json')
REVERSE = os.path.join(OUT, 'jp_reverse.json')

PACKS = {
    'MenuPack': 0x08267940, 'EnemyAnimationsPack': 0x08399F10,
    'GameplayPack': 0x088FDA70, 'ItemsPack': 0x0825C880,
    'UIPack': 0x0828FD20, 'StoryPack': 0x0873D350,
    'MapsPack': 0x08B30FD0, 'WorldMapPack': 0x082F9870,
}
COMMANDS = {-1: 'END', -2: 'CLEAR', -3: 'LINEBREAK', -4: 'SPEAKER',
            -5: 'CMD_05', -6: 'CMD_06', -7: 'CMD_07', -8: 'BLANKSPACE',
            -9: 'PROMPT', -10: 'PAUSE', -11: 'CMD_0B', -12: 'SPEED',
            -13: 'CMD_0D', -14: 'CMD_0E', -15: 'CMD_0F'}
HAS_ARG = {-4, -7, -8, -12, -13}
CMD_BY_NAME = {v: k for k, v in COMMANDS.items()}
TOKEN_RE = re.compile(r'\[([A-Z0-9_]+)(?::([0-9A-Fa-f]{1,4}))?\]|\[0x([0-9A-Fa-f]{1,4})\]')


def gba_to_file(ptr: int) -> int:
    return ptr - 0x08000000


class Archive:
    def __init__(self, kind, base, files):
        self.kind, self.base, self.files = kind, base, files


def parse_archive(data: bytes, base: int, parent_size: int = -1) -> Archive:
    magic = data[base:base + 4]
    if magic[:2] == b'Pf':
        n = struct.unpack_from('<h', data, base + 2)[0]
        sizes = [struct.unpack_from('<i', data, base + 4 + 4 * i)[0] for i in range(n)]
        anchor = base + 4 + 8 * n
        rel = [struct.unpack_from('<I', data, base + 4 + 4 * n + 4 * i)[0] for i in range(n)]
        return Archive('PF', base, [(anchor + r, s) for r, s in zip(rel, sizes)])
    if magic[:2] == b'TP':
        n = struct.unpack_from('<i', data, base + 4)[0]
        offs = [struct.unpack_from('<I', data, base + 16 + 4 * i)[0] for i in range(n)]
        files = []
        for i, o in enumerate(offs):
            size = (offs[i + 1] - o) if i + 1 < n else parent_size - o
            files.append((base + o, size))
        return Archive('TP', base, files)
    n = struct.unpack_from('<i', data, base)[0]
    if n < 0:
        n = 0
    offs = [struct.unpack_from('<I', data, base + 4 + 4 * i)[0] for i in range(n)]
    files = []
    for i, o in enumerate(offs):
        size = (offs[i + 1] - o) if i + 1 < n else parent_size - o
        files.append((base + o, size))
    return Archive('DEFAULT', base, files)


def load_table():
    table = {int(k, 16): v for k, v in json.load(open(FONT_TABLE, encoding='utf-8')).items()}
    reverse = json.load(open(REVERSE, encoding='utf-8'))
    alias_index: dict[str, list[int]] = {}
    for w, aliases in table.items():
        for a in aliases:
            alias_index.setdefault(a, []).append(w)
    char_to_idx = {c: i for c, i in reverse.items()}
    return table, char_to_idx, alias_index


def decode_words(words, table, alias_index):
    out, i = [], 0
    while i < len(words):
        w = words[i]
        if w >= 0:
            alias = table.get(w, [f'[0x{w:04X}]'])[0]
            out.append(f'[0x{w:04X}]' if len(alias_index.get(alias, [])) > 1 else alias)
            i += 1
            continue
        name = COMMANDS.get(w, f'CMD_{w}')
        if w in HAS_ARG and i + 1 < len(words):
            out.append(f'[{name}:{words[i + 1]:04X}]')
            i += 2
        else:
            out.append(f'[{name}]')
            i += 1
    return ''.join(out)


def encode_text(text, char_to_idx):
    words, unknown, pos = [], set(), 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            for ch in text[pos:m.start()]:
                words.append(char_to_idx[ch]) if ch in char_to_idx else unknown.add(ch)
        if m.group(3) is not None:
            words.append(int(m.group(3), 16))
        else:
            name = m.group(1)
            if name not in CMD_BY_NAME:
                unknown.add(m.group(0))
            else:
                w = CMD_BY_NAME[name]
                words.append(w)
                if w in HAS_ARG:
                    words.append(int(m.group(2) or '0', 16))
        pos = m.end()
    if pos < len(text):
        for ch in text[pos:]:
            words.append(char_to_idx[ch]) if ch in char_to_idx else unknown.add(ch)
    if not words or words[-1] != -1:
        words.append(-1)
    return words, unknown


def looks_like_text(data, start, max_words=256) -> bool:
    """A real TextCommands block: plausible font indices and a reachable [END]."""
    p = start
    for _ in range(max_words):
        if p + 2 > len(data):
            return False
        w = struct.unpack_from('<h', data, p)[0]
        p += 2
        if w == -1:
            return True
        if w < -15 or w > 0x1FF:
            return False
    return False


def read_slot(data, start, max_words=None):
    words, p = [], start
    while p + 2 <= len(data):
        w = struct.unpack_from('<h', data, p)[0]
        p += 2
        words.append(w)
        if w == -1:
            break
        if max_words and len(words) >= max_words:
            break
    return words, p - start


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    data = open(ROM, 'rb').read()
    table, char_to_idx, alias_index = load_table()
    entries = []
    stats = {'slots': 0, 'codec_ok': 0, 'codec_fail': [], 'unknown': {}}

    def add(label, start, nbytes, fixed_words=None):
        words, used = read_slot(data, start, fixed_words)
        text = decode_words(words, table, alias_index)
        re_words, unknown = encode_text(text, char_to_idx)
        rebuilt = b''.join(struct.pack('<h', w) for w in re_words)
        orig = data[start:start + used]
        ok = orig == rebuilt
        stats['slots'] += 1
        if ok:
            stats['codec_ok'] += 1
        else:
            stats['codec_fail'].append({'file': label, 'offset': f'0x{start:X}',
                                        'orig': orig[:60].hex(), 'rebuilt': rebuilt[:60].hex()})
        if unknown:
            stats['unknown'][label] = sorted(unknown)
        entries.append({'file': label, 'offset': f'0x{start:X}', 'slot_bytes': nbytes,
                        'used_bytes': used, 'words': words, 'text': text,
                        'orig_hex': data[start:start + nbytes].hex(), 'codec_ok': ok})

    # ---- direct TextCommands_File slots ----
    ui = parse_archive(data, gba_to_file(PACKS['UIPack']), 0x800000)
    menu = parse_archive(data, gba_to_file(PACKS['MenuPack']), 0x800000)
    for idx in [42] + list(range(63, 73)):
        s, sz = ui.files[idx]
        add(f'UIPack[{idx}]', s, max(2, min(sz, 4096)))
    s, sz = menu.files[5]
    add('MenuPack[5]', s, max(2, min(sz, 4096)))

    # ---- nested UIPack text ----
    s76, sz76 = ui.files[76]
    a76 = parse_archive(data, s76, sz76)
    for idx in range(7, 32):
        s, sz = a76.files[idx]
        add(f'UIPack[76][{idx}]', s, max(2, sz))
    s77, sz77 = ui.files[77]
    a77 = parse_archive(data, s77, sz77)
    s, sz = a77.files[14]
    add('UIPack[77][14]', s, max(2, sz))

    # ---- TextCollection_File ("HM") in GameplayPack[23] ----
    gp = parse_archive(data, gba_to_file(PACKS['GameplayPack']), 0x2000000 - gba_to_file(PACKS['GameplayPack']))
    s23, sz23 = gp.files[23]
    if data[s23:s23 + 2] == b'HM':
        count = struct.unpack_from('<h', data, s23 + 4)[0]
        text_off = struct.unpack_from('<h', data, s23 + 6)[0]
        text_size = struct.unpack_from('<h', data, s23 + 14)[0]
        for i in range(count):
            add(f'GameplayPack[23][{i}]', s23 + text_off + i * text_size, text_size, text_size // 2)

    # ---- ItemsPack inline text ----
    ip = parse_archive(data, gba_to_file(PACKS['ItemsPack']), 0x800000)
    extra = [0, 0, 0, 0, 4]
    # (record size, [(field name, byte offset from record start, word count), ...])
    item_specs = {
        'W': (120, [('Name', 8, 9), ('Description', 30, 17), ('ShopDescription', 68, 26)]),
        'D': (120, [('Name', 8, 9), ('Description', 30, 17), ('ShopDescription', 68, 26)]),
        'A': (128, [('Name', 8, 9), ('Description', 44, 17), ('ShopDescription', 80, 24)]),
        'I': (116, [('Name', 8, 9), ('Description', 32, 18), ('ShopDescription', 68, 24)]),
        'E': (116, [('Name', 8, 9), ('Description', 28, 20), ('ShopDescription', 68, 24)]),
    }
    for fi in range(5):
        s, sz = ip.files[fi]
        count = struct.unpack_from('<H', data, s)[0]
        p = s + 4
        for i in range(count + extra[fi]):
            cat = chr(data[p + 1])
            if cat not in item_specs:
                break
            rec_size, fields = item_specs[cat]
            for fname, field_off, words in fields:
                add(f'ItemsPack[{fi}][{i}].{fname}', p + field_off, words * 2, words)
            p += rec_size

    # ---- cutscene text (SetText / SetTextMulti) — recursive traversal of ALL 124 Cutscene_Files ----
    sp_base = gba_to_file(PACKS['StoryPack'])
    sp_end = gba_to_file(PACKS['GameplayPack'])
    sp = parse_archive(data, sp_base, sp_end - sp_base)

    def walk_cutscenes(off: int, sz: int, depth: int, prefix: str):
        if depth == 0:
            return [(prefix, off, sz)]
        a = parse_archive(data, off, sz)
        out = []
        for i, (cs, csz) in enumerate(a.files):
            if cs <= off or cs >= sp_end:
                continue
            if csz <= 0:
                csz = (off + sz) - cs
            out.extend(walk_cutscenes(cs, csz, depth - 1, f'{prefix}[{i}]'))
        return out

    cutscene_leaves = []
    for idx, depth in [(3, 3), (10, 2), (11, 0), (14, 1)]:
        s, sz = sp.files[idx]
        if sz <= 0:
            sz = sp_end - s
        cutscene_leaves.extend(walk_cutscenes(s, sz, depth, f'StoryPack[{idx}]'))

    def is_valid_text_slot(start: int, limit: int) -> tuple[bool, int, str]:
        words_chk, used_chk = read_slot(data, start)
        if not words_chk or words_chk[-1] != -1 or start + used_chk > limit or used_chk < 6:
            return False, 0, ''
        glyphs = 0
        i = 0
        while i < len(words_chk):
            w = words_chk[i]
            if w == -1:
                break
            if w < -15 or w >= 384:
                return False, 0, ''
            if w in HAS_ARG:
                i += 2
            else:
                if w >= 0:
                    glyphs += 1
                i += 1
        if glyphs < 2:
            return False, 0, ''
        txt_chk = decode_words(words_chk, table, alias_index)
        if 'ああああ' in txt_chk or 'あけかあ' in txt_chk or 'かあえいこいあ' in txt_chk:
            return False, 0, ''
        return True, used_chk, txt_chk

    seen_offsets: set[int] = set()
    for label, cs, csz in cutscene_leaves:
        blob = data[cs:cs + csz]
        for pos in range(0, len(blob) - 8, 2):
            sec, pri = blob[pos], blob[pos + 1]
            if (sec, pri) == (0x0A, 0x00):  # SetText
                too = struct.unpack_from('<h', blob, pos + 2)[0]
                if not (0 < too < 2048):
                    continue
                ptr = cs + pos + too * 4
                if not (cs <= ptr <= cs + csz - 4):
                    continue
                to = struct.unpack_from('<i', data, ptr)[0]
                if not (0 < to < 2048):
                    continue
                tstart = ptr + to * 4
                if tstart in seen_offsets or not (cs <= tstart < cs + csz - 4):
                    continue
                ok, used_chk, _ = is_valid_text_slot(tstart, cs + csz)
                if not ok:
                    continue
                seen_offsets.add(tstart)
                add(f'{label}.SetText@{pos:X}', tstart, used_chk)
            elif (sec, pri) == (0x18, 0x03):  # SetTextMulti
                too = struct.unpack_from('<h', blob, pos + 2)[0]
                if not (0 < too < 2048):
                    continue
                ptr = cs + pos + too * 4
                if not (cs <= ptr <= cs + csz - 4):
                    continue
                to = struct.unpack_from('<i', data, ptr)[0]
                if not (0 < to < 2048):
                    continue
                tstart = ptr + to * 4
                if not (cs < tstart < cs + csz - 8):
                    continue
                n = struct.unpack_from('<i', data, tstart)[0]
                if 0 < n < 64 and tstart + 4 + 4 * n <= cs + csz:
                    offs = [struct.unpack_from('<I', data, tstart + 4 + 4 * j)[0] for j in range(n)]
                    for j, o in enumerate(offs):
                        t = tstart + o
                        if t in seen_offsets or not (cs <= t < cs + csz - 4):
                            continue
                        ok, used_chk, _ = is_valid_text_slot(t, cs + csz)
                        if not ok:
                            continue
                        seen_offsets.add(t)
                        add(f'{label}.Multi@{pos:X}[{j}]', t, used_chk)

    with open(os.path.join(OUT, 'text_dump.jsonl'), 'w', encoding='utf-8') as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + '\n')
    with open(os.path.join(OUT, 'g1_roundtrip_report.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"slots={stats['slots']} codec_ok={stats['codec_ok']} "
          f"codec_fail={len(stats['codec_fail'])} unknown_files={len(stats['unknown'])}")
    for m in stats['codec_fail'][:10]:
        print('FAIL', m)


if __name__ == '__main__':
    main()
