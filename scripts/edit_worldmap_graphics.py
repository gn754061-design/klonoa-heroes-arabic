#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Localize ALL World Map graphics in WorldMapPack (0x2F9870) using pixel-pure Rooyin Arabic.

Covers in-place (zero size change):
  1. BG0B (0x2FA0E0):
     - Character names: كلونوا / غانز / بانغو
     - Bottom bar: START: القائمة / START: عودة
     - 4 World Map Start Menu buttons: تخصيص / حفظ / الدروس / الموسوعة
     - 3 World Map popup dialog boxes: الجميع نائمون / تمت إضافة درس جديد / تمت إضافة للموسوعة
  2. BG0W (9 World name badges, 64x16 raw 4bpp): بريغال ... صاروخ القمر
  3. BG0V (21 Village/Location name pills, 64x16 raw 4bpp): بيت كلونوا، المدينة، النُزُل...
"""
from __future__ import annotations
import os
import sys

from bidi.algorithm import get_display

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_arabic_font import (
    load_rooyin_renders, render_to_8x16, render_to_8x8,
    bitmap_to_8x16, PUNCT_BITMAPS, RESHAPER,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
BG0B_TS = 0x2FA0E0


def read_tile_4bpp(rom: bytes, off: int) -> list[list[int]]:
    g = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            b = rom[off + y * 4 + x // 2]
            g[y][x] = (b & 0xF) if x % 2 == 0 else (b >> 4)
    return g


def write_tile_4bpp(rom: bytearray, off: int, g: list[list[int]]):
    out = bytearray(32)
    p = 0
    for y in range(8):
        for x in range(0, 8, 2):
            out[p] = (g[y][x] & 0xF) | ((g[y][x + 1] & 0xF) << 4)
            p += 1
    rom[off:off + 32] = out


def read_grid(rom: bytes, tile_base_off: int, tile_indices: list[list[int]]) -> list[list[int]]:
    rows_t = len(tile_indices)
    cols_t = len(tile_indices[0])
    grid = [[0] * (cols_t * 8) for _ in range(rows_t * 8)]
    for ty in range(rows_t):
        for tx in range(cols_t):
            t = tile_indices[ty][tx]
            tg = read_tile_4bpp(rom, tile_base_off + t * 32)
            for y in range(8):
                for x in range(8):
                    grid[ty * 8 + y][tx * 8 + x] = tg[y][x]
    return grid


def write_grid(rom: bytearray, tile_base_off: int, tile_indices: list[list[int]], grid: list[list[int]]):
    for ty, row in enumerate(tile_indices):
        for tx, t in enumerate(row):
            tg = [[grid[ty * 8 + y][tx * 8 + x] for x in range(8)] for y in range(8)]
            write_tile_4bpp(rom, tile_base_off + t * 32, tg)


def sample_colors(grid: list[list[int]], x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int | None]:
    cnt: dict[int, int] = {}
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = grid[y][x]
            cnt[c] = cnt.get(c, 0) + 1
    ranked = sorted(cnt.items(), key=lambda kv: -kv[1])
    bg = ranked[0][0]
    fg = ranked[1][0] if len(ranked) > 1 else 1
    sh = ranked[2][0] if len(ranked) > 2 else None
    return bg, fg, sh


def draw_rooyin_16(grid: list[list[int]], rect: tuple[int, int, int, int],
                   text: str, bg: int, fg: int, shadow: int | None,
                   renders: dict, clear: bool = True):
    x0, y0, x1, y1 = rect
    if clear:
        for y in range(y0, y1):
            for x in range(x0, x1):
                grid[y][x] = bg
    vis = get_display(RESHAPER.reshape(text), base_dir='R')
    glyphs = []
    total_w = 0
    for ch in vis:
        if ch == ' ':
            glyphs.append((None, 3))
            total_w += 3
        elif ord(ch) in renders:
            m16, vw = render_to_8x16(renders[ord(ch)])
            glyphs.append((m16, vw))
            total_w += vw
        elif ch in PUNCT_BITMAPS:
            m16, vw = bitmap_to_8x16(PUNCT_BITMAPS[ch])
            glyphs.append((m16, vw))
            total_w += vw
    cx = x0 + max(0, (x1 - x0 - total_w) // 2)
    y_shift = y0 + ((y1 - y0) - 14) // 2 - 1
    if shadow is not None:
        cur_x = cx
        for m16, vw in glyphs:
            if m16 is not None:
                for gy in range(16):
                    dy = gy + y_shift + 1
                    if not (y0 <= dy < y1):
                        continue
                    for gx in range(8):
                        if m16[gy][gx]:
                            dx = cur_x + gx + 1
                            if x0 <= dx < x1:
                                grid[dy][dx] = shadow
            cur_x += vw
    cur_x = cx
    for m16, vw in glyphs:
        if m16 is not None:
            for gy in range(16):
                dy = gy + y_shift
                if not (y0 <= dy < y1):
                    continue
                for gx in range(8):
                    if m16[gy][gx]:
                        dx = cur_x + gx
                        if x0 <= dx < x1:
                            grid[dy][dx] = fg
        cur_x += vw


def draw_rooyin_8(grid: list[list[int]], rect: tuple[int, int, int, int],
                  text: str, bg: int, fg: int, renders: dict):
    """Draw compact 8px-tall pixel-pure Arabic inside an 8px strip."""
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            grid[y][x] = bg
    vis = get_display(RESHAPER.reshape(text), base_dir='R')
    glyphs = []
    total_w = 0
    for ch in vis:
        if ch == ' ':
            glyphs.append((None, 2))
            total_w += 2
        elif ord(ch) in renders:
            m16, vw = render_to_8x16(renders[ord(ch)])
            m8 = render_to_8x8(m16)
            glyphs.append((m8, vw))
            total_w += vw
        elif ch in PUNCT_BITMAPS:
            m16, vw = bitmap_to_8x16(PUNCT_BITMAPS[ch])
            m8 = render_to_8x8(m16)
            glyphs.append((m8, vw))
            total_w += vw
    cx = x0 + max(0, (x1 - x0 - total_w) // 2)
    cur_x = cx
    for m8, vw in glyphs:
        if m8 is not None:
            for gy in range(min(8, y1 - y0)):
                for gx in range(8):
                    if m8[gy][gx]:
                        dx = cur_x + gx
                        if x0 <= dx < x1:
                            grid[y0 + gy][dx] = fg
        cur_x += vw


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rom = bytearray(open(ROM, 'rb').read())
    renders = load_rooyin_renders()

    # 1. BG0B Character Names (4 tiles = 32x8 each)
    for t0, label in [(260, 'كلونوا'), (265, 'غانز'), (270, 'بانغو')]:
        ti = [[t0, t0 + 1, t0 + 2, t0 + 3]]
        g = read_grid(rom, BG0B_TS, ti)
        bg, fg, _ = sample_colors(g, 0, 0, 32, 8)
        draw_rooyin_8(g, (0, 0, 32, 8), label, bg, fg, renders)
        write_grid(rom, BG0B_TS, ti, g)

    # 2. BG0B START bar (keep 'START:' prefix in first 5 tiles, sample its exact dark-blue fg!)
    # START:メニュー = tiles 318..327 (318..322 = 'START:', 323..327 = 'メニュー' = 40x8)
    # START:もどる   = tiles 328..336 (328..332 = 'START:', 333..336 = 'もどる'   = 32x8)
    g_ref = read_grid(rom, BG0B_TS, [[318, 319, 320, 321, 322]])
    bg_st, fg_st, _ = sample_colors(g_ref, 0, 0, 40, 8)
    for tiles_s, label in [([323, 324, 325, 326, 327], 'القائمة'), ([333, 334, 335, 336], 'عودة')]:
        ti = [tiles_s]
        g = read_grid(rom, BG0B_TS, ti)
        w = len(tiles_s) * 8
        draw_rooyin_8(g, (0, 0, w, 8), label, bg_st, fg_st, renders)
        write_grid(rom, BG0B_TS, ti, g)

    # 3. BG0B 4 World Map Start Menu Buttons (each 10x2 tiles, stride 14 between top & bot)
    wm_btns = [
        (353, 'تخصيص'),
        (381, 'حفظ'),
        (409, 'الدروس'),
        (437, 'الموسوعة'),
    ]
    for t0, label in wm_btns:
        ti = [list(range(t0, t0 + 10)), list(range(t0 + 14, t0 + 24))]
        g = read_grid(rom, BG0B_TS, ti)
        # Keep left/right borders and arrows (x < 10 and x >= 70) intact
        bg, fg, _ = sample_colors(g, 12, 2, 68, 14)
        draw_rooyin_16(g, (12, 2, 68, 14), label, bg, fg, None, renders)
        write_grid(rom, BG0B_TS, ti, g)

    # 4. BG0B 3 World Map Popup Dialog Boxes
    # Box 1 (t=478, 16x5, interior cols 0..14 = 120x40)
    ti_b1 = [[478 + r * 16 + c for c in range(15)] for r in range(5)]
    g_b1 = read_grid(rom, BG0B_TS, ti_b1)
    bg1, fg1, _ = sample_colors(g_b1, 8, 6, 112, 34)
    draw_rooyin_16(g_b1, (0, 2, 120, 20), 'الجميع نائمون.', bg1, fg1, None, renders)
    draw_rooyin_16(g_b1, (0, 20, 120, 38), 'لا حيلة لنا الآن...', bg1, fg1, None, renders)
    write_grid(rom, BG0B_TS, ti_b1, g_b1)

    # Box 2 (t=574, 12x5, interior cols 0..10 = 88x40): Tutorial added!
    ti_b2 = [[574 + r * 12 + c for c in range(11)] for r in range(5)]
    g_b2 = read_grid(rom, BG0B_TS, ti_b2)
    bg2, fg2, _ = sample_colors(g_b2, 6, 6, 82, 34)
    draw_rooyin_16(g_b2, (0, 2, 88, 20), 'تمت إضافة', bg2, fg2, None, renders)
    draw_rooyin_16(g_b2, (0, 20, 88, 38), 'درس جديد!', bg2, fg2, None, renders)
    write_grid(rom, BG0B_TS, ti_b2, g_b2)

    # Box 3 (t=646, 12x5, interior cols 0..10 = 88x40): Bestiary added!
    ti_b3 = [[646 + r * 12 + c for c in range(11)] for r in range(5)]
    g_b3 = read_grid(rom, BG0B_TS, ti_b3)
    bg3, fg3, _ = sample_colors(g_b3, 6, 6, 82, 34)
    draw_rooyin_16(g_b3, (0, 2, 88, 20), 'تمت إضافة', bg3, fg3, None, renders)
    draw_rooyin_16(g_b3, (0, 20, 88, 38), 'للموسوعة!', bg3, fg3, None, renders)
    write_grid(rom, BG0B_TS, ti_b3, g_b3)

    # 5. BG0W (9 World Name Badges, 64x16 = 8x2 raw 4bpp tiles each)
    bg0w_items = [
        (0x301560, 'بريغال'),
        (0x301760, 'بحر جاغكيتل'),
        (0x301960, 'أطلال مو'),
        (0x301B60, 'معبد السماء'),
        (0x301D60, 'مدينة فولك'),
        (0x301F60, 'عالم القمر'),
        (0x302160, 'قاعدة القمر'),
        (0x302360, 'ظلام ناهاتوم'),
        (0x302560, 'صاروخ القمر'),
    ]
    ti_8x2 = [list(range(0, 8)), list(range(8, 16))]
    for off, label in bg0w_items:
        g = read_grid(rom, off, ti_8x2)
        bg, fg, _ = sample_colors(g, 2, 1, 62, 15)
        # Clear full height (0..16) so no stray top/bottom pixels remain from original katakana
        draw_rooyin_16(g, (0, 0, 64, 16), label, bg, fg, None, renders)
        write_grid(rom, off, ti_8x2, g)

    # 6. BG0V (21 Village/Location Name Pills, 64x16 = 8x2 raw 4bpp tiles each)
    bg0v_items = [
        (0x303D60, 'حي شيراكابا'),
        (0x303F60, 'ساحة أزامي'),
        (0x304160, 'شارع كيانو'),
        (0x304360, 'السوق المائي'),
        (0x304560, 'ميناء جاغكيتل'),
        (0x304760, 'قرية مو'),
        (0x304960, 'مخيم التنقيب'),
        (0x304B60, 'سفح المعبد'),
        (0x304D60, 'محراب السماء'),
        (0x304F60, 'ساحة الفجر'),
        (0x305160, 'بلدة القمر'),
        (0x305360, 'نزل القمر'),
        (0x305560, 'المدخل'),
        (0x305760, 'منطقة القلب'),
        (0x305960, 'المدينة'),
        (0x305B60, 'بيت كلونوا'),
        (0x305D60, 'النزل'),
        (0x305F60, 'الأسلحة'),
        (0x306160, 'العناصر'),
        (0x306360, 'بيت موميت'),
        (0x306560, 'بيت ماميت'),
    ]
    for off, label in bg0v_items:
        g = read_grid(rom, off, ti_8x2)
        bg, fg, _ = sample_colors(g, 6, 2, 58, 14)
        draw_rooyin_16(g, (6, 2, 58, 14), label, bg, fg, None, renders)
        write_grid(rom, off, ti_8x2, g)

    open(ROM, 'wb').write(rom)
    print(f'WORLDMAP GRAPHICS PASS — BG0B (names/START/4 menu btns/3 popups) + {len(bg0w_items)} worlds + {len(bg0v_items)} villages localized')


if __name__ == '__main__':
    main()
