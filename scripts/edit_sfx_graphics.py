#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Localize the 16 floating combat SFX sprites in GameplayPack[14] (0x9BDF24 + 0x80c).

100% in-place 4bpp tile replacement (64 tiles = 16 sprites of 16x16 = 2048 bytes).
Zero ARM Thumb code edits, zero animation timing changes.

Original JP SFX words (drawn LTR as separate flying 16x16 sprites):
  - カ(5) キ(7) ー(3) ン(8) [orange] -> Arabic RTL 'طنن!'  (LTR: 5='!', 7='ن', 3='ن', 8='ط')
  - ゲ(1) シ(11) ッ(14)    [orange] -> Arabic RTL 'طق!'   (LTR: 1='!', 11='ق', 14='ط')
  - ス(12)                 [orange] -> Arabic     'فش'    (LTR: 12='×')
  - ド(0) カ(6) ッ(15)     [white]  -> Arabic RTL 'بوم'   (LTR: 0='م', 6='و', 15='ب')
  - ヒ(4) ラ(9) リ(10)     [white]  -> Arabic RTL 'فلت'   (LTR: 4='ت', 9='ل', 10='ف')
  - ゲ(2) ト(13)           [white]  -> Arabic RTL 'خذ'    (LTR: 2='ذ', 13='خ')
"""
from __future__ import annotations
import os
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
SFX_BASE = 0x9BDF24 + 0x80C

SPRITE_CHARS: dict[int, str] = {
    0: 'م',
    1: '!',
    2: 'ذ',
    3: 'ن',
    4: 'ت',
    5: '!',
    6: 'و',
    7: 'ن',
    8: 'ط',
    9: 'ل',
    10: 'ف',
    11: 'ق',
    12: '×',
    13: 'خ',
    14: 'ط',
    15: 'ب',
}


def find_bold_font() -> ImageFont.FreeTypeFont:
    candidates = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf',
        os.path.join(ROOT, 'assets', 'RooyinFree-Regular.ttf'),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, 13)
    return ImageFont.load_default()


def read_sprite_16x16(rom: bytes, sprite_idx: int) -> list[list[int]]:
    grid = [[0] * 16 for _ in range(16)]
    for k in range(4):
        to = SFX_BASE + (sprite_idx * 4 + k) * 32
        tx, ty = (k % 2) * 8, (k // 2) * 8
        for y in range(8):
            for x in range(8):
                b = rom[to + y * 4 + x // 2]
                grid[ty + y][tx + x] = (b & 0xF) if x % 2 == 0 else (b >> 4)
    return grid


def write_sprite_16x16(rom: bytearray, sprite_idx: int, grid: list[list[int]]):
    for k in range(4):
        to = SFX_BASE + (sprite_idx * 4 + k) * 32
        tx, ty = (k % 2) * 8, (k // 2) * 8
        out = bytearray(32)
        p = 0
        for y in range(8):
            row = grid[ty + y]
            for x in range(0, 8, 2):
                out[p] = (row[tx + x] & 0xF) | ((row[tx + x + 1] & 0xF) << 4)
                p += 1
        rom[to:to + 32] = out


def sample_sprite_colors(grid: list[list[int]]) -> tuple[int, int]:
    """Return (fill_idx, outline_idx) from an original 16x16 comic SFX sprite."""
    cnt: dict[int, int] = {}
    for row in grid:
        for c in row:
            if c != 0:
                cnt[c] = cnt.get(c, 0) + 1
    ranked = sorted(cnt.items(), key=lambda kv: -kv[1])
    fill = ranked[0][0] if len(ranked) > 0 else 1
    outline = ranked[1][0] if len(ranked) > 1 else 2
    return fill, outline


def render_comic_glyph(ch: str, font: ImageFont.FreeTypeFont, fill: int, outline: int) -> list[list[int]]:
    im = Image.new('L', (16, 16), 0)
    dr = ImageDraw.Draw(im)
    bbox = dr.textbbox((0, 0), ch, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    ox = (16 - tw) // 2 - bbox[0]
    oy = (16 - th) // 2 - bbox[1]
    dr.text((ox, oy), ch, fill=255, font=font)
    mask = [[1 if im.getpixel((x, y)) >= 110 else 0 for x in range(16)] for y in range(16)]
    # 1px thick outline + 1px drop shadow
    grid = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if mask[y][x]:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < 16 and 0 <= nx < 16 and not mask[ny][nx]:
                            grid[ny][nx] = outline
                if y + 1 < 16 and x + 1 < 16 and not mask[y + 1][x + 1]:
                    grid[y + 1][x + 1] = outline
    for y in range(16):
        for x in range(16):
            if mask[y][x]:
                grid[y][x] = fill
    return grid


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rom = bytearray(open(ROM, 'rb').read())
    font = find_bold_font()
    for idx, ch in SPRITE_CHARS.items():
        orig = read_sprite_16x16(rom, idx)
        fill, outline = sample_sprite_colors(orig)
        grid = render_comic_glyph(ch, font, fill, outline)
        write_sprite_16x16(rom, idx, grid)
    open(ROM, 'wb').write(rom)
    print('SFX GRAPHICS PASS — 16/16 floating hit SFX sprites localized in-place at 0x9BE730')


if __name__ == '__main__':
    main()
