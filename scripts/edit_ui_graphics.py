#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""In-place Arabic localization of 4bpp HUD, status, save, and pause-menu CT graphics.

All edits preserve exact CT byte lengths and tile counts so no archive offsets change.
"""
from __future__ import annotations
import os
import struct
import sys
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, features

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
FONT = os.path.join(ROOT, 'assets', 'NotoSansArabic.ttf')
PREV_DIR = os.path.join(ROOT, 'build', 'recon', 'ui_ar')
HAS_RAQM = features.check('raqm')


def shape_ar(s: str) -> str:
    if HAS_RAQM:
        return s
    return get_display(arabic_reshaper.reshape(s))


def decode_ct_4bpp(rom: bytes, off: int):
    w, h = struct.unpack_from('<HH', rom, off + 2)
    bpp, pals = rom[off + 6], rom[off + 7]
    assert bpp == 4, f'0x{off:X} is not 4bpp (bpp={bpp})'
    pal_off, = struct.unpack_from('<I', rom, off + 8)
    ts_len, = struct.unpack_from('<I', rom, off + 16)
    ts_off, = struct.unpack_from('<I', rom, off + 20)
    tm_len, = struct.unpack_from('<I', rom, off + 24)
    tm_off, = struct.unpack_from('<I', rom, off + 28)
    ntiles = ts_len // 32
    cols, rows = w // 8, h // 8
    grid = [[0] * w for _ in range(h)]
    tile_pals = [[0] * cols for _ in range(rows)]
    for k in range(cols * rows):
        tx, ty = k % cols, k // cols
        if tm_len and tm_off:
            v, = struct.unpack_from('<H', rom, off + tm_off + k * 2)
            idx, fx, fy, pal = v & 0x3FF, (v >> 10) & 1, (v >> 11) & 1, (v >> 12) & 0xF
        else:
            idx, fx, fy, pal = k, 0, 0, 0
        tile_pals[ty][tx] = pal
        if idx >= ntiles:
            continue
        tile = rom[off + ts_off + idx * 32:off + ts_off + (idx + 1) * 32]
        for y in range(8):
            for x in range(8):
                sx = 7 - x if fx else x
                sy = 7 - y if fy else y
                b = tile[sy * 4 + sx // 2]
                c = (b & 0xF) if sx % 2 == 0 else (b >> 4)
                grid[ty * 8 + y][tx * 8 + x] = c
    return {
        'off': off, 'w': w, 'h': h, 'pals': pals, 'pal_off': pal_off,
        'ts_len': ts_len, 'ts_off': ts_off, 'tm_len': tm_len, 'tm_off': tm_off,
        'ntiles': ntiles, 'grid': grid, 'tile_pals': tile_pals,
    }


def encode_ct_4bpp(rom: bytearray, ct: dict) -> tuple[int, int]:
    off, w, h = ct['off'], ct['w'], ct['h']
    cols, rows = w // 8, h // 8
    grid, tile_pals = ct['grid'], ct['tile_pals']
    ntiles = ct['ntiles']
    ts_off, ts_len = ct['ts_off'], ct['ts_len']
    tm_off, tm_len = ct['tm_off'], ct['tm_len']

    def pack_tile(tx: int, ty: int) -> bytes:
        out = bytearray(32)
        p = 0
        for y in range(8):
            row = grid[ty * 8 + y]
            for x in range(0, 8, 2):
                out[p] = (row[tx * 8 + x] & 0xF) | ((row[tx * 8 + x + 1] & 0xF) << 4)
                p += 1
        return bytes(out)

    if not (tm_len and tm_off):
        tiles = bytearray()
        for ty in range(rows):
            for tx in range(cols):
                tiles += pack_tile(tx, ty)
        assert len(tiles) == ts_len, f'0x{off:X} tile len {len(tiles)} != {ts_len}'
        rom[off + ts_off:off + ts_off + ts_len] = tiles
        return cols * rows, ntiles

    # Tilemapped CT: deduplicate tiles including H/V/HV flips (just like GBA hardware)
    def flip_tile(enc: bytes, fx: int, fy: int) -> bytes:
        if not fx and not fy:
            return enc
        # unpack 8x8 nibbles, flip, repack
        px = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(0, 8, 2):
                b = enc[y * 4 + x // 2]
                px[y][x] = b & 0xF
                px[y][x + 1] = b >> 4
        out = bytearray(32)
        p = 0
        for y in range(8):
            sy = 7 - y if fy else y
            for x in range(0, 8, 2):
                sx0 = 7 - x if fx else x
                sx1 = 7 - (x + 1) if fx else (x + 1)
                out[p] = (px[sy][sx0] & 0xF) | ((px[sy][sx1] & 0xF) << 4)
                p += 1
        return bytes(out)

    tiles: list[bytes] = []
    tmap: dict[bytes, tuple[int, int, int]] = {}  # bytes -> (idx, fx, fy)
    tm_entries: list[int] = []
    overflow = 0
    for ty in range(rows):
        for tx in range(cols):
            enc = pack_tile(tx, ty)
            pal = tile_pals[ty][tx]
            hit = tmap.get(enc)
            if hit is not None:
                idx, fx, fy = hit
            elif len(tiles) < ntiles:
                idx = len(tiles)
                tiles.append(enc)
                for fy_i in (0, 1):
                    for fx_i in (0, 1):
                        tmap.setdefault(flip_tile(enc, fx_i, fy_i), (idx, fx_i, fy_i))
                fx = fy = 0
            else:
                overflow += 1
                idx = fx = fy = 0
            tm_entries.append(idx | (fx << 10) | (fy << 11) | (pal << 12))
    if overflow:
        raise RuntimeError(f'0x{off:X} tile overflow: {overflow} extra tiles needed (cap={ntiles})')
    rom[off + ts_off:off + ts_off + ts_len] = b''.join(tiles).ljust(ts_len, b'\x00')
    rom[off + tm_off:off + tm_off + tm_len] = b''.join(
        struct.pack('<H', v) for v in tm_entries
    ).ljust(tm_len, b'\x00')
    return len(tiles), ntiles


def draw_label_on_grid(grid: list[list[int]], rect: tuple[int, int, int, int],
                       text: str, bg: int, fg: int, shadow: int | None = None,
                       font_size: int = 9, align: str = 'center'):
    x0, y0, x1, y1 = rect
    rw, rh = x1 - x0, y1 - y0
    # Clear rectangle to background index
    for y in range(y0, y1):
        for x in range(x0, x1):
            grid[y][x] = bg
    # Oversample 3x for cleaner thin Arabic strokes
    scale = 3
    img = Image.new('L', (rw * scale, rh * scale), 0)
    draw = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, font_size * scale)
    shaped = shape_ar(text)
    bbox = draw.textbbox((0, 0), shaped, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    # Shrink font if text exceeds box width
    while tw > (rw - 2) * scale and font_size > 6:
        font_size -= 1
        f = ImageFont.truetype(FONT, font_size * scale)
        bbox = draw.textbbox((0, 0), shaped, font=f)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if align == 'right':
        tx = (rw - 1) * scale - tw - bbox[0]
    elif align == 'left':
        tx = 1 * scale - bbox[0]
    else:
        tx = (rw * scale - tw) // 2 - bbox[0]
    ty = (rh * scale - th) // 2 - bbox[1]
    draw.text((tx, ty), shaped, font=f, fill=255)
    # Downsample to binary mask
    mask = [[0] * rw for _ in range(rh)]
    for y in range(rh):
        for x in range(rw):
            blk = img.crop((x * scale, y * scale, (x + 1) * scale, (y + 1) * scale))
            vals = list(blk.getdata())
            if sum(vals) / len(vals) > 70 or max(vals) > 165:
                mask[y][x] = 1
    # Apply shadow then foreground
    if shadow is not None:
        for y in range(rh):
            for x in range(rw):
                if mask[y][x]:
                    if y + 1 < rh and x + 1 < rw:
                        grid[y0 + y + 1][x0 + x + 1] = shadow
    for y in range(rh):
        for x in range(rw):
            if mask[y][x]:
                grid[y0 + y][x0 + x] = fg


def sample_rect_colors(grid, rect):
    """Find most frequent (bg) and second/third frequent (fg, shadow) indices in rect."""
    x0, y0, x1, y1 = rect
    counts = {}
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = grid[y][x]
            counts[c] = counts.get(c, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    bg = ranked[0][0]
    fg = ranked[1][0] if len(ranked) > 1 else 1
    sh = ranked[2][0] if len(ranked) > 2 else None
    return bg, fg, sh


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(PREV_DIR, exist_ok=True)
    rom = bytearray(open(ROM, 'rb').read())

    # 1. UIPack[1] (0x29114C): Status screen AT/DF/AG + Custom Points (8px tile-row aligned!)
    ct1 = decode_ct_4bpp(rom, 0x29114C)
    bg_blue, fg_w, sh_g = sample_rect_colors(ct1['grid'], (96, 16, 152, 24))
    draw_label_on_grid(ct1['grid'], (96, 16, 144, 24), 'AT هجوم', bg_blue, fg_w, sh_g, font_size=7, align='left')
    draw_label_on_grid(ct1['grid'], (96, 88, 144, 96), 'DF دفاع', bg_blue, fg_w, sh_g, font_size=7, align='left')
    draw_label_on_grid(ct1['grid'], (96, 112, 144, 120), 'AG سرعة', bg_blue, fg_w, sh_g, font_size=7, align='left')
    bg_cp, fg_cp, sh_cp = sample_rect_colors(ct1['grid'], (8, 112, 48, 120))
    draw_label_on_grid(ct1['grid'], (8, 112, 48, 120), 'تخصيص', bg_cp, fg_cp, sh_cp, font_size=7, align='center')
    u1, n1 = encode_ct_4bpp(rom, ct1)
    print(f'UIPack[1] 0x29114C: tiles={u1}/{n1}')

    # 2. UIPack[0] (0x28FE5C): Results screen labels + Custom Points (8px tile-row aligned!)
    ct0 = decode_ct_4bpp(rom, 0x28FE5C)
    bg0, fg0, sh0 = sample_rect_colors(ct0['grid'], (136, 0, 192, 8))
    draw_label_on_grid(ct0['grid'], (136, 0, 192, 8), 'عناصر', bg0, fg0, sh0, font_size=7)
    bg0b, fg0b, sh0b = sample_rect_colors(ct0['grid'], (96, 72, 152, 88))
    draw_label_on_grid(ct0['grid'], (96, 72, 152, 80), 'خبرة', bg0b, fg0b, sh0b, font_size=7, align='left')
    draw_label_on_grid(ct0['grid'], (96, 80, 152, 88), 'ذهب', bg0b, fg0b, sh0b, font_size=7, align='left')
    bg0c, fg0c, sh0c = sample_rect_colors(ct0['grid'], (8, 112, 48, 120))
    draw_label_on_grid(ct0['grid'], (8, 112, 48, 120), 'تخصيص', bg0c, fg0c, sh0c, font_size=7)
    u0, n0 = encode_ct_4bpp(rom, ct0)
    print(f'UIPack[0] 0x28FE5C: tiles={u0}/{n0}')

    # 3. UIPack[13] (0x29640C): SP (Special) label (48x8)
    ct13 = decode_ct_4bpp(rom, 0x29640C)
    bg13, fg13, sh13 = sample_rect_colors(ct13['grid'], (0, 0, 48, 8))
    draw_label_on_grid(ct13['grid'], (0, 0, 48, 8), 'SP قاضية', bg13, fg13, sh13, font_size=7)
    encode_ct_4bpp(rom, ct13)
    print('UIPack[13] 0x29640C: OK')

    # 4. UIPack[48..57]: Green menu buttons
    buttons = [
        (0x2D9B18, (8, 2, 44, 14), 'استخدام', 8),
        (0x2D9CB8, (4, 2, 40, 14), 'تجاهل', 8),
        (0x2D9E58, (8, 2, 44, 14), 'نعم', 9),
        (0x2D9FF8, (4, 2, 40, 14), 'لا', 9),
        (0x2DA198, (8, 2, 72, 14), 'المنطقة التالية', 8),
        (0x2DA438, (8, 2, 72, 14), 'دخول المنطقة', 8),
        (0x2DA6D8, (8, 2, 72, 14), 'خريطة الرؤى', 8),
        (0x2DA978, (8, 2, 72, 14), 'بيت موميت', 8),
        (0x2DAC18, (8, 2, 72, 14), 'تخصيص', 9),
        (0x2DAEB8, (8, 2, 72, 14), 'حفظ', 9),
    ]
    for off, rect, label, fsz in buttons:
        ct = decode_ct_4bpp(rom, off)
        bg, fg, sh = sample_rect_colors(ct['grid'], rect)
        draw_label_on_grid(ct['grid'], rect, label, bg, fg, sh, font_size=fsz)
        encode_ct_4bpp(rom, ct)
    print(f'UIPack[48..57]: {len(buttons)} menu buttons OK')

    # 5. UIPack[76][2] (0x2DDC94): START: Customize (96x8)
    ct76_2 = decode_ct_4bpp(rom, 0x2DDC94)
    bg, fg, sh = sample_rect_colors(ct76_2['grid'], (0, 0, 96, 8))
    draw_label_on_grid(ct76_2['grid'], (0, 0, 96, 8), 'START: تخصيص', bg, fg, sh, font_size=7)
    encode_ct_4bpp(rom, ct76_2)
    print('UIPack[76][2] 0x2DDC94: OK')

    # 6. UIPack[76][3][1,5,9,13,17,21]: Shop stat header bars (192x8)
    shop_bars = [0x2DF318, 0x2E0BA4, 0x2E2B70, 0x2E487C, 0x2E6588, 0x2E7B74]
    for off in shop_bars:
        ct = decode_ct_4bpp(rom, off)
        bg, fg, sh = sample_rect_colors(ct['grid'], (0, 0, 192, 8))
        draw_label_on_grid(ct['grid'], (0, 0, 48, 8), 'AT هجوم', bg, fg, sh, font_size=7)
        draw_label_on_grid(ct['grid'], (48, 0, 96, 8), 'SP قاضية', bg, fg, sh, font_size=7)
        draw_label_on_grid(ct['grid'], (96, 0, 144, 8), 'DF دفاع', bg, fg, sh, font_size=7)
        draw_label_on_grid(ct['grid'], (144, 0, 192, 8), 'AG سرعة', bg, fg, sh, font_size=7)
        encode_ct_4bpp(rom, ct)
    print(f'UIPack[76][3] shop bars: {len(shop_bars)} OK')

    # 7. UIPack[77][1..10]: Save screen text strips
    save_msgs = [
        (0x2F6C04, 'حفظ بيانات اللعبة.'),
        (0x2F7024, 'جارٍ الحفظ...'),
        (0x2F76E4, 'هل تحذف بيانات الحفظ؟'),
        (0x2F7B84, 'هل أنت متأكد؟'),
        (0x2F7E24, 'فشل الحفظ.'),
        (0x2F8244, 'بيانات الحفظ تالفة.'),
        (0x2F8664, 'تم حذف بيانات الحفظ.'),
        (0x2F8F24, 'لا تنزع الشريط!'),
    ]
    for off, label in save_msgs:
        ct = decode_ct_4bpp(rom, off)
        rect = (2, 1, ct['w'] - 2, ct['h'] - 1)
        bg, fg, sh = sample_rect_colors(ct['grid'], rect)
        draw_label_on_grid(ct['grid'], rect, label, bg, fg, sh, font_size=9)
        encode_ct_4bpp(rom, ct)
    print(f'UIPack[77] save messages: {len(save_msgs)} OK')

    # 8. GameplayPack[12][3..11]: Pause menu buttons (112x16)
    # Use pixel-pure Rooyin Arabic + explicit high-contrast palette indices:
    #   - Unselected yellow buttons (bg=3): crisp dark navy/black text (fg=12), no muddy olive shadow
    #   - Selected blue buttons (bg=10): crisp bright white text (fg=1) + dark navy shadow (sh=12)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_arabic_font import load_rooyin_renders, render_to_8x16, bitmap_to_8x16, PUNCT_BITMAPS, RESHAPER
    renders = load_rooyin_renders()

    def draw_rooyin_btn(grid, rect, text, bg, fg, sh):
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
        # Shift Rooyin baseline (row 11 -> row 10) so ascenders & descenders fit cleanly in rows 2..12
        y_shift = -1
        if sh is not None:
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
                                    grid[dy][dx] = sh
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

    pause_btns = [
        (0x9B80F4, 'العودة للعب'),
        (0x9B84EC, 'العودة للعب'),
        (0x9B88E4, 'إعداد الأزرار'),
        (0x9B8CDC, 'إعداد الأزرار'),
        (0x9B90D4, 'إعداد اللوحة'),
        (0x9B94CC, 'إعداد اللوحة'),
        (0x9B98C4, 'إعداد الحوار'),
        (0x9B9CBC, 'إعداد الحوار'),
        (0x9BA0B4, 'عرض الحوار'),
    ]
    def write_raw_ct_4bpp(rom_buf: bytearray, ct: dict):
        """Write 4bpp tiles strictly 1:1 in row-major order (no tilemap deduplication)."""
        off = ct['off']
        w, h = ct['w'], ct['h']
        ts_off = ct['ts_off']
        grid = ct['grid']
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
            rom_buf[off + ts_off + k * 32:off + ts_off + (k + 1) * 32] = out

    for off, label in pause_btns:
        ct = decode_ct_4bpp(rom, off)
        # Keep original button border, bottom bevel (y=13), and selection arrows (x<24, x>=88) intact!
        # Exact verified original JP palette indices from KLONOA_JP.gba:
        #   - Unselected Yellow (bg=3):  fg=1 (crisp black), sh=8 (subtle gold shadow)
        #   - Selected Blue    (bg=10):  fg=12 (bright white/cream), sh=7 (dark navy shadow)
        bg_sample, _, _ = sample_rect_colors(ct['grid'], (24, 2, 88, 13))
        if bg_sample == 10:
            bg, fg, sh = 10, 12, 7
        else:
            bg, fg, sh = 3, 1, 8
        draw_rooyin_btn(ct['grid'], (24, 2, 88, 13), label, bg, fg, sh)
        write_raw_ct_4bpp(rom, ct)
    print(f'GameplayPack[12] pause buttons: {len(pause_btns)} OK')

    open(ROM, 'wb').write(rom)

    # Render quick preview of UIPack[1] and pause button
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from render_ct import render
    render(bytes(rom), 0x29114C, 2).save(os.path.join(PREV_DIR, 'uipack_1_ar.png'))
    render(bytes(rom), 0x28FE5C, 2).save(os.path.join(PREV_DIR, 'uipack_0_ar.png'))
    render(bytes(rom), 0x9B80F4, 2).save(os.path.join(PREV_DIR, 'pause_0_ar.png'))
    print('UI GRAPHICS PASS — 36 HUD/menu/save/pause graphics localized in-place')


if __name__ == '__main__':
    main()
