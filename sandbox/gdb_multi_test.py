import socket

def pkt(d):
    b=d.encode(); return b'$'+b+b'#'+f'{sum(b)&0xff:02X}'.encode()

def read_reply(s):
    buf=b''
    while True:
        c=s.recv(1)
        if c in (b'+',b'-'): continue
        if c==b'$': buf=b''; continue
        if c==b'#': s.recv(2); s.sendall(b'+'); return buf.decode()
        buf+=c

for addr,n in [(0x0802E848,16),(0x0829666C,16),(0x080000A0,16)]:
    s=socket.create_connection(('127.0.0.1',2345),timeout=5); s.settimeout(4)
    s.sendall(b'\x03'); print('stop',read_reply(s)[:20])
    s.sendall(pkt(f'm{addr:x},{n:x}'))
    try: print(hex(addr),read_reply(s)[:60])
    except Exception as e: print(hex(addr),'ERR',repr(e))
    s.close()
