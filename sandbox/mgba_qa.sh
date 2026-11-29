#!/bin/bash
# Headless mGBA QA inside the Docker Game Boy sandbox.
cd /sandbox
Xvfb :99 -screen 0 320x240x24 >/tmp/xvfb.log 2>&1 &
XPID=$!
sleep 2
export DISPLAY=:99
timeout -k 5 20 mgba -1 -C scripting.script=/sandbox/sandbox/qa.lua build/KLONOA_AR.gba >/tmp/mgba.log 2>&1
echo "mgba_exit=$?"
kill $XPID 2>/dev/null
echo "=== mGBA log ==="
head -40 /tmp/mgba.log
echo "=== screenshots ==="
ls -la build/qa_docker_*.png 2>/dev/null || echo none
