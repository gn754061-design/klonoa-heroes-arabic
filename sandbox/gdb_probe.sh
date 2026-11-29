#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
SDL_AUDIODRIVER=dummy mgba -g -1 build/KLONOA_AR.gba >/tmp/mgba_gdb.log 2>&1 &
MGPID=$!
sleep 10
echo "=== processes ==="
ps aux | grep -i mgba | grep -v grep | head -5
echo "=== listening ports ==="
cat /proc/net/tcp | head -12
echo "=== log ==="
grep -v -i 'alsa\|snd\|pcm' /tmp/mgba_gdb.log | head -20
echo "=== connect test ==="
python3 - <<'PY'
import socket
try:
    s=socket.create_connection(('127.0.0.1',2345),timeout=3)
    print('connected', s.recv(100))
except Exception as e:
    print('FAIL',repr(e))
PY
kill $MGPID 2>/dev/null; kill $XPID 2>/dev/null
