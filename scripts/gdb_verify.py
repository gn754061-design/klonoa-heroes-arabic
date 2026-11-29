#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Runtime verification against a live mGBA instance via its GDB stub.

Proves the built ROM is actually loaded in the emulator and that our
Arabic font / VWF patches are present in emulated ROM memory.
"""
from __future__ import annotations
import socket
import sys


def pkt(d: str) -> bytes:
    b = d.encode()
    return b'$' + b + b'#' + f'{sum(b) & 0xFF:02X}'.encode()


class Stub:
    def __init__(self, host='127.0.0.1', port=2345):
        self.s = socket.create_connection((host, port), timeout=5)
        self.s.settimeout(5)

    def read(self) -> str:
        buf = b''
        while True:
            c = self.s.recv(1)
            if c in (b'+', b'-'):
                continue
            if c == b'$':
                buf = b''
                continue
            if c == b'#':
                self.s.recv(2)
                self.s.sendall(b'+')
                return buf.decode('latin1')
            buf += c

    def cmd(self, data: str) -> str:
        self.s.sendall(pkt(data))
        return self.read()

    def interrupt(self) -> str:
        self.s.sendall(b'\x03')
        return self.read()

    def mem(self, addr: int, n: int) -> bytes:
        out = bytearray()
        while len(out) < n:
            k = min(128, n - len(out))
            r = self.cmd(f'm{addr + len(out):x},{k:x}')
            if r.startswith('E'):
                raise RuntimeError(r)
            out.extend(bytes.fromhex(r))
        return bytes(out)


def main():
    g = Stub()
    print('stop:', g.interrupt())
    title = g.mem(0x080000A0, 16)
    # The stub prefers 4-byte aligned reads; read a aligned window and slice.
    w = g.mem(0x0802E848, 16)
    vwf = w[2:10]
    font0 = g.mem(0x0829666C, 32)
    print('title bytes:', title.hex())
    print('VWF bytes  :', vwf.hex())
    print('Font_0 head:', font0[:16].hex())
    checks = {
        'game title': title.startswith(b'KLONOAHEROES'),
        'VWF patch': vwf == bytes.fromhex('044838f0c4fc0000'),
        'font present': font0[:2] == b'CT',
    }
    for k, v in checks.items():
        print(('PASS' if v else 'FAIL'), k)
    if not all(checks.values()):
        sys.exit(1)
    print('RUNTIME PASS — live mGBA holds the Arabic build')


if __name__ == '__main__':
    main()
