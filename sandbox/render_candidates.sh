#!/bin/bash
cd /sandbox
mkdir -p build/shots
python3 scripts/render_ct.py 0x2679A4 build/shots/menu0.png 3
python3 scripts/render_ct.py 0x0A303B8 build/shots/start3.png 3
python3 scripts/render_ct.py 0x0A3B038 build/shots/start23.png 3
python3 scripts/render_ct.py 0x8A2C7C build/shots/textbox.png 2
ls -la build/shots/*.png
