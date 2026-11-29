#!/bin/bash
cd /sandbox
export DISPLAY=:99 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 & XPID=$!
sleep 2
openbox >/tmp/wm.log 2>&1 & WMPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/mg.log 2>&1 & MGPID=$!
sleep 10
WID=$(xdotool search --name "KLONOA" 2>/dev/null | head -1)
echo "WID=$WID"
xdotool windowactivate --sync "$WID" 2>/dev/null || true
sleep 1
echo "focus=$(xdotool getwindowfocus getwindowname 2>/dev/null)"
xdotool key --clearmodifiers F12
sleep 3
echo "=== all new pngs ==="
find / -name 'KLONOA_AR*.png' -newermt '-2 minutes' 2>/dev/null | head -10
echo "=== mg log ==="
grep -v -i 'alsa\|snd\|pcm' /tmp/mg.log | head -20
echo "=== config ==="
cat /root/.config/mgba/config.ini 2>/dev/null | grep -i -A2 -B2 screenshot | head -20
kill $MGPID 2>/dev/null; kill $WMPID 2>/dev/null; kill $XPID 2>/dev/null
