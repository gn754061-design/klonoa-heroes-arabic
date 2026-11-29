#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
/tmp/ai/squashfs-root/usr/bin/mgba-qt -1 build/KLONOA_AR.gba >/tmp/mgba105.log 2>&1 &
MGPID=$!
sleep 8
WID=$(xdotool search --name "mGBA" 2>/dev/null | head -1)
echo "WID=$WID"
if [ -n "$WID" ]; then
  xdotool key --clearmodifiers Return
  sleep 2
  for i in $(seq 1 14); do xdotool key --clearmodifiers x; sleep 0.15; done
  sleep 1
  xdotool key --clearmodifiers alt+v
  sleep 1
  xdotool key --clearmodifiers s
  sleep 3
fi
kill $MGPID 2>/dev/null; kill $XPID 2>/dev/null
echo "=== shots ==="
find /sandbox /root /tmp -name '*.png' -newermt '-4 minutes' -printf '%p %s\n' 2>/dev/null | grep -v 'hicolor\|DirIcon' | tail -12
