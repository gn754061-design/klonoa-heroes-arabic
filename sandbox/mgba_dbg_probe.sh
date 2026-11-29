#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
printf 'help\nquit\n' | timeout 8 mgba -d -1 build/KLONOA_AR.gba >/tmp/dbg.log 2>&1
kill $XPID 2>/dev/null
echo "=== debugger output ==="
grep -v -i 'alsa\|snd\|pcm' /tmp/dbg.log | head -60
