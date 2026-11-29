#!/bin/bash
cd /sandbox
for i in 0 1 2 3 4; do
  case $i in
    0) off=0x028FE5C;; 1) off=0x029114C;; 2) off=0x029201C;;
    3) off=0x0292C2C;; 4) off=0x02936FC;;
  esac
  python3 scripts/render_ct.py $off build/shots/ui$i.png 2
done
