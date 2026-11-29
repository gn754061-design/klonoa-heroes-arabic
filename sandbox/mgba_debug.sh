#!/bin/bash
# Diagnose mGBA X11 automation inside the unified sandbox.
cd /sandbox
mkdir -p build/shots
# Seed mGBA config so F12 writes into a known directory
mkdir -p /root/.config/mgba
cat > /root/.config/mgba/qt.ini <<'EOF'
[ports.qt]
screenshotPath=/sandbox/build/shots
fullscreen=false
width=480
height=320
EOF
export DISPLAY=:99
Xvfb :99 -screen 0 640x480x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
mgba -1 build/KLONOA_AR.gba >/tmp/mgba.log 2>&1 &
MGPID=$!
sleep 8
echo "=== window list ==="
xdotool search --onlyvisible --name "." 2>/dev/null | while read w; do
  echo "$w $(xdotool getwindowname $w 2>/dev/null)"
done
WID=$(xdotool search --name "mGBA" 2>/dev/null | head -1)
echo "WID=$WID"
if [ -n "$WID" ]; then
  xdotool windowactivate "$WID" 2>&1 || true
  sleep 1
  echo "focus: $(xdotool getwindowfocus getwindowname 2>/dev/null)"
  xdotool key --clearmodifiers Return
  sleep 2
  for i in $(seq 1 12); do xdotool key --clearmodifiers x; sleep 0.15; done
  sleep 1
  xdotool key --clearmodifiers F12
  sleep 1
  xdotool key --window "$WID" --clearmodifiers F12
  sleep 3
fi
echo "=== files after F12 (global) ==="
find /sandbox /root /tmp -name '*.png' -newermt '-3 minutes' -printf '%p %s\n' 2>/dev/null | tail -15
echo "=== qt.ini after run ==="
cat /root/.config/mgba/qt.ini 2>/dev/null | head -20
echo "=== mGBA log (non-ALSA) ==="
grep -v -i 'alsa\|snd\|pcm' /tmp/mgba.log | head -20
kill $MGPID 2>/dev/null
kill $XPID 2>/dev/null
