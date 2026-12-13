#!/usr/bin/env python3
"""Rebuild the initialised A5 globals of an MPW 3 application from its %A5Init segment.

Re-implements the unpacking done by MPW's _DataInit (the packed data follows the
routine at segment offset 0x116):
  long size, long base (0 = A5 - size), word recordCount, word unused, then records:
    flag byte  bits 0-3 length (bit 4: one more byte, bit 11 of that: one more),
               bit 7 repeat count follows (unused by this version),
               bit 5 add the following <length>-byte value instead of copying,
               bit 6 add A5 to the long at this offset (pointer into globals)
    offset     2 bytes (bit 15 set: one more byte)
    data       <length> bytes (copy records)
usage: mpw_a5init.py <CODE resource of %A5Init> <out.bin>
"""
import struct, sys

def a5_globals(seg):
    """seg: %A5Init CODE resource including its 4-byte header.
    Returns (base, image, a5_relocs): image covers A5+base .. A5-1; a5_relocs are image offsets
    of longs that hold A5-relative values."""
    code = seg[4:]
    p = 0x116
    size, base = struct.unpack('>ii', code[p:p + 8]); p += 8
    base = base or -size
    count, _ = struct.unpack('>hh', code[p:p + 4]); p += 4
    img, relocs = bytearray(size), []
    for _ in range(count):
        f = code[p]; p += 1
        n = f & 15
        if f & 0x10:
            n = n << 8 | code[p]; p += 1
            if n & 0x800:
                n = (n & ~0x800) << 8 | code[p]; p += 1
        if f & 0x80:
            r = code[p]; p += 1
            if r & 0x80:
                r = (r & 0x7f) << 8 | code[p]; p += 1
                if r & 0x4000:
                    p += 1
        off = code[p] << 8 | code[p + 1]; p += 2
        if off & 0x8000:
            off = (off & 0x7fff) << 8 | code[p]; p += 1
        if f & 0x20:
            w = {1: 1, 2: 2}.get(n, 4)
            v = int.from_bytes(img[off:off + w], 'big') + int.from_bytes(code[p:p + n], 'big'); p += n
            img[off:off + w] = (v & ((1 << 8 * w) - 1)).to_bytes(w, 'big')
        else:
            img[off:off + n] = code[p:p + n]; p += n
        if f & 0x40:
            relocs.append(off)
    return base, bytes(img), relocs

class Globals:
    """Read big-endian values at A5-relative addresses."""
    def __init__(self, seg):
        self.base, self.img, self.relocs = a5_globals(seg)
    def w(self, a):
        return struct.unpack('>h', self.img[a - self.base:a - self.base + 2])[0]
    def l(self, a):
        return struct.unpack('>i', self.img[a - self.base:a - self.base + 4])[0]
    def bytes(self, a, n):
        return self.img[a - self.base:a - self.base + n]

if __name__ == '__main__':
    base, img, rel = a5_globals(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(img)
    print(f'A5{base:+d} .. A5-1: {len(img)} bytes, {len(rel)} A5 relocations')
