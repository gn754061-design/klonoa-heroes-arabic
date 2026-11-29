#!/bin/bash
cd /sandbox
export DISPLAY=:99
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
SDL_AUDIODRIVER=dummy mgba -g -1 build/KLONOA_AR.gba >/tmp/mgba_gdb.log 2>&1 &
MGPID=$!
sleep 8
python3 /sandbox/sandbox/gdb_proto_test.py
kill $MGPID 2>/dev/null; kill $XPID 2>/dev/null
