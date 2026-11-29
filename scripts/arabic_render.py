#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Klonoa Heroes Arabic rendering layer.

Input : Arabic text with embedded Klonoa control codes, e.g.
        "مرحباً يا [SPEAKER:1]لوكا[END]"
Output: list of signed 16-bit words ready for TextCommands serialization:
        font indices (>= 0) and command words (< 0) with their hex arguments.

Pipeline (order matters):
  1. protect control codes
  2. reshape Arabic (isolated/initial/medial/final + lam-alef)
  3. BiDi visual reorder (RTL base)
  4. map each visual character to a font index
  5. post-write validation (no unknown chars, no lost codes)

The glyph map is generated in G2 by build_arabic_font.py and lives at
build/fonts/glyph_map.json as {"<char>": <font index>}.
"""
from __future__ import annotations
import json
import os
import re
import sys
import arabic_reshaper
from bidi.algorithm import get_display

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLYPH_MAP_PATH = os.path.join(ROOT, 'build', 'fonts', 'glyph_map.json')

# Exact command table from docs/AUDIT_AR.md (TextCommand.cs:28-46).
# Value is the signed short written to ROM; ARG=hex short follows when True.
COMMANDS: dict[str, tuple[int, bool]] = {
    'END':        (-1, False),
    'CLEAR':      (-2, False),
    'LINEBREAK':  (-3, False),
    'SPEAKER':    (-4, True),
    'CMD_05':     (-5, False),
    'CMD_06':     (-6, False),
    'CMD_07':     (-7, True),
    'BLANKSPACE': (-8, True),
    'PROMPT':     (-9, False),
    'PAUSE':      (-10, False),
    'CMD_0B':     (-11, False),
    'SPEED':      (-12, True),
    'CMD_0D':     (-13, True),
    'CMD_0E':     (-14, False),
    'CMD_0F':     (-15, False),
}
# Tokens that are font indices written directly: [0x0042]
DIRECT_INDEX_RE = re.compile(r'\[0x([0-9A-Fa-f]{1,4})\]')
CODE_RE = re.compile(
    r'\[(?:' + '|'.join(re.escape(k) for k in sorted(COMMANDS, key=len, reverse=True)) +
    r')(?::[0-9A-Fa-f]+)?\]|\[0x[0-9A-Fa-f]{1,4}\]'
)

RESHAPER = arabic_reshaper.ArabicReshaper({
    'delete_harakat': True,
    'delete_tatweel': True,
    'support_zwj': True,
    'support_ligatures': True,
    'shift_harakat_position': False,
})

# Arabic-Indic digits -> Western (font has fullwidth+ASCII digit aliases).
AR_DIGIT_TRANS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PUNCT_TRANS = str.maketrans({'«': '"', '»': '"', '“': '"', '”': '"',
                             '‘': "'", '’': "'", '–': '-', '—': '-',
                             '…': '...', 'ـ': '', '،': '،', '؟': '؟'})

_glyph_map: dict[str, int] | None = None
_unknown: set[str] = set()


def load_map(path: str = GLYPH_MAP_PATH) -> dict[str, int]:
    global _glyph_map, _unknown
    if _glyph_map is None:
        with open(path, 'r', encoding='utf-8') as f:
            _glyph_map = json.load(f)
        _unknown = set()
    return _glyph_map


def has_arabic(s: str) -> bool:
    return any('\u0600' <= c <= '\u06FF' or '\uFB50' <= c <= '\uFEFF' for c in s)


def _char_to_index(ch: str) -> int | None:
    load_map()
    if ch in _glyph_map:
        return _glyph_map[ch]
    # Graceful fallbacks: normalize digits/punctuation, try bare char.
    norm = ch.translate(AR_DIGIT_TRANS).translate(PUNCT_TRANS)
    if norm in _glyph_map:
        return _glyph_map[norm]
    if ch == ' ':
        return _glyph_map.get(' ')
    _unknown.add(ch)
    return None


def _code_word(token: str) -> list[int]:
    if token.startswith('[0x'):
        return [int(token[3:-1], 16)]
    body = token[1:-1]
    name, _, arg = body.partition(':')
    value, has_arg = COMMANDS[name.upper()]
    out = [value]
    if has_arg:
        if not arg:
            raise ValueError(f'command {name} needs a hex argument')
        out.append(int(arg, 16))
    return out


def _reorder_speakers_rtl(text: str) -> str:
    """Fix RTL visual ordering within each dialogue line:
    1. Move inline [PAUSE] tokens splitting Arabic text to the end of the line so
       both halves shape and read right-to-left in natural order (not backwards LTR).
    2. Move inline [SPEAKER:XXXX] tokens to the RIGHT end of their Arabic line so
       the speaker nameplate (with ':') appears on the right side of the dialogue.
    """
    seg_re = re.compile(r'(\[(?:LINEBREAK|PROMPT|CLEAR|END)\])')
    segs = seg_re.split(text)
    out = []
    spk_re = re.compile(r'(\[SPEAKER:[0-9A-Fa-f]+\])')
    pause_re = re.compile(r'\[PAUSE\]')
    for seg in segs:
        if not seg or seg_re.fullmatch(seg):
            out.append(seg)
            continue
        if has_arabic(seg):
            # 1. Extract inline [PAUSE] tokens and move them to end of line
            pauses = pause_re.findall(seg)
            if pauses:
                seg_no_p = pause_re.sub(' ', seg)
                seg_no_p = re.sub(r' {2,}', ' ', seg_no_p).strip()
            else:
                seg_no_p = seg
            # 2. Move [SPEAKER:XXXX] to the right end of the line
            m = spk_re.search(seg_no_p)
            if m:
                spk = m.group(1)
                body = (seg_no_p[:m.start()] + ' ' + seg_no_p[m.end():]).strip()
                body = re.sub(r' {2,}', ' ', body)
                rebuilt = f'{body} {spk}' if body else spk
            else:
                rebuilt = seg_no_p
            if pauses:
                rebuilt += ''.join(pauses)
            out.append(rebuilt)
        else:
            out.append(seg)
    return ''.join(out)


def encode(text: str, *, strict: bool = True, rtl_speaker: bool = True) -> list[int]:
    """Return the 16-bit word sequence for one text slot, including [END]."""
    global _unknown
    _unknown = set()
    load_map()
    if rtl_speaker:
        text = _reorder_speakers_rtl(text)

    # Split control codes from text runs; BiDi reordering runs per text run.
    parts: list[tuple[str, str]] = []
    pos = 0
    for m in CODE_RE.finditer(text):
        if m.start() > pos:
            parts.append(('TEXT', text[pos:m.start()]))
        parts.append(('CODE', m.group(0)))
        pos = m.end()
    if pos < len(text):
        parts.append(('TEXT', text[pos:]))

    words: list[int] = []
    for kind, val in parts:
        if kind == 'CODE':
            words.extend(_code_word(val))
            continue
        seg = val.translate(AR_DIGIT_TRANS).translate(PUNCT_TRANS)
        if has_arabic(seg):
            seg = get_display(RESHAPER.reshape(seg), base_dir='R')
        for ch in seg:
            idx = _char_to_index(ch)
            if idx is None:
                continue
            if idx < 0 or idx > 0x7FFF:
                raise ValueError(f'font index out of range: {idx}')
            words.append(idx)

    if strict and _unknown:
        raise ValueError('unmapped characters: ' + ' '.join(f'U+{ord(c):04X}' for c in sorted(_unknown)))
    if not words or words[-1] != -1:
        words.append(-1)   # [END] is mandatory
    return words


def decode(words: list[int], *, reverse_map: dict[int, str] | None = None) -> str:
    """Debug helper: turn words back into a readable token string."""
    if reverse_map is None:
        load_map()
        reverse_map = {v: k for k, v in _glyph_map.items()}
    out = []
    i = 0
    while i < len(words):
        w = words[i]
        if w >= 0:
            out.append(reverse_map.get(w, f'[0x{w:04X}]'))
            i += 1
            continue
        name = next((k for k, (v, _) in COMMANDS.items() if v == w), f'CMD_{w}')
        has_arg = COMMANDS.get(name, (0, False))[1]
        if has_arg and i + 1 < len(words):
            out.append(f'[{name}:{words[i + 1]:X}]')
            i += 2
        else:
            out.append(f'[{name}]')
            i += 1
    return ''.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for line in ['مرحباً يا لوكا!', 'نعم / لا', '12 زهرة', '[CLEAR]هيا بنا[PROMPT][END]']:
        try:
            w = encode(line, strict=False)
            print(line, '->', w, '->', decode(w))
        except Exception as e:
            print(line, '-> ERROR', e)
