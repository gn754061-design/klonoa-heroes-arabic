#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read Klonoa 'CT' graphics files and render Font_0 glyphs to PNG.

CT header (Graphics_File.cs:26-54):
  0x00 'CT'       2 bytes
  0x02 width      u16 (pixels)
  0x04 height     u16 (pixels)
  0x06 BPP        u8 (4 or 8)
  0x07 palettes   u8
  0x08 paletteOff u32 (relative to file start)
  0x0C tileSetW   u16
  0x0E tileSetH   u16
  0x10 tileSetLen u32 (bytes)
  0x14 tileSetOff u32
  0x18 tileMapLen u32
  0x1C tileMapOff u32

Glyphs are double-height: font index i uses tiles (row*cols+col) and
((row+1)*cols+col) with cols = width/8, row = i//cols, col = i%cols.
4bpp tile = 32 bytes, 8 rows of 4 byte-pairs (low nibble first).
"""
from __future__ import annotations
import os
import struct
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba')
OUT = os.path.join(ROOT, 'build', 'fonts')


class CT:
    def __init__(self, data: bytes, base: int):
        self.base = base
        magic = data[base:base + 2]
        if magic != b'CT':
            raise ValueError(f'not a CT file at 0x{base:X}: {magic!r}')
        (self.width, self.height) = struct.unpack_from('<HH', data, base + 2)
        self.bpp = data[base + 6]
        self.pal_count = data[base + 7]
        self.pal_off, = struct.unpack_from('<I', data, base + 8)
        self.ts_w, self.ts_h = struct.unpack_from('<HH', data, base + 12)
        self.ts_len, = struct.unpack_from('<I', data, base + 16)
        self.ts_off, = struct.unpack_from('<I', data, base + 20)
        self.tm_len, = struct.unpack_from('<I', data, base + 24)
        self.tm_off, = struct.unpack_from('<I', data, base + 28)
        self.palette = []
        p = base + self.pal_off
        for _ in range(self.pal_count * 16):
            v, = struct.unpack_from('<H', data, p)
            p += 2
            r = ((v >> 10) & 31) * 255 // 31
            g = ((v >> 5) & 31) * 255 // 31
            b = (v & 31) * 255 // 31
            self.palette.append((r, g, b, 0 if (v & 0x8000) else 255))
        self.tiles = []
        t = base + self.ts_off
        tile_bytes = 32 if self.bpp == 4 else 64
        for _ in range(self.ts_len // tile_bytes):
            self.tiles.append(data[t:t + tile_bytes])
            t += tile_bytes

    def tile_pixels(self, index: int, palette: int = 0) -> list[list[int]]:
        tile = self.tiles[index]
        rows = []
        for y in range(8):
            row = []
            if self.bpp == 4:
                for x in range(4):
                    b = tile[y * 4 + x]
                    row += [b & 0xF, b >> 4]
            else:
                row = list(tile[y * 8:y * 8 + 8])
            rows.append([(c + palette * 16) if c else 0 for c in row])
        return rows

    def glyph_pixels(self, font_index: int, palette: int = 0) -> list[list[int]]:
        cols = self.width // 8
        row, col = divmod(font_index, cols)
        top = row * cols + col
        bottom = (row + 1) * cols + col
        return self.tile_pixels(top, palette) + self.tile_pixels(bottom, palette)


def render_preview(ct: CT, count: int, cols: int = 24, scale: int = 2, out: str | None = None):
    cell_w, cell_h = 8 * scale, 16 * scale
    rows = (count + cols - 1) // cols
    img = Image.new('RGB', (cols * cell_w, rows * cell_h), (24, 24, 32))
    px = img.load()
    for i in range(count):
        gx, gy = (i % cols) * cell_w, (i // cols) * cell_h
        pix = ct.glyph_pixels(i)
        for y, row in enumerate(pix):
            for x, c in enumerate(row):
                rgb = ct.palette[c][:3] if c < len(ct.palette) else (255, 0, 255)
                for sy in range(scale):
                    for sx in range(scale):
                        px[gx + x * scale + sx, gy + y * scale + sy] = rgb
    if out:
        img.save(out)
    return img


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    data = open(ROM, 'rb').read()
    # UIPack pointer -> Font_0 is file index 15
    base = 0x0828FD20 - 0x08000000
    n = struct.unpack_from('<I', data, base)[0]
    offs = [struct.unpack_from('<I', data, base + 4 + 4 * i)[0] for i in range(n)]
    f0 = base + offs[15]
    ct = CT(data, f0)
    print(f'Font_0 at 0x{f0:X}: {ct.width}x{ct.height}, bpp={ct.bpp}, '
          f'palettes={ct.pal_count}, tiles={len(ct.tiles)}, slots={len(ct.tiles)//2}')
    render_preview(ct, len(ct.tiles) // 2, out=os.path.join(OUT, 'jp_font0_preview.png'))
    print('preview saved')


if __name__ == '__main__':
    main()
