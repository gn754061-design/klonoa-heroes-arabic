import socket, time

def pkt(d):
    b=d.encode(); c=sum(b)&0xff
    return b'$'+b+b'#'+f'{c:02X}'.encode()

s=socket.create_connection(('127.0.0.1',2345),timeout=5); s.settimeout(3)
def read():
    buf=b''
    while True:
        c=s.recv(1)
        if c in (b'+',b'-'): continue
        if c==b'$': buf=b''; continue
        if c==b'#': s.recv(2); s.sendall(b'+'); return buf.decode()
        buf+=c
s.sendall(b'\x03'); print('stop',read())
for addr,n in [(0x05000000,0x10),(0x06000000,0x10),(0x6000000,0x100),(0x6000000,0x400),(0x03000000,0x10),(0x08000000,0x10)]:
    s.sendall(pkt(f'm{addr:x},{n:x}'))
    try: print(hex(addr),n,read()[:80])
    except Exception as e: print(hex(addr),n,'ERR',repr(e))
s.close()
