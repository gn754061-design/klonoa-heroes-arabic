#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Localize StoryPack[4] (47 Speaker Nameplates) and StoryPack[6] (Location Banners).

Uses pixel-pure Golden Sun Rooyin Arabic glyphs so every dot and letter is crisp.
All edits are strictly in-place (zero archive offset changes).
"""
from __future__ import annotations
import os
import struct
import subprocess
import sys

from bidi.algorithm import get_display

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_arabic_font import (
    load_rooyin_renders, render_to_8x16, bitmap_to_8x16, PUNCT_BITMAPS, RESHAPER,
)
from text_io import parse_archive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
WORK = os.path.join(ROOT, 'build', 'recon', 'story_banners')
BP = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'

SPEAKERS: dict[int, str] = {
    0: 'كلونوا:', 1: 'غانز:', 2: 'بانغو:', 3: 'لولو:', 4: 'بوبكا:',
    5: 'الكاهنة:', 6: 'راهبة:', 7: 'كارال:', 8: 'باميلا:', 9: 'تشيبل:',
    10: 'وحش:', 11: 'جوكا:', 12: 'جانغا:', 13: 'غارلين:', 14: 'ناهاتوم:',
    15: '؟؟؟:', 16: 'بالو:', 17: 'ديغلو:', 18: 'القمر:', 19: 'ساكن:',
    20: 'قروي:', 21: 'الجد:', 22: 'وحش:', 23: 'وحش:', 24: 'جندي:',
    25: 'نغابوكو:', 26: 'روبوت:', 27: 'وحش:', 28: 'أسير:', 29: 'إعلان:',
    30: 'القمر:', 31: 'بوريس:', 32: 'آنا:', 33: 'بوتي:', 34: 'سوسومو:',
    35: 'باتشيو:', 36: 'دون:', 37: 'كات:', 38: 'موجي:', 39: 'موجي:',
    40: 'ساندرا:', 41: 'فالكيري:', 42: 'غيل:', 43: 'كاي:', 44: 'رجل:',
    45: 'ماميت:', 46: 'موميت:',
}

# ALL 58 Location banners in StoryPack[6] (96x24 split into 3 vertical 32x24 slices)
BANNERS: dict[int, str] = {
    0: 'ممر ساكورا',
    1: 'مرج الشرق',
    2: 'معبد كلير',
    3: 'تلة الجرس',
    4: 'سفح التلة',
    5: 'الشارع الأوسط',
    6: 'منجم غونستون',
    7: 'الشارع الشرقي',
    8: 'مزرعة ماغنا',
    9: 'بيت كلونوا',
    10: 'أطراف القرية',
    11: 'حدود جاغكيتل',
    12: 'ساحل جاغكيتل',
    13: 'السوق العائم',
    14: 'رأس جاغكيتل',
    15: 'خليج جاغكيتل',
    16: 'وكر باميلا',
    17: 'مضيق جاغلين',
    18: 'قرية القمر',
    19: 'بوابة الأطلال',
    20: 'بوابة الأطلال',
    21: 'سجن الأطلال',
    22: 'هرم الأسرى',
    23: 'هرم الفخاخ',
    24: 'هرم الألغاز',
    25: 'سفح المعبد',
    26: 'معبد السماء',
    27: 'حديقة المعبد',
    28: 'قناة المعبد',
    29: 'مكتبة المعبد',
    30: 'قدس المعبد',
    31: 'حرم المعبد',
    32: 'مدينة فولك',
    33: 'المصنع - أ',
    34: 'المصنع - ب',
    35: 'المصنع - ج',
    36: 'قلب المصنع',
    37: 'الفضاء',
    38: 'سطح القمر',
    39: 'بلدة القمر',
    40: 'قبة القمر',
    41: 'قاعدة القمر',
    42: 'المدخل',
    43: 'الجناح الطبي',
    44: 'قسم الدوريات',
    45: 'منطقة النواة',
    46: 'فراغ الأحلام',
    47: 'غرفة غارلين',
    48: 'المخرج السري',
    49: 'ظلام ناهاتوم',
    50: 'حي البتولا',
    51: 'ساحة الشوك',
    52: 'الشارع الرئيسي',
    53: 'ساحة القرية',
    54: 'معسكر الحفر',
    55: 'قاعة المعبد',
    56: 'ساحة الفجر',
    57: 'نزل القمر',
}


def decode_raw_4bpp_ct(data: bytes, off: int):
    w, h = struct.unpack_from('<HH', data, off + 2)
    ts_len, = struct.unpack_from('<I', data, off + 16)
    ts_off, = struct.unpack_from('<I', data, off + 20)
    cols, rows = w // 8, h // 8
    grid = [[0] * w for _ in range(h)]
    for k in range(cols * rows):
        tx, ty = k % cols, k // cols
        to = off + ts_off + k * 32
        for y in range(8):
            for x in range(8):
                b = data[to + y * 4 + x // 2]
                grid[ty * 8 + y][tx * 8 + x] = (b & 0xF) if x % 2 == 0 else (b >> 4)
    return w, h, ts_off, ts_len, grid


def encode_raw_4bpp_ct(data: bytearray, off: int, w: int, h: int, ts_off: int, grid: list[list[int]]):
    cols, rows = w // 8, h // 8
    for k in range(cols * rows):
        tx, ty = k % cols, k // cols
        out = bytearray(32)
        p = 0
        for y in range(8):
            row = grid[ty * 8 + y]
            for x in range(0, 8, 2):
                out[p] = (row[tx * 8 + x] & 0xF) | ((row[tx * 8 + x + 1] & 0xF) << 4)
                p += 1
        data[off + ts_off + k * 32:off + ts_off + (k + 1) * 32] = out


def draw_rooyin(grid: list[list[int]], rect: tuple[int, int, int, int],
                text: str, bg: int, fg: int, shadow: int | None, renders: dict):
    x0, y0, x1, y1 = rect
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


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(WORK, exist_ok=True)
    base = open(BASE, 'rb').read()
    rom = bytearray(open(ROM, 'rb').read())
    renders = load_rooyin_renders()

    sp = parse_archive(base, 0x73D350, 0x8FDA70 - 0x73D350)

    # 1. Localize ALL 47 Speaker Nameplates in StoryPack[4] (32x16, fg=1, shadow=2, bg=0)
    s4, sz4 = sp.files[4]
    a4 = parse_archive(base, s4, sz4)
    spk_ok = 0
    for idx, label in SPEAKERS.items():
        if idx >= len(a4.files):
            continue
        off, _ = a4.files[idx]
        if rom[off:off + 2] != b'CT':
            continue
        w, h, ts_off, _, grid = decode_raw_4bpp_ct(rom, off)
        draw_rooyin(grid, (0, 0, w, h), label, bg=0, fg=1, shadow=2, renders=renders)
        encode_raw_4bpp_ct(rom, off, w, h, ts_off, grid)
        spk_ok += 1

    # 2. Localize Location Banners in StoryPack[6] (BytePair CT, 32x72 = three 32x24 slices)
    s6, sz6 = sp.files[6]
    a6 = parse_archive(base, s6, sz6)
    ban_ok = 0
    for idx, label in BANNERS.items():
        if idx >= len(a6.files):
            continue
        off, orig_sz = a6.files[idx]
        bp_in = os.path.join(WORK, f'b_{idx:02d}.bp')
        dec_in = os.path.join(WORK, f'b_{idx:02d}.dec')
        ct_out = os.path.join(WORK, f'b_{idx:02d}_ar.ct')
        bp_out = os.path.join(WORK, f'b_{idx:02d}_ar.bp')
        if not os.path.isfile(dec_in):
            open(bp_in, 'wb').write(base[off:off + orig_sz])
            subprocess.run(['dotnet', BP, '-d', bp_in, dec_in], check=True, stdout=subprocess.DEVNULL)
        dec = bytearray(open(dec_in, 'rb').read())
        w, h, ts_off, _, grid = decode_raw_4bpp_ct(dec, 0)
        if (w, h) != (32, 72):
            continue
        # Assemble 3 vertical 32x24 slices into one 96x24 horizontal banner
        horiz = [[0] * 96 for _ in range(24)]
        for s_i in range(3):
            for y in range(24):
                for x in range(32):
                    horiz[y][s_i * 32 + x] = grid[s_i * 24 + y][x]
        # Sample interior fill (bg), text (fg), shadow
        cnt: dict[int, int] = {}
        for y in range(4, 18):
            for x in range(8, 88):
                c = horiz[y][x]
                cnt[c] = cnt.get(c, 0) + 1
        ranked = sorted(cnt.items(), key=lambda kv: -kv[1])
        bg = ranked[0][0]
        fg = ranked[1][0] if len(ranked) > 1 else 1
        sh = ranked[2][0] if len(ranked) > 2 else None
        for try_sh in (sh, None):
            h_work = [row[:] for row in horiz]
            draw_rooyin(h_work, (4, 4, 92, 21), label, bg=bg, fg=fg, shadow=try_sh, renders=renders)
            for s_i in range(3):
                for y in range(24):
                    for x in range(32):
                        grid[s_i * 24 + y][x] = h_work[y][s_i * 32 + x]
            encode_raw_4bpp_ct(dec, 0, w, h, ts_off, grid)
            open(ct_out, 'wb').write(dec)
            subprocess.run(['dotnet', BP, '-c', ct_out, bp_out], check=True, stdout=subprocess.DEVNULL)
            comp = open(bp_out, 'rb').read()
            if len(comp) <= orig_sz:
                rom[off:off + orig_sz] = comp.ljust(orig_sz, b'\x00')
                ban_ok += 1
                break

    open(ROM, 'wb').write(rom)
    print(f'STORY GRAPHICS PASS — {spk_ok}/47 speakers + {ban_ok}/{len(BANNERS)} location banners localized')


if __name__ == '__main__':
    main()
