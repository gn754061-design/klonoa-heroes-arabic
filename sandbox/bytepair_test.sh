#!/bin/bash
set -e
cd /sandbox
mkdir -p build/recon/bp
python3 - <<'PY'
import struct
d=open('roms/base/KLONOA_JP.gba','rb').read()
base=0x267940  # MenuPack (PF)
n=struct.unpack_from('<h', d, base+2)[0]
sizes=[struct.unpack_from('<i', d, base+4+4*i)[0] for i in range(n)]
rel=[struct.unpack_from('<I', d, base+4+4*n+4*i)[0] for i in range(n)]
anchor=base+4+8*n
for idx in (4, 8):  # Bestiary (compressed), Tutorials
    off=anchor+rel[idx]
    open(f'build/recon/bp/menu_{idx}.bp','wb').write(d[off:off+sizes[idx]])
    print(idx, hex(off), sizes[idx], d[off:off+8].hex())
PY
BP='/opt/BytePair/src/bin/Release/net10.0/KlonoaBytePairEncoder.dll'
for i in 4 8; do
  dotnet "$BP" -d "build/recon/bp/menu_${i}.bp" "build/recon/bp/menu_${i}.dec" 2>&1 | tail -2
done
python3 - <<'PY'
for i in (4,8):
    p=f'build/recon/bp/menu_{i}.dec'
    b=open(p,'rb').read()
    print(i,'decompressed bytes',len(b),'header',b[:16].hex(' '))
PY
