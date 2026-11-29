#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 -C hwaccelVideo=0 roms/base/KLONOA_JP.gba >/tmp/mgba_base.log 2>&1 & MGPID=$!
sleep 10
WID=$(xdotool search --name "mGBA" 2>/dev/null | head -1)
echo "WID=$WID"
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1
xdotool key --clearmodifiers F12
sleep 3
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
for f in sorted(glob.glob('build/KLONOA_JP-*.png'))[-3:]:
    im=Image.open(f).convert('RGB'); print(f, ImageStat.Stat(im).var)
PY
