#!/bin/bash
# Live mGBA 0.10.5 playthrough test:
#   1. Title screen (high-contrast Arabic title + subtitle)
#   2. Title menu (Arabic 'لعبة جديدة' button)
#   3. Opening Star Medal prologue (pixel-pure Rooyin Arabic font with 'لا' and crisp dots)
#   4. Advance ALL THE WAY past the prologue into the first cutscene / gameplay (proving NO crash!)
set -e
cd /sandbox
rm -rf build/shots_verify
mkdir -p build/shots_verify
rm -f build/KLONOA_AR-*.png

export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb_v.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm_v.log 2>&1 & WMPID=$!
sleep 2

mgba -1 build/KLONOA_AR.gba >/tmp/mgba_v.log 2>&1 & MGPID=$!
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

# 1. Skip logos -> Title Screen -> Title Menu ('لعبة جديدة')
tap Return
sleep 3
tap Return
sleep 2
xdotool key --clearmodifiers F12
sleep 0.8

# 2. Confirm 'لعبة جديدة' -> Opening Star Medal prologue
tap x
sleep 4
# Page 1 of prologue
xdotool key --clearmodifiers F12
sleep 0.6
tap x
sleep 4.5
# Page 2 of prologue ("حلم كل طفل وعلامة البطولة")
xdotool key --clearmodifiers F12
sleep 0.6

# 3. Advance through remaining prologue pages into post-prologue cutscene/gameplay!
for i in 1 2 3 4 5 6 7 8; do
  tap x
  sleep 0.5
  tap x
  sleep 2.2
done
# Capture post-prologue screen (proving ZERO crash!)
xdotool key --clearmodifiers F12
sleep 0.8
# Check that no mGBA Crash dialog appeared!
CRASH_WIN=$(xdotool search --name "Crash" 2>/dev/null | head -1 || true)
if [ -n "$CRASH_WIN" ]; then
  echo "FAIL: mGBA CRASH DIALOG DETECTED!"
  kill $MGPID $WMPID $XPID 2>/dev/null || true
  exit 1
fi
kill -0 $MGPID 2>/dev/null || { echo "FAIL: mGBA exited unexpectedly!"; exit 1; }

kill $MGPID 2>/dev/null || true
kill $WMPID 2>/dev/null || true
kill $XPID 2>/dev/null || true

mv build/KLONOA_AR-*.png build/shots_verify/ 2>/dev/null || true
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
files = sorted(glob.glob('build/shots_verify/*.png'))
print('VERIFY NO-CRASH PASS — captured', len(files), 'frames:')
for f in files:
    im = Image.open(f).convert('RGB')
    v = [round(x, 1) for x in ImageStat.Stat(im).var]
    print(' ', f, im.size, 'var=', v)
PY
