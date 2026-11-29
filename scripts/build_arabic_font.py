#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build pixel-pure Rooyin Arabic Font_0 (8x16), Font_1 (8x8), and Font_2 (8x16).

Uses assets/rooyin_render.txt (132 hand-verified 1-bit pixel-art Arabic presentation
forms including isolated & final Lam-Alef ligatures FEFB/FEFC, FEF7/FEF8, FEF9/FEFA,
FEF5/FEF6) so every dot, hamza, and baseline connector is 100% razor-sharp on GBA.

Produces:
  build/fonts/ar_font0.bin      Font_0 CT (24768 bytes, offset 0x29666C)
  build/fonts/ar_font1.bin      Font_1 CT (8384 bytes, offset 0x29C72C)
  build/fonts/ar_font2.bin      Font_2 CT (24640 bytes, offset 0x29E7EC)
  build/fonts/glyph_map.json    character -> font index
  build/fonts/vwf_widths.bin    384-byte VWF width table
  build/fonts/ar_font_preview.png
"""
from __future__ import annotations
import json
import math
import os
import struct
import sys
import unicodedata

import arabic_reshaper
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'fonts')
ROM = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
ROOYIN_TXT = os.path.join(ROOT, 'assets', 'rooyin_render.txt')
ROOYIN_TTF = os.path.join(ROOT, 'assets', 'RooyinFree-Regular.ttf')
FONT0_OFFSET = 0x29666C  # UIPack.Font_0 (24768 bytes)
FONT1_OFFSET = 0x29C72C  # UIPack.Font_1 (8384 bytes)
FONT2_OFFSET = 0x29E7EC  # UIPack.Font_2 (24640 bytes)
TOTAL_SLOTS = 384
FONT1_SLOTS = 256

RESHAPER = arabic_reshaper.ArabicReshaper({
    'delete_harakat': True, 'delete_tatweel': True,
    'support_ligatures': True, 'support_zwj': True,
})

# Crisp hand-crafted 5x7 / 6x9 pixel bitmaps for digits & punctuation (baseline row 10)
PUNCT_BITMAPS: dict[str, list[str]] = {
    ' ': [''],
    '.': ['..', '..', '..', '..', '..', '..', '..', '##', '##'],
    '،': ['..', '..', '..', '..', '..', '..', '.#', '##', '.#', '#.'],
    '؟': ['.###.', '#...#', '#....', '..##.', '..#..', '.....', '..#..'],
    '!': ['#', '#', '#', '#', '#', '.', '#'],
    ':': ['.', '.', '#', '.', '.', '.', '#', '.'],
    '-': ['....', '....', '....', '####'],
    '/': ['...#', '..#.', '..#.', '.#..', '.#..', '#...'],
    '(': ['.#', '#.', '#.', '#.', '#.', '#.', '.#'],
    ')': ['#.', '.#', '.#', '.#', '.#', '.#', '#.'],
    '0': ['.###.', '#..##', '#.#.#', '##..#', '#...#', '#...#', '.###.'],
    '1': ['.#.', '##.', '.#.', '.#.', '.#.', '.#.', '###'],
    '2': ['.###.', '#...#', '....#', '..##.', '.#...', '#....', '#####'],
    '3': ['.###.', '#...#', '....#', '..##.', '....#', '#...#', '.###.'],
    '4': ['...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.'],
    '5': ['#####', '#....', '####.', '....#', '....#', '#...#', '.###.'],
    '6': ['.###.', '#....', '####.', '#...#', '#...#', '#...#', '.###.'],
    '7': ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'],
    '8': ['.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.'],
    '9': ['.###.', '#...#', '#...#', '.####', '....#', '...#.', '.##..'],
}

# Unicode presentation forms that connect to their RIGHT neighbor (medial & final forms).
# In visual LTR order, a medial/final form sits immediately to the LEFT of the letter it
# connects to, so its VWF advance must be exact width (0px gap) for seamless cursive join!
def _is_right_connecting(cp: int) -> bool:
    # Final/medial forms in Arabic Presentation Forms-B (FE70..FEFC):
    # Pattern: most letters have (iso, final, init, medial) or (iso, final)
    # Check using arabic_reshaper: connect with preceding 'ب'
    ch = chr(cp)
    # Explicit check: final & medial forms end with a connector on the right edge
    # We detect this directly from the bitmap: if row 18 (baseline) has '#' at the rightmost col!
    return False


def load_rooyin_renders() -> dict[int, dict]:
    renders: dict[int, dict] = {}
    cur = None
    with open(ROOYIN_TXT, 'r', encoding='utf-8') as f:
        for raw in f:
            s = raw.strip()
            if not s:
                continue
            if s.startswith('cp '):
                parts = s.split()
                cp = int(parts[1], 16)
                if parts[2] == 'EMPTY':
                    cur = None
                else:
                    cur = {
                        'cp': cp, 'x': int(parts[2]), 'y': int(parts[3]),
                        'w': int(parts[4]), 'h': int(parts[5]), 'rows': [],
                    }
                    renders[cp] = cur
            elif cur is not None:
                cur['rows'].append(s)
    return renders


# Golden Sun Rooyin dot-split codepoints: yeh & yeh-hamza whose 2 bottom dots merge into 3px bar
YEH_DOT_CPS = {0xFE89, 0xFE8A, 0xFE8B, 0xFE8C, 0xFEF1, 0xFEF2, 0xFEF3, 0xFEF4}
TOP_DOT_CPS = {0xFE95, 0xFE96, 0xFE97, 0xFE98, 0xFE93, 0xFE94, 0xFED5, 0xFED6, 0xFED7, 0xFED8}


def render_to_8x16(r: dict) -> tuple[list[list[int]], int]:
    """Place a pixel-pure Rooyin bitmap into an 8x16 cell using Golden Sun's exact rules.

    - SHIFT = -7 maps Rooyin's connector row 18 -> tile row 11 (ink stays inside rows 1..14).
    - Splits merged 3px dot bars on yeh/yeh-hamza (and top 2-dot bars) into distinct 1px dots.
    """
    grid = [[0] * 8 for _ in range(16)]
    w, h, orig_y = r['w'], r['h'], r['y']
    cp = r['cp']
    # Golden Sun SHIFT = -7 (connector row 18 -> row 11, leaving row 0 & row 15 clean)
    top0 = orig_y - 7
    bottom0 = top0 + h - 1
    nudge = 0
    if bottom0 >= 15:
        nudge = -(bottom0 - 14)
    if top0 + nudge < 1:
        nudge = 1 - top0
    top_y = top0 + nudge

    eff_w = min(w, 8)
    # Non-left-joining Arabic forms (ISOLATED & FINAL, e.g. ا/أ/إ/آ/د/ذ/ر/ز/و/ة/لا)
    # NEVER connect to the glyph on their left (drawn before them in LTR).
    # Shift them +1px right inside the 8px cell so there is ALWAYS an exact 1px gap
    # between non-joining letters (e.g. اعتدت, احترس, أبدا, الغصن) while joining
    # INITIAL & MEDIAL forms stay at x=0 and weld seamlessly at 0px!
    uname = unicodedata.name(chr(cp), '')
    connects_left = ('INITIAL FORM' in uname) or ('MEDIAL FORM' in uname)
    left_pad = 1 if (not connects_left and eff_w <= 7) else 0

    for iy in range(min(h, 15 - top_y)):
        row_str = r['rows'][iy]
        if w <= 8:
            for ix in range(w):
                if ix < len(row_str) and row_str[ix] == '#':
                    if left_pad + ix < 8:
                        grid[top_y + iy][left_pad + ix] = 1
        else:
            for dx in range(8):
                sx = min(w - 1, int(dx * w / 8))
                if sx < len(row_str) and row_str[sx] == '#':
                    grid[top_y + iy][dx] = 1

    # Golden Sun dot-splitting rule: split merged 3px dot bar into two distinct 1px dots (#.#)
    if cp in YEH_DOT_CPS:
        for y in range(14, 0, -1):
            cols = [x for x in range(8) if grid[y][x]]
            if cols:
                if len(cols) >= 3 and (cols[-1] - cols[0]) <= 3:
                    first, last = cols[0], cols[-1]
                    grid[y] = [0] * 8
                    grid[y][first] = 1
                    grid[y][min(7, first + 2)] = 1
                break
    elif cp in TOP_DOT_CPS:
        for y in range(1, 14):
            cols = [x for x in range(8) if grid[y][x]]
            if cols:
                if len(cols) == 3 and cols == [cols[0], cols[0] + 1, cols[0] + 2]:
                    first = cols[0]
                    grid[y][first + 1] = 0
                break

    # Advance width = left_pad + eff_w (so non-joining pairs get exact 1px gap, joining pairs 0px)
    vwf_w = max(2, min(8, left_pad + eff_w))
    return grid, vwf_w


def render_to_8x8(mask16: list[list[int]]) -> list[list[int]]:
    """Compact an 8x16 pixel mask cleanly into 8x8 for Font_1 (small UI font)."""
    # Find vertical ink bounds
    ys = [y for y in range(16) if any(mask16[y])]
    if not ys:
        return [[0] * 8 for _ in range(8)]
    y0, y1 = ys[0], ys[-1]
    h = y1 - y0 + 1
    out = [[0] * 8 for _ in range(8)]
    if h <= 7:
        off = max(0, (7 - h) // 2)
        for dy in range(h):
            out[off + dy] = list(mask16[y0 + dy])
    else:
        for dy in range(7):
            sy = y0 + int(dy * h / 7)
            out[dy] = list(mask16[min(y1, sy)])
    return out


def bitmap_to_8x16(rows: list[str], baseline: int = 11) -> tuple[list[list[int]], int]:
    grid = [[0] * 8 for _ in range(16)]
    if not rows or not rows[0]:
        return grid, 4
    h = len(rows)
    w = len(rows[0])
    top_y = max(0, baseline - h + 1)
    for iy, r in enumerate(rows):
        if top_y + iy >= 15:
            break
        for ix, ch in enumerate(r[:8]):
            if ch == '#':
                grid[top_y + iy][ix] = 1
    return grid, max(3, min(8, w + 1))


def apply_shadow(mask: list[list[int]], bg: int = 0) -> list[list[int]]:
    h, w = len(mask), len(mask[0])
    out = [[bg] * w for _ in range(h)]
    # Clean 1px drop shadow down-right (color index 2)
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                if y + 1 < h:
                    out[y + 1][x] = 2
                    if x + 1 < w:
                        out[y + 1][x + 1] = 2
    for y in range(h):
        for x in range(w):
            if mask[y][x]:
                out[y][x] = 1
    return out


def encode_tile_4bpp(grid: list[list[int]], y_off: int = 0) -> bytes:
    out = bytearray(32)
    idx = 0
    for y in range(8):
        row = grid[y_off + y]
        for x in range(0, 8, 2):
            out[idx] = (row[x] & 0xF) | ((row[x + 1] & 0xF) << 4)
            idx += 1
    return bytes(out)


def build_font_ct_8x16(original_ct: bytes, masks: list[list[list[int]]], bg: int) -> bytes:
    ts_off, = struct.unpack_from('<I', original_ct, 20)
    ts_len, = struct.unpack_from('<I', original_ct, 16)
    empty = [[bg] * 8 for _ in range(16)]
    grids = [apply_shadow(masks[i], bg=bg) if i < len(masks) else empty for i in range(TOTAL_SLOTS)]
    tiles = bytearray()
    for row in range(12):
        for col in range(32):
            tiles += encode_tile_4bpp(grids[row * 32 + col], y_off=0)
        for col in range(32):
            tiles += encode_tile_4bpp(grids[row * 32 + col], y_off=8)
    assert len(tiles) == ts_len
    out = bytearray(original_ct)
    out[ts_off:ts_off + ts_len] = tiles
    return bytes(out)


def build_font_ct_8x8(original_ct: bytes, masks8: list[list[list[int]]], bg: int = 0) -> bytes:
    ts_off, = struct.unpack_from('<I', original_ct, 20)
    ts_len, = struct.unpack_from('<I', original_ct, 16)
    empty = [[bg] * 8 for _ in range(8)]
    tiles = bytearray()
    for i in range(FONT1_SLOTS):
        grid = apply_shadow(masks8[i], bg=bg) if i < len(masks8) else empty
        tiles += encode_tile_4bpp(grid, y_off=0)
    assert len(tiles) == ts_len
    out = bytearray(original_ct)
    out[ts_off:ts_off + ts_len] = tiles
    return bytes(out)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    data = open(ROM, 'rb').read()
    orig_f0 = data[FONT0_OFFSET:FONT0_OFFSET + 24768]
    orig_f1 = data[FONT1_OFFSET:FONT1_OFFSET + 8384]
    orig_f2 = data[FONT2_OFFSET:FONT2_OFFSET + 24640]

    renders = load_rooyin_renders()

    glyph_map: dict[str, int] = {}
    masks16: list[list[list[int]]] = []
    masks8: list[list[list[int]]] = []
    widths: list[int] = []

    def add(ch: str, m16, w):
        if ch in glyph_map:
            return
        idx = len(masks16)
        glyph_map[ch] = idx
        masks16.append(m16)
        masks8.append(render_to_8x8(m16))
        widths.append(w)

    # 1. Add ALL 132 pixel-pure Rooyin Arabic presentation forms (including all Lam-Alef isolated & final!)
    for cp in sorted(renders.keys()):
        ch = chr(cp)
        m16, w = render_to_8x16(renders[cp])
        add(ch, m16, w)

    # Map base Arabic letters (0621..064A) to their isolated presentation form
    for ch in 'ءآأإؤئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي':
        iso = RESHAPER.reshape(ch)
        if len(iso) == 1 and iso[0] in glyph_map:
            glyph_map.setdefault(ch, glyph_map[iso[0]])

    # Also verify all 4 Lam-Alef ligatures (isolated + final) are mapped!
    for lig in ['لا', 'لأ', 'لإ', 'لآ']:
        iso = RESHAPER.reshape(lig)
        fin = RESHAPER.reshape('ب' + lig)[1:]
        assert iso in glyph_map, f'Missing isolated ligature {lig} (U+{ord(iso):04X})'
        assert fin in glyph_map, f'Missing final ligature {lig} (U+{ord(fin):04X})'

    # 2. Add crisp pixel digits & punctuation
    for ch, bmp in PUNCT_BITMAPS.items():
        m16, w = bitmap_to_8x16(bmp)
        add(ch, m16, w)

    # 3. Add 8px wide blank glyph (EM SPACE U+2003) for compact RTL right-alignment
    add('\u2003', [[0] * 8 for _ in range(16)], 8)

    if len(masks16) > FONT1_SLOTS:
        raise SystemExit(f'too many glyphs for Font_1: {len(masks16)} > {FONT1_SLOTS}')

    ct0 = build_font_ct_8x16(orig_f0, masks16, bg=0)
    ct1 = build_font_ct_8x8(orig_f1, masks8, bg=0)
    ct2 = build_font_ct_8x16(orig_f2, masks16, bg=3)

    with open(os.path.join(OUT, 'ar_font0.bin'), 'wb') as f:
        f.write(ct0)
    with open(os.path.join(OUT, 'ar_font1.bin'), 'wb') as f:
        f.write(ct1)
    with open(os.path.join(OUT, 'ar_font2.bin'), 'wb') as f:
        f.write(ct2)
    with open(os.path.join(OUT, 'glyph_map.json'), 'w', encoding='utf-8') as f:
        json.dump(glyph_map, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, 'vwf_widths.bin'), 'wb') as f:
        f.write(bytes((widths + [8] * TOTAL_SLOTS)[:TOTAL_SLOTS]))

    # Visual preview of Font_0
    cols, scale = 24, 3
    cw, chh = 8 * scale, 16 * scale
    rows_n = math.ceil(len(masks16) / cols)
    preview = Image.new('RGB', (cols * cw, rows_n * chh), (24, 24, 32))
    px = preview.load()
    for i, mask in enumerate(masks16):
        grid = apply_shadow(mask, bg=0)
        gx, gy = (i % cols) * cw, (i // cols) * chh
        for y, row in enumerate(grid):
            for x, v in enumerate(row):
                c = (245, 245, 255) if v == 1 else ((70, 70, 95) if v == 2 else (24, 24, 32))
                for sy in range(scale):
                    for sx in range(scale):
                        px[gx + x * scale + sx, gy + y * scale + sy] = c
    preview.save(os.path.join(OUT, 'ar_font_preview.png'))
    print(f'ROOYIN PIXEL FONT: glyphs={len(masks16)} slots={TOTAL_SLOTS} '
          f'ct_bytes={len(ct0)} font1={len(ct1)} font2={len(ct2)} widths={min(widths)}..{max(widths)}')


if __name__ == '__main__':
    main()
