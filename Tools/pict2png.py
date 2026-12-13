#!/usr/bin/env python3
"""Minimal QuickDraw PICT (v1/v2) bitmap renderer -> PNG. Vector ops are skipped."""
import struct, sys, zlib

def unpackbits(src, n):
    out = bytearray(); i = 0
    while len(out) < n and i < len(src):
        c = src[i]; i += 1
        if c < 128:
            out += src[i:i+c+1]; i += c + 1
        elif c > 128:
            out += bytes([src[i]]) * (257 - c); i += 1
    return bytes(out[:n].ljust(n, b'\0'))

def png(path, w, h, rgb):
    raw = b''.join(b'\0' + bytes(rgb[y*w*3:(y+1)*w*3]) for y in range(h))
    def ch(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))

FIXED = {0x00:0,0x02:8,0x03:2,0x04:1,0x05:2,0x06:4,0x07:4,0x08:2,0x09:8,0x0A:8,0x0B:4,0x0C:4,0x0D:2,0x0E:4,0x0F:4,
         0x10:8,0x11:1,0x15:2,0x16:2,0x1A:6,0x1B:6,0x1C:0,0x1D:6,0x1E:0,0x1F:6,0x20:8,0x21:4,0x22:6,0x23:2,0xA0:2,0x0C00:24}

def render(d):
    top, left, bot, right = struct.unpack('>hhhh', d[2:10])
    W, H = right - left, bot - top
    canvas = bytearray(b'\xff' * W * H * 3)
    p = 10; v2 = d[p:p+2] == b'\x00\x11'
    if v2: p += 4
    else: p += 2
    while p < len(d):
        if v2:
            p += p & 1
            op = struct.unpack('>H', d[p:p+2])[0]; p += 2
        else:
            op = d[p]; p += 1
        if op == 0xFF or op == 0x00FF: break
        if op in (0x90, 0x91, 0x98, 0x99, 0x9A):
            if op == 0x9A: p += 4
            rb = struct.unpack('>H', d[p:p+2])[0]; p += 2
            pix = bool(rb & 0x8000) or op == 0x9A; rb &= 0x3fff
            bt, bl, bb, br = struct.unpack('>hhhh', d[p:p+8]); p += 8
            depth = 1; pal = [(255,255,255), (0,0,0)]
            if pix:
                packType = struct.unpack('>H', d[p+2:p+4])[0]
                depth = struct.unpack('>H', d[p+18:p+20])[0]; p += 36
                if op != 0x9A:
                    flags, n = struct.unpack('>HH', d[p+4:p+8]); n += 1; p += 8; pal = [(0,0,0)] * 256
                    for k in range(n):
                        v, r, g, b = struct.unpack('>HHHH', d[p:p+8]); p += 8
                        pal[k if flags & 0x8000 else v & 0xff] = (r >> 8, g >> 8, b >> 8)
            st, sl, sb, sr = struct.unpack('>hhhh', d[p:p+8]); p += 8
            dt, dl, db, dr = struct.unpack('>hhhh', d[p:p+8]); p += 8
            p += 2
            if op in (0x91, 0x99): p += struct.unpack('>H', d[p:p+2])[0]
            rows = bb - bt
            for y in range(rows):
                if rb < 8:
                    row = d[p:p+rb]; p += rb
                else:
                    if rb > 250: n = struct.unpack('>H', d[p:p+2])[0]; p += 2
                    else: n = d[p]; p += 1
                    row = unpackbits(d[p:p+n], rb); p += n
                yy = bt + y - top + (dt - st)
                if not (0 <= yy < H): continue
                for x in range(br - bl):
                    if depth == 1: c = (row[x >> 3] >> (7 - (x & 7))) & 1
                    elif depth == 2: c = (row[x >> 2] >> (6 - 2*(x & 3))) & 3
                    elif depth == 4: c = (row[x >> 1] >> (4 - 4*(x & 1))) & 15
                    else: c = row[x]
                    xx = bl + x - left + (dl - sl)
                    if 0 <= xx < W:
                        canvas[(yy*W+xx)*3:(yy*W+xx)*3+3] = bytes(pal[c])
            continue
        if op in FIXED: p += FIXED[op]
        elif op == 0x01 or 0x70 <= op <= 0x7F or 0x80 <= op <= 0x8F: p += struct.unpack('>H', d[p:p+2])[0]
        elif 0x30 <= op <= 0x37 or 0x40 <= op <= 0x47 or 0x50 <= op <= 0x57: p += 8
        elif 0x38 <= op <= 0x3F or 0x48 <= op <= 0x4F or 0x58 <= op <= 0x5F: pass
        elif 0x60 <= op <= 0x67: p += 12
        elif 0x68 <= op <= 0x6F: p += 4
        elif op == 0x28: p += 4; p += 1 + d[p]
        elif op in (0x29, 0x2A): p += 1; p += 1 + d[p]
        elif op == 0x2B: p += 2; p += 1 + d[p]
        elif op == 0xA1: p += 2; p += 2 + struct.unpack('>H', d[p:p+2])[0]
        elif op == 0x2C or op == 0x2E or 0x24 <= op <= 0x27: p += 2 + struct.unpack('>H', d[p:p+2])[0]
        else:
            print(f'  unknown op {op:#x} at {p}', file=sys.stderr); break
    return W, H, canvas

if __name__ == '__main__':
    import os
    os.makedirs(sys.argv[-1], exist_ok=True)
    for src in sys.argv[1:-1]:
        try:
            W, H, c = render(open(src, 'rb').read())
        except (IndexError, struct.error, ValueError) as e:
            print(f'  {src}: not rendered ({e})', file=sys.stderr); continue
        out = os.path.join(sys.argv[-1], os.path.basename(src) + '.png')
        png(out, W, H, c)
        print(out, W, H)
