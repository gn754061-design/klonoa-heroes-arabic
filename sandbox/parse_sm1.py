import struct
d = open('build/recon/startmenu/sm_1.dec', 'rb').read()
w, h = struct.unpack_from('<HH', d, 2)
print('magic', d[:2], 'w', w, 'h', h, 'bpp', d[6], 'pals', d[7])
for name, off, fmt in [('pal_off', 8, '<I'), ('ts_w', 12, '<H'), ('ts_h', 14, '<H'),
                       ('ts_len', 16, '<I'), ('ts_off', 20, '<I'),
                       ('tm_len', 24, '<I'), ('tm_off', 28, '<I')]:
    print(name, struct.unpack_from(fmt, d, off)[0])
print('file len', len(d))
