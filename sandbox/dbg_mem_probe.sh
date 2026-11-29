#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
printf 'x/1 0x080000A0\nx/1 0x0802E84A\nx/1 0x0829666C\nquit\n' | timeout 8 mgba -d -1 build/KLONOA_AR.gba >/tmp/dbgmem.log 2>&1
kill $XPID 2>/dev/null
grep -v -i 'alsa\|snd\|pcm' /tmp/dbgmem.log | tail -20
