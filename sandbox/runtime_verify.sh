#!/bin/bash
# Runtime verification inside the unified Docker sandbox.
# mGBA's CLI debugger reads emulated memory deterministically.
set -e
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
printf 'x/1 0x080000A0\nx/1 0x0802E84A\nx/1 0x0829666C\nquit\n' \
  | timeout 10 /usr/games/mgba -d -1 build/KLONOA_AR.gba >/tmp/dbgcheck.log 2>&1 || true
kill $XPID 2>/dev/null
python3 scripts/check_dbg_output.py /tmp/dbgcheck.log
