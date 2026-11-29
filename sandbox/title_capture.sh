#!/bin/bash
cd /sandbox
rm -f build/title_*.png
export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/title.log 2>&1 & MGPID=$!
sleep 12
for t in 1 2 3 4 5 6; do
  WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
  if [ -n "$WID" ]; then xdotool windowactivate --sync "$WID" 2>/dev/null || true; fi
  xdotool key --clearmodifiers F12
  sleep 2
done
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
ls -la build/title_*.png 2>/dev/null | head
