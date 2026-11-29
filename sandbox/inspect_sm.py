import struct
for i in (1, 2):
    p = f'build/recon/startmenu/sm_{i}.dec'
    d = open(p, 'rb').read()
    print(i, len(d), d[:16].hex(' '))
    if d[:2] == b'CT':
        print('  dims', struct.unpack_from('<HH', d, 2), 'bpp', d[6], 'pals', d[7])
