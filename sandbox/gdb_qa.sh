#!/bin/bash
# Fully automated visual QA inside the unified Docker sandbox.
# mGBA runs under Xvfb with its GDB stub; a Python client reads VRAM and
# renders a PNG, so no X11 screenshot hotkey is needed.
set -e
cd /sandbox
mkdir -p build/shots
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
SDL_AUDIODRIVER=dummy mgba -g -1 build/KLONOA_AR.gba >/tmp/mgba_gdb.log 2>&1 &
MGPID=$!
sleep 8
# Advance the title screen with real keys (focus is already mGBA).
# Input can be injected here; the GDB stub is sensitive during active input,
# so capture the current rendered frame directly.
python3 scripts/gdb_capture.py build/shots/gdb_frame.png
kill $MGPID 2>/dev/null
kill $XPID 2>/dev/null
echo "=== captured ==="
ls -la build/shots/gdb_frame.png
