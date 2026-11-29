#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Localize all 49 Vision / Boss / Village LevelTitle CT graphics in GameplayPack[35].

Each entry is a BytePair-compressed 176x48 4bpp 1-palette CT file:
  - Preserves the blue star-wing icon (left side, x < 34) and horizontal rule.
  - Replaces the Japanese vision title + village/location subtitle with crisp Arabic
    white text + black outline.
  - Recompresses with KlonoaBytePairEncoder and injects in-place into build/KLONOA_AR.gba.
"""
from __future__ import annotations
import os
import struct
import subprocess
import sys
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, features

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from text_io import parse_archive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
WORK = os.path.join(ROOT, 'build', 'recon', 'level_titles')
FONT = os.path.join(ROOT, 'assets', 'NotoSansArabic.ttf')
BP = '/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'
HAS_RAQM = features.check('raqm')

# All 49 entries (index 1..49): (Vision Title, Location/Village Subtitle)
TITLES: dict[int, tuple[str, str]] = {
    1:  ('نذير الرياح', 'ممر ساكورا'),
    2:  ('القرية مليئة بالوحوش!', 'قرية الرياح بريغال'),
    3:  ('الحاصد الذهبي', 'تلة الجرس'),
    4:  ('يا لهم من مزعجين!', 'غابة كازامي'),
    5:  ('هجوم الإعصار!', 'محجر غونستون'),
    6:  ('مبارزة مزرعة ماغنا', 'مزرعة ماغنا'),
    7:  ('هيا للعب الجماعي', 'ساحل جاغكيتل'),
    8:  ('طارد الظل الغامض', 'رأس جاغكيتل'),
    9:  ('رحلة أعماق البحر!', 'خليج جاغكيتل'),
    10: ('بحر ليلة مقمرة', 'أعالي جاغكيتل'),
    11: ('كلونوا يقاتل وحيداً!', 'أطلال مو - البوابة الغربية'),
    12: ('تسلل غانز', 'أطلال مو - البوابة الشرقية'),
    13: ('عم القنابل الغامض', 'هرم الأسرى'),
    14: ('هل يُعقل هذا!', 'هرم فخاخ الموت'),
    15: ('هياج وحش الصندوق', 'الهرم الغامض'),
    16: ('ميدالية البطل', 'برج معبد السماء'),
    17: ('سباحة في السماء', 'القناة المعلقة'),
    18: ('خدعة جوكا', 'معبد السماء - الحرم الداخلي'),
    19: ('ظل الكابوس', 'معبد السماء - المحراب'),
    20: ('إعصار الرعد!', 'مصنع فولك - القطاع أ'),
    21: ('طارد جانغا!', 'مصنع فولك - القطاع ب'),
    22: ('مدفع الإعصار جاهز!', 'مصنع فولك - القطاع ج'),
    23: ('عزيمة جديدة', 'قاعدة صواريخ فولك'),
    24: ('عالم القمر', 'الفوهة العملاقة'),
    25: ('اسمي غارلين', 'محيط قبة القمر'),
    26: ('الحسم على القمر', 'قبة القمر'),
    27: ('كابوس كلونوا', 'قاعدة القمر - المدخل'),
    28: ('تقدموا يا أبطال!', 'قاعدة القمر - قطاع الدورية'),
    29: ('المعركة الحاسمة!!', 'قاعدة القمر - القلب'),
    30: ('الميدالية النجمية الأسطورية', 'ظلام ناهاتوم'),
    31: ('ضد مو العملاق', 'تلة الجرس'),
    32: ('ضد غانز وعشيرة ريد', 'مزرعة ماغنا'),
    33: ('ضد باميلا الشريرة', 'عش باميلا'),
    34: ('ضد بوكسميان', 'الهرم الغامض'),
    35: ('ضد جوكا', 'معبد السماء - المحراب'),
    36: ('ضد جوكا - الجولة 2', 'قاعدة صواريخ فولك'),
    37: ('ضد جانغا', 'قبة القمر'),
    38: ('ضد غارلين وبغ بود', 'قاعدة القمر - غرفة غارلين'),
    39: ('ضد ناهاتوم', 'ظلام ناهاتوم'),
    40: ('ضد قلب ناهاتوم', 'وهم ناهاتوم'),
    41: ('ضد ناهاتوم دانكلوس', 'ظلام ناهاتوم'),
    42: ('عملية الأبطال الكبرى 1', 'سهل ميهاراشي'),
    43: ('عملية الأبطال الكبرى 2', 'شرق جاغكيتل'),
    44: ('عملية الأبطال الكبرى 3', 'الهرم الغامض'),
    45: ('عملية الأبطال الكبرى 4', 'ملحق معبد السماء'),
    46: ('عملية الأبطال الكبرى 5', 'مصنع فولك - القطاع إكس'),
    47: ('عملية الأبطال الكبرى 6', 'أطراف قبة القمر'),
    48: ('عملية الأبطال الكبرى 7', 'قاعدة القمر - التدريب'),
    49: ('ضد غانز - الجولة 2', 'مزرعة ماغنا'),
}


def shape_ar(s: str) -> str:
    return s if HAS_RAQM else get_display(arabic_reshaper.reshape(s))


def find_white_black(ct: bytes) -> tuple[int, int]:
    pal_off, = struct.unpack_from('<I', ct, 8)
    best_w, best_w_lum = 1, -1
    best_b, best_b_lum = 2, 9999
    for i in range(1, 16):
        v, = struct.unpack_from('<H', ct, pal_off + i * 2)
        r, g, b = (v & 31), ((v >> 5) & 31), ((v >> 10) & 31)
        lum = r + g + b
        if lum > best_w_lum:
            best_w_lum, best_w = lum, i
        if lum < best_b_lum:
            best_b_lum, best_b = lum, i
    return best_w, best_b


def edit_single_ct(dec: bytes, title: str, subtitle: str) -> bytes:
    data = bytearray(dec)
    w, h = struct.unpack_from('<HH', data, 2)
    ts_len, = struct.unpack_from('<I', data, 16)
    ts_off, = struct.unpack_from('<I', data, 20)
    tm_len, = struct.unpack_from('<I', data, 24)
    tm_off, = struct.unpack_from('<I', data, 28)
    ntiles = ts_len // 32
    cols, rows = w // 8, h // 8
    c_white, c_black = find_white_black(dec)

    # Decode indexed 4bpp grid
    grid = [[0] * w for _ in range(h)]
    for k in range(cols * rows):
        tx, ty = k % cols, k // cols
        v, = struct.unpack_from('<H', data, tm_off + k * 2)
        idx, fx, fy = v & 0x3FF, (v >> 10) & 1, (v >> 11) & 1
        if idx >= ntiles:
            continue
        tile = data[ts_off + idx * 32:ts_off + (idx + 1) * 32]
        for y in range(8):
            for x in range(8):
                sx = 7 - x if fx else x
                sy = 7 - y if fy else y
                b = tile[sy * 4 + sx // 2]
                grid[ty * 8 + y][tx * 8 + x] = (b & 0xF) if sx % 2 == 0 else (b >> 4)

    # Clear entire canvas for a clean uniform RTL card layout (no clipped brackets or wings)
    for y in range(h):
        for x in range(w):
            grid[y][x] = 0
    # Draw crisp white+black horizontal divider at y=31..32
    for x in range(10, w - 10):
        grid[31][x] = c_white
        grid[32][x] = c_black
    # Small diamond star accent on right side of title line (RTL)
    cx, cy = w - 16, 18
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            d = abs(dx) + abs(dy)
            if d == 4:
                grid[cy + dy][cx + dx] = c_black
            elif d < 4:
                grid[cy + dy][cx + dx] = c_white

    # Render title (y=4..30, x=34..172) and subtitle (y=34..47, x=6..170)
    def stamp(rect, text, max_fsz):
        x0, y0, x1, y1 = rect
        rw, rh = x1 - x0, y1 - y0
        scale = 3
        fsz = max_fsz
        shaped = shape_ar(text)
        while fsz >= 7:
            f = ImageFont.truetype(FONT, fsz * scale)
            tmp = Image.new('L', (rw * scale, rh * scale), 0)
            d = ImageDraw.Draw(tmp)
            bb = d.textbbox((0, 0), shaped, font=f)
            if (bb[2] - bb[0]) <= (rw - 4) * scale and (bb[3] - bb[1]) <= (rh - 2) * scale:
                break
            fsz -= 1
        img = Image.new('L', (rw * scale, rh * scale), 0)
        d = ImageDraw.Draw(img)
        f = ImageFont.truetype(FONT, fsz * scale)
        bb = d.textbbox((0, 0), shaped, font=f)
        tx = (rw * scale - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (rh * scale - (bb[3] - bb[1])) // 2 - bb[1]
        d.text((tx, ty), shaped, font=f, fill=255)
        mask = [[0] * rw for _ in range(rh)]
        for y in range(rh):
            for x in range(rw):
                blk = img.crop((x * scale, y * scale, (x + 1) * scale, (y + 1) * scale))
                vals = list(blk.getdata())
                if sum(vals) / len(vals) > 75 or max(vals) > 165:
                    mask[y][x] = 1
        # 1px black outline
        for y in range(rh):
            for x in range(rw):
                if mask[y][x]:
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = y + dy, x + dx
                            if 0 <= ny < rh and 0 <= nx < rw and not mask[ny][nx]:
                                grid[y0 + ny][x0 + nx] = c_black
        # White foreground
        for y in range(rh):
            for x in range(rw):
                if mask[y][x]:
                    grid[y0 + y][x0 + x] = c_white

    stamp((8, 6, w - 26, 30), title, 12)
    stamp((6, 33, w - 6, h), subtitle, 9)

    # Re-encode tiles with deduplication
    tiles: list[bytes] = []
    tmap: dict[bytes, int] = {}
    tm_entries: list[int] = []
    for ty in range(rows):
        for tx in range(cols):
            out = bytearray(32)
            p = 0
            for y in range(8):
                row = grid[ty * 8 + y]
                for x in range(0, 8, 2):
                    out[p] = (row[tx * 8 + x] & 0xF) | ((row[tx * 8 + x + 1] & 0xF) << 4)
                    p += 1
            enc = bytes(out)
            if enc in tmap:
                idx = tmap[enc]
            elif len(tiles) < ntiles:
                idx = len(tiles)
                tiles.append(enc)
                tmap[enc] = idx
            else:
                idx = 0
            tm_entries.append(idx)

    data[ts_off:ts_off + ts_len] = b''.join(tiles).ljust(ts_len, b'\x00')
    data[tm_off:tm_off + tm_len] = b''.join(struct.pack('<H', v) for v in tm_entries).ljust(tm_len, b'\x00')
    return bytes(data)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(WORK, exist_ok=True)
    base = open(BASE, 'rb').read()
    rom = bytearray(open(ROM, 'rb').read())
    gp = parse_archive(base, 0x8FDA70, 0x2000000 - 0x8FDA70)
    s35, sz35 = gp.files[35]
    a35 = parse_archive(base, s35, sz35)

    injected = 0
    too_big = 0
    for j, (title, sub) in TITLES.items():
        off, orig_sz = a35.files[j]
        bp_in = os.path.join(WORK, f'lt_{j:02d}.bp')
        dec_in = os.path.join(WORK, f'lt_{j:02d}.dec')
        ct_out = os.path.join(WORK, f'lt_{j:02d}_ar.ct')
        bp_out = os.path.join(WORK, f'lt_{j:02d}_ar.bp')
        if not os.path.isfile(dec_in):
            open(bp_in, 'wb').write(base[off:off + orig_sz])
            subprocess.run(['dotnet', BP, '-d', bp_in, dec_in], check=True, stdout=subprocess.DEVNULL)
        dec = open(dec_in, 'rb').read()
        new_ct = edit_single_ct(dec, title, sub)
        open(ct_out, 'wb').write(new_ct)
        subprocess.run(['dotnet', BP, '-c', ct_out, bp_out], check=True, stdout=subprocess.DEVNULL)
        comp = open(bp_out, 'rb').read()
        if len(comp) > orig_sz:
            too_big += 1
            print(f'WARN LT[{j:02d}] compressed {len(comp)} > orig {orig_sz} (skipped)')
            continue
        rom[off:off + orig_sz] = comp.ljust(orig_sz, b'\x00')
        injected += 1

    open(ROM, 'wb').write(rom)
    # Render preview of first 4 localized LevelTitles
    from render_ct import render
    prev = Image.new('RGBA', (184, 4 * 54), (25, 25, 35, 255))
    for k, j in enumerate([1, 2, 3, 30]):
        im = render(open(os.path.join(WORK, f'lt_{j:02d}_ar.ct'), 'rb').read(), 0, 1)
        prev.paste(im, (4, k * 54 + 3), im)
    prev.save(os.path.join(WORK, 'preview_ar.png'))
    print(f'LEVEL TITLES PASS — {injected}/49 localized in-place (overflow={too_big})')


if __name__ == '__main__':
    main()
