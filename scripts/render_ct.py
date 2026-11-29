#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a CT graphics file (with or without tilemap) to PNG."""
from __future__ import annotations
import os
import struct
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')


def render(data: bytes, off: int, scale: int = 1) -> Image.Image:
    w, h = struct.unpack_from('<HH', data, off + 2)
    bpp, pals = data[off + 6], data[off + 7]
    pal_off, = struct.unpack_from('<I', data, off + 8)
    ts_len, = struct.unpack_from('<I', data, off + 16)
    ts_off, = struct.unpack_from('<I', data, off + 20)
    tm_len, = struct.unpack_from('<I', data, off + 24)
    tm_off, = struct.unpack_from('<I', data, off + 28)
    tb = 32 if bpp == 4 else 64
    tiles = [data[off + ts_off + i * tb:off + ts_off + (i + 1) * tb]
             for i in range(ts_len // tb)]
    palette = []
    for i in range(max(1, pals) * 16):
        v, = struct.unpack_from('<H', data, off + pal_off + i * 2)
        r = ((v >> 10) & 31) * 255 // 31
        g = ((v >> 5) & 31) * 255 // 31
        b = (v & 31) * 255 // 31
        palette.append((r, g, b))
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = img.load()
    cols = w // 8
    n = (w // 8) * (h // 8)

    def tile_pixels(tile, pal):
        out = []
        for y in range(8):
            row = []
            for x in range(8):
                if bpp == 4:
                    byte = tile[y * 4 + x // 2]
                    c = (byte & 0xF) if x % 2 == 0 else (byte >> 4)
                else:
                    c = tile[y * 8 + x]
                row.append(palette[(c + pal * 16) % len(palette)] if c else (0, 0, 0, 0))
            out.append(row)
        return out

    for k in range(n):
        tx, ty = k % cols, k // cols
        if tm_len and tm_off:
            v, = struct.unpack_from('<H', data, off + tm_off + k * 2)
            idx, fx, fy, pal = v & 0x3FF, (v >> 10) & 1, (v >> 11) & 1, (v >> 12) & 0xF
        else:
            idx, fx, fy, pal = k, 0, 0, 0
        if idx >= len(tiles):
            continue
        pix = tile_pixels(tiles[idx], pal)
        for y in range(8):
            for x in range(8):
                sx, sy = (7 - x if fx else x), (7 - y if fy else y)
                c = pix[sy][sx]
                if c != (0, 0, 0):
                    px[tx * 8 + x, ty * 8 + y] = c
    if scale > 1:
        img = img.resize((w * scale, h * scale), Image.NEAREST)
    return img


def main():
    src = sys.argv[1]
    out = sys.argv[2]
    scale = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    if os.path.isfile(src):
        data = open(src, 'rb').read()
        off = 0
    else:
        data = open(ROM, 'rb').read()
        off = int(src, 0)
    img = render(data, off, scale)
    img.save(out)
    print(out, img.size)


if __name__ == '__main__':
    main()
