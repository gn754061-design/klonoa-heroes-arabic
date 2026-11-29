import struct
d = open('build/recon/startmenu/sm_1.dec', 'rb').read()
n = d[7]
for p in range(n):
    cols=[]
    for i in range(16):
        v, = struct.unpack_from('<H', d, 32 + (p*16+i)*2)
        cols.append((((v>>10)&31)*255//31, ((v>>5)&31)*255//31, (v&31)*255//31))
    bright = sorted(enumerate(cols), key=lambda x:-(sum(x[1])))[:4]
    print('pal',p,'bright',[(i,c) for i,c in bright])
