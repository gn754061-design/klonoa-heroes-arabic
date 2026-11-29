#!/bin/bash
cd /sandbox
apt-get update -qq >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends libegl1 libgles2 libxkbcommon-x11-0 >/dev/null 2>&1
mkdir -p /tmp/ai build/shots105
cp tools/mgba-0.10.5/mgba-appimage /tmp/ai/m
chmod +x /tmp/ai/m
cd /tmp/ai
./m --appimage-extract >/dev/null 2>&1
export LD_LIBRARY_PATH=/tmp/ai/squashfs-root/usr/lib
export DISPLAY=:99
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
/tmp/ai/squashfs-root/usr/bin/mgba-qt -1 /sandbox/build/KLONOA_AR.gba >/tmp/mgba105.log 2>&1 &
MGPID=$!
sleep 8
WID=$(xdotool search --name "mGBA" 2>/dev/null | head -1)
echo "WID=$WID"
if [ -n "$WID" ]; then
  xdotool key --clearmodifiers Return
  sleep 2
  for i in $(seq 1 14); do xdotool key --clearmodifiers x; sleep 0.15; done
  sleep 1
  xdotool key --clearmodifiers F12
  sleep 3
fi
kill $MGPID 2>/dev/null; kill $XPID 2>/dev/null
echo "=== shots ==="
find /sandbox /root /tmp -name '*.png' -newermt '-4 minutes' -printf '%p %s\n' 2>/dev/null | tail -12
echo "=== log ==="
grep -v -i 'alsa\|snd\|pcm' /tmp/mgba105.log | head -10
