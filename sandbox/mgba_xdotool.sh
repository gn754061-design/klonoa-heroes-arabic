#!/bin/bash
# Headless mGBA QA via Xvfb + xdotool inside the Docker Game Boy sandbox.
cd /sandbox
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
export DISPLAY=:99
mgba -1 -C ports.qt.screenshotPath=/sandbox/build build/KLONOA_AR.gba >/tmp/mgba.log 2>&1 &
MGPID=$!
sleep 8
echo "=== windows ==="
xdotool search --name "mGBA" 2>/dev/null | head -5
WID=$(xdotool search --name "mGBA" 2>/dev/null | head -1)
if [ -n "$WID" ]; then
  xdotool windowactivate --sync "$WID" 2>/dev/null
  sleep 1
  xdotool key Return
  sleep 2
  for i in $(seq 1 16); do xdotool key x; sleep 0.2; done
  xdotool key F12
  sleep 2
fi
kill $MGPID 2>/dev/null
kill $XPID 2>/dev/null
echo "=== mGBA log (head) ==="
head -12 /tmp/mgba.log
echo "=== screenshots ==="
ls -la build/*AR*.png 2>/dev/null | tail -5 || echo none
