#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capture a GBA frame by reading mGBA's VRAM via the GDB remote stub.

Run mGBA with `-g` (GDB stub on port 2345), then:
  python3 scripts/gdb_capture.py build/shots/frame.png [host] [port]

Renders GBA mode-4 bitmap VRAM (240x160 8bpp) using the 256-color palette.
"""
from __future__ import annotations
import socket
import sys
from PIL import Image


class GDB:
    def __init__(self, host='127.0.0.1', port=2345):
        self.s = socket.create_connection((host, port), timeout=10)
        self.s.settimeout(10)

    @staticmethod
    def _packet(data: str) -> bytes:
        b = data.encode()
        chk = sum(b) & 0xFF
        return b'$' + b + b'#' + f'{chk:02X}'.encode()

    def send(self, data: str) -> str:
        import time
        time.sleep(0.05)  # mGBA's stub needs a small gap between packets
        self.s.sendall(self._packet(data))
        # Skip ack bytes and read a complete reply packet.
        buf = b''
        while True:
            c = self.s.recv(1)
            if not c:
                raise EOFError('gdb connection closed')
            if c in (b'+', b'-'):
                continue
            if c == b'$':
                buf = b''
                continue
            if c == b'#':
                self.s.recv(2)
                self.s.sendall(b'+')  # GDB RSP requires positive ack
                return buf.decode('latin1')
            buf += c

    def read_mem(self, addr: int, length: int) -> bytes:
        # mGBA's GDB stub rejects packets above 256 bytes (E06).
        out = bytearray()
        while len(out) < length:
            n = min(128, length - len(out))
            reply = self.send(f'm{addr + len(out):x},{n:x}')
            if reply.startswith('E'):
                raise RuntimeError(f'memory read error at 0x{addr + len(out):x}: {reply}')
            out.extend(bytes.fromhex(reply))
            if len(out) % (128 * 10) == 0:
                print(f'  read 0x{len(out):x}', flush=True)
        return bytes(out)

    def interrupt(self):
        self.s.sendall(b'\x03')
        # read the stop reply directly (the stub does not support '?')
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


def render(palette: bytes, vram: bytes) -> Image.Image:
    W, H = 240, 160
    img = Image.new('RGB', (W, H))
    px = img.load()
    pal = []
    for i in range(256):
        v = int.from_bytes(palette[i * 2:i * 2 + 2], 'little')
        r = ((v >> 10) & 31) * 255 // 31
        g = ((v >> 5) & 31) * 255 // 31
        b = (v & 31) * 255 // 31
        pal.append((r, g, b))
    for y in range(H):
        for x in range(W):
            px[x, y] = pal[vram[y * W + x]]
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'build/shots/frame.png'
    host = sys.argv[2] if len(sys.argv) > 2 else '127.0.0.1'
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 2345
    g = GDB(host, port)
    print('stop:', g.interrupt())
    import time
    time.sleep(3)  # let the stub settle after the interrupt
    # mGBA's GDB stub does not expose palette RAM; use a high-contrast
    # monochrome palette. VRAM indices are enough to verify glyph rendering.
    pal = bytes([0, 0]) + bytes([0xFF, 0x7F]) * 255
    vram = g.read_mem(0x06000000, 0x9600)  # 240*160
    img = render(pal, vram)
    img.save(out)
    print('saved', out, img.size, 'vram_head', vram[:8].hex())


if __name__ == '__main__':
    main()
