#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Localize the 6 Title Menu buttons in GameplayPack[47] (0xB1C910, AN file).

Buttons:
  Frame 0 (yellow unselected) / Frame 1 (blue selected): لعبة جديدة  (New Game)
  Frame 2 (yellow unselected) / Frame 3 (blue selected): متابعة      (Continue)
  Frame 4 (yellow unselected) / Frame 5 (blue selected): الموسيقى    (Music Player)

Uses the pixel-pure Rooyin Arabic bitmap renderer so every letter and dot is crisp
at 16px button height. Preserves all borders, rounded corners, and yellow arrows.
"""
from __future__ import annotations
import os
import struct
import sys

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_arabic_font import load_rooyin_renders, render_to_8x16, RESHAPER

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, 'build', 'KLONOA_AR.gba')
PREV = os.path.join(ROOT, 'build', 'recon', 'title_menu_ar.png')
AN_OFF = 0xB1C910
TS_OFF = 0x26C
PAL_OFF = 0x136C


def unpack_sprite(rom: bytes, tile_base: int, sw: int, sh: int) -> list[list[int]]:
    cols, rows = sw // 8, sh // 8
    grid = [[0] * sw for _ in range(sh)]
    t = 0
    for ty in range(rows):
        for tx in range(cols):
            to = AN_OFF + TS_OFF + (tile_base + t) * 32
            tile = rom[to:to + 32]
            for y in range(8):
                for x in range(8):
                    b = tile[y * 4 + x // 2]
                    grid[ty * 8 + y][tx * 8 + x] = (b & 0xF) if x % 2 == 0 else (b >> 4)
            t += 1
    return grid


def pack_sprite(rom: bytearray, tile_base: int, grid: list[list[int]]):
    sh, sw = len(grid), len(grid[0])
    cols, rows = sw // 8, sh // 8
    t = 0
    for ty in range(rows):
        for tx in range(cols):
            to = AN_OFF + TS_OFF + (tile_base + t) * 32
            out = bytearray(32)
            p = 0
            for y in range(8):
                for x in range(0, 8, 2):
                    out[p] = (grid[ty * 8 + y][tx * 8 + x] & 0xF) | (
                        (grid[ty * 8 + y][tx * 8 + x + 1] & 0xF) << 4
                    )
                    p += 1
            rom[to:to + 32] = out
            t += 1


def draw_rooyin_text(grid: list[list[int]], x0: int, x1: int, y0: int, y1: int,
                     text: str, bg: int, fg: int, shadow: int, renders: dict):
    # Clear interior strip
    for y in range(y0, y1):
        for x in range(x0, x1):
            grid[y][x] = bg
    vis = get_display(RESHAPER.reshape(text), base_dir='R')
    glyphs = []
    total_w = 0
    for ch in vis:
        if ch == ' ':
            glyphs.append((None, 4))
            total_w += 4
            continue
        r = renders.get(ord(ch))
        if not r:
            continue
        m16, vw = render_to_8x16(r)
        glyphs.append((m16, vw))
        total_w += vw

    # Center horizontally inside [x0, x1)
    cx = x0 + max(0, (x1 - x0 - total_w) // 2)
    # Shift vertical baseline so 16px glyph sits nicely inside 12px interior (rows 2..13)
    y_shift = -2
    cur_x = cx
    # Pass 1: drop shadow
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
    # Pass 2: foreground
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


def compose_sprites(rom: bytes, specs: list[tuple[int, int, int]]) -> list[list[int]]:
    total_w = sum(sw for _, sw, _ in specs)
    sh = specs[0][2]
    full = [[0] * total_w for _ in range(sh)]
    ox = 0
    for tb, sw, _ in specs:
        g = unpack_sprite(rom, tb, sw, sh)
        for y in range(sh):
            for x in range(sw):
                full[y][ox + x] = g[y][x]
        ox += sw
    return full


def write_sprites(rom: bytearray, specs: list[tuple[int, int, int]], full: list[list[int]]):
    ox = 0
    for tb, sw, sh in specs:
        g = [row[ox:ox + sw] for row in full]
        pack_sprite(rom, tb, g)
        ox += sw


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rom = bytearray(open(ROM, 'rb').read())
    renders = load_rooyin_renders()

    # Palette colors in GP[47]:
    # Yellow unselected button: bg=3 (yellow), fg=7 (dark navy), shadow=4 (gold)
    # Blue selected button:     bg=10 (blue),  fg=3 (yellow),    shadow=7 (dark navy)
    # First clean the shared right-cap tiles (t@16..24 yellow, t@40..48 blue) left-side text remnants
    for tb, bg in [(16, 3), (40, 10)]:
        cap = unpack_sprite(rom, tb, 32, 16)
        for y in range(2, 14):
            for x in range(0, 14):
                cap[y][x] = bg
        pack_sprite(rom, tb, cap)

    # Frame 0 (yellow) & Frame 1 (blue): لعبة جديدة (fit inside x=8..64 so shared cap untouched & 'ل' never clips)
    f0_specs = [(0, 32, 16), (8, 32, 16), (16, 32, 16)]
    g0 = compose_sprites(rom, f0_specs)
    draw_rooyin_text(g0, 8, 64, 2, 14, 'لعبة جديدة', bg=3, fg=7, shadow=4, renders=renders)
    write_sprites(rom, f0_specs[:2], [r[:64] for r in g0])

    f1_specs = [(24, 32, 16), (32, 32, 16), (40, 32, 16)]
    g1 = compose_sprites(rom, f1_specs)
    draw_rooyin_text(g1, 10, 64, 2, 14, 'لعبة جديدة', bg=10, fg=3, shadow=7, renders=renders)
    write_sprites(rom, f1_specs[:2], [r[:64] for r in g1])

    # Frame 2 (yellow) & Frame 3 (blue): متابعة
    f2_specs = [(48, 32, 16), (56, 32, 16), (16, 32, 16)]
    g2 = compose_sprites(rom, f2_specs)
    draw_rooyin_text(g2, 14, 64, 2, 14, 'متابعة', bg=3, fg=7, shadow=4, renders=renders)
    write_sprites(rom, f2_specs[:2], [r[:64] for r in g2])

    f3_specs = [(64, 32, 16), (72, 32, 16), (40, 32, 16)]
    g3 = compose_sprites(rom, f3_specs)
    draw_rooyin_text(g3, 16, 64, 2, 14, 'متابعة', bg=10, fg=3, shadow=7, renders=renders)
    write_sprites(rom, f3_specs[:2], [r[:64] for r in g3])

    # Frame 4 (yellow) & Frame 5 (blue): الموسيقى (112x16, unshared)
    f4_specs = [(80, 32, 16), (88, 32, 16), (96, 32, 16), (104, 16, 16)]
    g4 = compose_sprites(rom, f4_specs)
    draw_rooyin_text(g4, 8, 104, 2, 14, 'الموسيقى', bg=3, fg=7, shadow=4, renders=renders)
    write_sprites(rom, f4_specs, g4)

    f5_specs = [(108, 32, 16), (116, 32, 16), (124, 32, 16), (132, 16, 16)]
    g5 = compose_sprites(rom, f5_specs)
    draw_rooyin_text(g5, 14, 98, 2, 14, 'الموسيقى', bg=10, fg=3, shadow=7, renders=renders)
    write_sprites(rom, f5_specs, g5)

    open(ROM, 'wb').write(rom)

    # Render preview PNG of all 6 localized buttons
    pal = []
    for i in range(16):
        v, = struct.unpack_from('<H', rom, AN_OFF + PAL_OFF + i * 2)
        pal.append(((v & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, ((v >> 10) & 31) * 255 // 31))
    all_g = [
        compose_sprites(rom, f0_specs), compose_sprites(rom, f1_specs),
        compose_sprites(rom, f2_specs), compose_sprites(rom, f3_specs),
        compose_sprites(rom, f4_specs), compose_sprites(rom, f5_specs),
    ]
    im = Image.new('RGBA', (120, 6 * 20), (30, 30, 30, 255))
    px = im.load()
    for idx, g in enumerate(all_g):
        for y in range(len(g)):
            for x in range(len(g[0])):
                c = g[y][x]
                if c:
                    px[4 + x, idx * 20 + 2 + y] = pal[c] + (255,)
    im.resize((240, 240), Image.NEAREST).save(PREV)
    print('TITLE MENU PASS — 6/6 Start Menu buttons (New Game / Continue / Music) localized in GP[47]')


if __name__ == '__main__':
    main()
