#!/bin/bash
# Capture a sequence of frames while advancing through the game, to locate
# in-game Arabic dialogue for the G2 canary visual check.
cd /sandbox
mkdir -p build/shots
export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/canary.log 2>&1 & MGPID=$!
sleep 10
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1
xdotool key --clearmodifiers Return
sleep 2
for round in $(seq 1 8); do
  for i in $(seq 1 6); do xdotool key --clearmodifiers x; sleep 0.14; done
  sleep 1
  xdotool key --clearmodifiers F12
  sleep 1
done
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
for f in sorted(glob.glob('build/KLONOA_AR-*.png'))[-10:]:
    im=Image.open(f).convert('RGB')
    v=ImageStat.Stat(im).var
    print(f, [round(x) for x in v])
PY
