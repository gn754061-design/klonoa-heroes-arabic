#!/bin/bash
cd /sandbox
export DISPLAY=:99
export LIBGL_ALWAYS_SOFTWARE=1
export QT_QUICK_BACKEND=software
export QT_XCB_GL_INTEGRATION=none
export SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 +extension GLX >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/mgba_sw.log 2>&1 & MGPID=$!
sleep 10
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
echo "title=$(xdotool getwindowname $WID 2>/dev/null)"
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1
xdotool key --window "$WID" --clearmodifiers F12
sleep 1
xdotool key --clearmodifiers F12
sleep 1
xdotool key --clearmodifiers alt+v
sleep 1
xdotool key --clearmodifiers s
sleep 3
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
python3 - <<'PY'
import glob
from PIL import Image, ImageStat
for f in sorted(glob.glob('build/KLONOA_AR-*.png'))[-2:]:
    im=Image.open(f).convert('RGB'); print(f, [round(v,1) for v in ImageStat.Stat(im).var])
PY
