#!/usr/bin/env python3
"""Parse VETTE! 'OBJS' 3D model resources.

Layout (big-endian 16-bit words):
  size      total length in words minus 1 (resource length = (size+1)*2)
  nv        vertex count minus 1
  nv+1 vertices of 4 words: flag (always -1), x, y, z   (y grows downward)
            vertices 0..3 are a reference frame: origin, -X, +Z, +Y at distance 1000
  np        polygon count minus 1
  np+1 polygons: flag, color, n, n+1 vertex offsets (index*16, first repeated), 0xFFFF
"""
import struct

def parse(d):
    w = lambda o: struct.unpack('>h', d[o:o + 2])[0]
    nv = w(2) + 1
    verts = [struct.unpack('>hhhh', d[4 + 8 * i:12 + 8 * i])[1:] for i in range(nv)]
    p = 4 + 8 * nv
    npoly = w(p) + 1; p += 2
    polys = []
    for _ in range(npoly):
        flag, color, n = w(p), w(p + 2), w(p + 4); p += 6
        idx = [struct.unpack('>H', d[p + 2 * k:p + 2 * k + 2])[0] // 16 for k in range(n + 1)]
        p += 2 * (n + 1)
        if struct.unpack('>H', d[p:p + 2])[0] != 0xFFFF:
            raise ValueError(f'missing polygon terminator at {p}')
        p += 2
        polys.append((flag, color, idx[:-1]))
    return verts, polys, p
