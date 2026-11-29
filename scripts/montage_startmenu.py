#!/usr/bin/env python3
import os
import sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_ct import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data = open(os.path.join(ROOT, 'roms', 'base', 'KLONOA_JP.gba'), 'rb').read()
offs = [0xA303B8 + i * 0x8A0 for i in range(20)]  # files 3..22 stride 2208
imgs = []
for i, off in enumerate(offs):
    try:
        im = render(data, off, 2)
    except Exception as e:
        print(i, 'ERR', e)
        continue
    imgs.append((i + 3, im))
out = Image.new('RGB', (480, len(imgs) * 20), (0, 0, 0))
d = ImageDraw.Draw(out)
for k, (idx, im) in enumerate(imgs):
    out.paste(im.convert('RGB'), (0, k * 20))
    d.text((485, k * 20), str(idx), fill=(255, 255, 255))
out.save(os.path.join(ROOT, 'build', 'shots', 'startmenu_montage.png'))
print('saved', len(imgs))
