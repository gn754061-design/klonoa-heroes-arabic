#!/bin/bash
# Capture all 5 G2 canary sentences live in mGBA 0.10.5.
set -e
cd /sandbox
python3 scripts/run_g2_canary.py
rm -rf build/shots_canary
mkdir -p build/shots_canary
rm -f build/KLONOA_AR_canary-*.png

export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb_c.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm_c.log 2>&1 & WMPID=$!
sleep 2

mgba -1 build/KLONOA_AR_canary.gba >/tmp/mgba_c.log 2>&1 & MGPID=$!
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

# Skip logos -> PRESS START -> Title menu -> New Game
tap Return
sleep 3
tap Return
sleep 2
tap x
sleep 3.5

# Canary 1..5: wait for text to finish printing, take F12, then press A (x) to advance
for c in 1 2 3 4 5; do
  sleep 4.2
  xdotool key --clearmodifiers F12
  sleep 0.6
  tap x
  sleep 0.4
  tap x
done

kill $MGPID 2>/dev/null || true
kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true

mv build/KLONOA_AR_canary-*.png build/shots_canary/ 2>/dev/null || true
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
files = sorted(glob.glob('build/shots_canary/*.png'))
print('G2 Canary captured', len(files), 'frames:')
for f in files:
    im = Image.open(f).convert('RGB')
    v = [round(x, 1) for x in ImageStat.Stat(im).var]
    print(' ', f, im.size, 'var=', v)
PY
