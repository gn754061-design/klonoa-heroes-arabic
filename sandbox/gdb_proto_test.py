import socket, time

def pkt(data):
    b=data.encode()
    c=sum(b)&0xff
    return b'$'+b+b'#'+f'{c:02X}'.encode()

s=socket.create_connection(('127.0.0.1',2345),timeout=5)
s.settimeout(3)
for cmd in ['?', 'qSupported', '\x03', '?', 'm5000000,10']:
    try:
        if cmd == '\x03':
            s.sendall(b'\x03')
        else:
            s.sendall(pkt(cmd))
        time.sleep(0.3)
        data=s.recv(4096)
        print(repr(cmd), '->', repr(data[:200]))
    except Exception as e:
        print(repr(cmd), 'ERR', repr(e))
s.close()
