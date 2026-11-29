#!/bin/bash
# Capture title screen + main menu + opening dialogue screens in mGBA 0.10.5.
# Uses 200ms keydown/keyup holds so GBA 60Hz input polling never misses a press.
set -e
cd /sandbox
rm -rf build/shots_g2
mkdir -p build/shots_g2
rm -f build/KLONOA_AR-*.png

export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb_g2.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm_g2.log 2>&1 & WMPID=$!
sleep 2

mgba -1 build/KLONOA_AR.gba >/tmp/mgba_g2.log 2>&1 & MGPID=$!
sleep 12
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
if [ -z "$WID" ]; then echo "NO GAME WINDOW"; kill $MGPID $WMPID $XPID 2>/dev/null || true; exit 1; fi
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1

tap() {
  xdotool keydown --clearmodifiers "$1"
  sleep 0.22
  xdotool keyup "$1"
}

# Wait until PRESS START is up (tap Return once in case still on intro logos)
tap Return
sleep 4
# Shot 1: Title screen (PRESS START)
xdotool key --clearmodifiers F12
sleep 1

# Press START to enter title menu
tap Return
sleep 2.5
xdotool key --clearmodifiers F12
sleep 1

# Press A (x in mGBA SDL!) to select New Game (はじめから)
tap x
sleep 2.5
xdotool key --clearmodifiers F12
sleep 1

# Press A (x) again to confirm slot / start opening cutscene
tap x
sleep 4
xdotool key --clearmodifiers F12
sleep 1

# Advance through opening dialogue lines (press A = x with holds)
for step in 1 2 3 4 5 6 7 8 9 10; do
  tap x
  sleep 0.5
  tap x
  sleep 2.5
  xdotool key --clearmodifiers F12
  sleep 0.8
done

kill $MGPID 2>/dev/null || true
kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true

mv build/KLONOA_AR-*.png build/shots_g2/ 2>/dev/null || true
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
files = sorted(glob.glob('build/shots_g2/*.png'))
print('Captured', len(files), 'screenshots:')
for f in files:
    im = Image.open(f).convert('RGB')
    v = [round(x, 1) for x in ImageStat.Stat(im).var]
    print(' ', f, im.size, 'var=', v)
PY
