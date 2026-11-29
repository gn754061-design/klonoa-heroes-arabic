#!/bin/bash
# Visual screenshot QA inside Docker: mGBA 0.10.5 + Xvfb + openbox + F12.
set -e
cd /sandbox
mkdir -p build/shots
export DISPLAY=:99
export LIBGL_ALWAYS_SOFTWARE=1
export SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/mgba_shot.log 2>&1 & MGPID=$!
sleep 10
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
if [ -z "$WID" ]; then echo "NO GAME WINDOW"; exit 1; fi
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1
# Boot logo frame
xdotool key --clearmodifiers F12
sleep 2
# Advance past the logo into the intro
xdotool key --clearmodifiers Return
sleep 2
for i in $(seq 1 10); do xdotool key --clearmodifiers x; sleep 0.18; done
sleep 2
xdotool key --clearmodifiers F12
sleep 2
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
files = sorted(glob.glob('build/KLONOA_AR-*.png'))
if not files:
    raise SystemExit('NO SCREENSHOTS CAPTURED')
good = 0
for f in files[-4:]:
    im = Image.open(f).convert('RGB')
    var = ImageStat.Stat(im).var
    print(f, im.size, 'variance', [round(v, 1) for v in var])
    if max(var) > 50:
        good += 1
if not good:
    raise SystemExit('ALL SCREENSHOTS BLANK')
print('SCREENSHOT PASS —', good, 'non-blank frame(s) captured inside Docker')
PY
