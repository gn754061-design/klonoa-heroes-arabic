#!/bin/bash
cd /sandbox
for spec in "0x028FE5C ui0" "0x029114C ui1" "0x029201C ui2" "0x0292C2C ui3" "0x02936FC ui4"; do
  set -- $spec
  python3 scripts/render_ct.py $1 build/shots/$2.png 1
done
