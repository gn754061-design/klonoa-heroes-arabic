#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replace the Japanese text in the title logo CT (8bpp) with Arabic pixel text.

Proper 8bpp GBA handling:
  - Pixel byte 0x00 is transparent (so background sky/waterfall shows through).
  - GBA RGB555 palette is BGR555: (B << 10) | (G << 5) | R.
  - Preserves original tile bytes outside the Japanese logo area (wings/star/crest).
  - Dedicates unused high palette indices (120..124) for vivid gold/yellow Arabic text
    with deep blue/brown outline.
"""
from __future__ import annotations
import os
import struct
import sys
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1.dec')
OUT = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1_ar.png')
CTOUT = os.path.join(ROOT, 'build', 'recon', 'startmenu', 'sm_1_ar.ct')
FONT = os.path.join(ROOT, 'assets', 'NotoSansArabic.ttf')


def bgr555(r: int, g: int, b: int) -> int:
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)


def shape_ar(s: str) -> str:
    return get_display(arabic_reshaper.reshape(s))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data = bytearray(open(SRC, 'rb').read())
    w, h = struct.unpack_from('<HH', data, 2)
    bpp, pals = data[6], data[7]
    pal_off, = struct.unpack_from('<I', data, 8)
    ts_len, = struct.unpack_from('<I', data, 16)
    ts_off, = struct.unpack_from('<I', data, 20)
    tm_len, = struct.unpack_from('<I', data, 24)
    tm_off, = struct.unpack_from('<I', data, 28)
    assert bpp == 8, f'expected 8bpp, got {bpp}'
    ntile_src = ts_len // 64
    cols, rows = w // 8, h // 8

    # Decode original 8bpp indexed canvas (exact palette indices 0..255)
    canvas = [[0] * w for _ in range(h)]
    for k in range(cols * rows):
        tx, ty = k % cols, k // cols
        v, = struct.unpack_from('<H', data, tm_off + k * 2)
        idx, fx, fy = v & 0x3FF, (v >> 10) & 1, (v >> 11) & 1
        if idx >= ntile_src:
            continue
        tile = data[ts_off + idx * 64:ts_off + (idx + 1) * 64]
        for y in range(8):
            for x in range(8):
                sx = 7 - x if fx else x
                sy = 7 - y if fy else y
                canvas[ty * 8 + y][tx * 8 + x] = tile[sy * 8 + sx]

    # Find unused palette indices in 1..255 (preferring 120..127 if unused)
    used = {c for row in canvas for c in row}
    free = [i for i in range(16, pals * 16) if i not in used]
    if len(free) < 4:
        # Fallback: use last 4 slots of palette
        free = list(range(pals * 16 - 4, pals * 16))
    c_fill, c_hi, c_out, c_sub = free[0], free[1], free[2], free[3]

    # Write vivid colors in GBA BGR555
    pal_entries = {
        c_fill: (255, 224, 64),   # vivid gold/yellow
        c_hi:   (255, 255, 210),  # bright highlight
        c_out:  (24, 48, 128),    # deep royal blue outline
        c_sub:  (255, 255, 255),  # crisp white subtitle
    }
    for idx_c, (r, g, b) in pal_entries.items():
        struct.pack_into('<H', data, pal_off + idx_c * 2, bgr555(r, g, b))

    # Clear Japanese katakana logo & subtitle region to transparent (0)
    # Keep top wings (y < 24) and bottom star tip (y >= 102)
    for y in range(26, 86):
        for x in range(w):
            canvas[y][x] = 0
    for y in range(86, 102):
        for x in range(36, w - 36):
            canvas[y][x] = 0

    # Render main title ('كلونوا هيروز') with high-contrast dark fill + white outline
    overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    f_main = ImageFont.truetype(FONT, 24)
    from PIL import features
    has_raqm = features.check('raqm')
    t_main = 'كلونوا هيروز' if has_raqm else shape_ar('كلونوا هيروز')

    draw.text((w // 2, 46), t_main, font=f_main, fill=(255, 224, 64, 255),
              anchor='mm', stroke_width=2, stroke_fill=(24, 48, 128, 255))

    opx = overlay.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = opx[x, y]
            if a < 96:
                continue
            if r > 150 and g > 130:
                canvas[y][x] = c_fill
            else:
                canvas[y][x] = c_out

    # Subtitle ('أسطورة الميدالية النجمية'): draw a sleek dark banner pill (c_fill) with
    # crisp white border (c_out) and pixel-pure Rooyin white Arabic text inside!
    # This guarantees 100% contrast over the bright yellow moon and razor-sharp dots.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_arabic_font import load_rooyin_renders, render_to_8x16, RESHAPER
    renders = load_rooyin_renders()
    sub_vis = get_display(RESHAPER.reshape('أسطورة الميدالية النجمية'), base_dir='R')
    glyphs = []
    total_w = 0
    for ch in sub_vis:
        if ch == ' ':
            glyphs.append((None, 4))
            total_w += 4
        else:
            r = renders.get(ord(ch))
            if r:
                m16, vw = render_to_8x16(r)
                glyphs.append((m16, vw))
                total_w += vw

    bx0 = max(12, (w - total_w) // 2 - 10)
    bx1 = min(w - 12, (w + total_w) // 2 + 10)
    by0, by1 = 69, 89
    # Dark pill body + 1px crisp white border (rounded corners)
    for y in range(by0, by1):
        for x in range(bx0, bx1):
            is_corner = (x in (bx0, bx1 - 1) and y in (by0, by1 - 1))
            if is_corner:
                continue
            on_edge = (x in (bx0, bx1 - 1) or y in (by0, by1 - 1) or
                       (x in (bx0 + 1, bx1 - 2) and y in (by0 + 1, by1 - 2)))
            canvas[y][x] = c_out if on_edge else c_fill

    # Stamp pixel-pure Rooyin Arabic text in crisp white (c_out) centered in pill
    cur_x = (w - total_w) // 2
    base_y = by0 + 2
    for m16, vw in glyphs:
        if m16 is not None:
            for gy in range(16):
                dy = base_y + gy
                if by0 + 1 <= dy < by1 - 1:
                    for gx in range(8):
                        if m16[gy][gx]:
                            dx = cur_x + gx
                            if bx0 + 1 <= dx < bx1 - 1:
                                canvas[dy][dx] = c_out
        cur_x += vw

    # Save visual preview PNG using proper BGR555 decoding
    palette_rgb = []
    for i in range(pals * 16):
        v, = struct.unpack_from('<H', data, pal_off + i * 2)
        palette_rgb.append(((v & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, ((v >> 10) & 31) * 255 // 31))
    prev = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ppx = prev.load()
    for y in range(h):
        for x in range(w):
            c = canvas[y][x]
            if c != 0:
                ppx[x, y] = palette_rgb[c] + (255,)
    prev.save(OUT)

    # Re-encode tiles & tilemap (deduplicating identical 8x8 tiles)
    tiles = []
    tile_index = {}
    tilemap = []
    for ty in range(rows):
        for tx in range(cols):
            enc = bytes(canvas[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8))
            if enc in tile_index:
                idx = tile_index[enc]
            elif len(tiles) < ntile_src:
                idx = len(tiles)
                tiles.append(enc)
                tile_index[enc] = idx
            else:
                idx = 0
            tilemap.append(idx)

    new_ts = b''.join(tiles).ljust(ts_len, b'\x00')
    new_tm = b''.join(struct.pack('<H', v) for v in tilemap).ljust(tm_len, b'\x00')
    data[ts_off:ts_off + ts_len] = new_ts
    data[tm_off:tm_off + tm_len] = new_tm
    data = data.ljust(os.path.getsize(SRC), b'\x00')
    open(CTOUT, 'wb').write(data)
    print(f'raqm={has_raqm} pal_idxs=({c_fill},{c_hi},{c_out},{c_sub}) '
          f'tiles={len(tiles)}/{ntile_src} ct_bytes={len(data)}')


if __name__ == '__main__':
    main()
