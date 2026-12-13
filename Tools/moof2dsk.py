#!/usr/bin/env python3
"""Decode an Applesauce MOOF (Mac GCR 400K/800K) image to a raw sector image."""
import struct, sys

GCR = [0x96,0x97,0x9A,0x9B,0x9D,0x9E,0x9F,0xA6,0xA7,0xAB,0xAC,0xAD,0xAE,0xAF,0xB2,0xB3,
       0xB4,0xB5,0xB6,0xB7,0xB9,0xBA,0xBB,0xBC,0xBD,0xBE,0xBF,0xCB,0xCD,0xCE,0xCF,0xD3,
       0xD6,0xD7,0xD9,0xDA,0xDB,0xDC,0xDD,0xDE,0xDF,0xE5,0xE6,0xE7,0xE9,0xEA,0xEB,0xEC,
       0xED,0xEE,0xEF,0xF2,0xF3,0xF4,0xF5,0xF6,0xF7,0xF9,0xFA,0xFB,0xFC,0xFD,0xFE,0xFF]
DEC = {v: i for i, v in enumerate(GCR)}

def chunks(d):
    p = 12
    while p + 8 <= len(d):
        cid, ln = d[p:p+4], struct.unpack('<I', d[p+4:p+8])[0]
        yield cid, d[p+8:p+8+ln]
        p += 8 + ln

def nibbles(bits):
    out, cur = [], 0
    for b in bits:
        cur = ((cur << 1) | b) & 0xff
        if cur & 0x80:
            out.append(cur); cur = 0
    return out

def track_bits(d, start, nbits):
    raw = d[start*512:start*512 + (nbits+7)//8]
    bits = []
    for i in range(nbits):
        bits.append((raw[i >> 3] >> (7 - (i & 7))) & 1)
    return bits

def decode_data(nib, p):
    ca = cb = cc = 0
    out = bytearray()
    try:
        for i in range(0, 524, 3):
            vt = DEC[nib[p]]; va = DEC[nib[p+1]]; vb = DEC[nib[p+2]]
            p += 3
            vc = 0
            if i != 522:
                vc = DEC[nib[p]]; p += 1
            va |= (vt << 2) & 0xc0; vb |= (vt << 4) & 0xc0; vc |= (vt << 6) & 0xc0
            cc = ((cc << 1) | (cc >> 7)) & 0xff
            va ^= cc
            suma = ca + va + (cc & 1); ca = suma & 0xff
            out.append(va)
            vb ^= ca
            sumb = cb + vb + (suma >> 8); cb = sumb & 0xff
            out.append(vb)
            if i != 522:
                vc ^= cb
                cc = (cc + vc + (sumb >> 8)) & 0xff
                out.append(vc)
        vt = DEC[nib[p]]; xa = DEC[nib[p+1]] | ((vt << 2) & 0xc0)
        xb = DEC[nib[p+2]] | ((vt << 4) & 0xc0); xc = DEC[nib[p+3]] | ((vt << 6) & 0xc0)
    except (KeyError, IndexError):
        return None, False
    return bytes(out), (xa, xb, xc) == (ca, cb, cc)

def main(src, dst):
    d = open(src, 'rb').read()
    assert d[:4] == b'MOOF', 'not a MOOF file'
    info = tmap = trks = None
    for cid, body in chunks(d):
        if cid == b'INFO': info = body
        elif cid == b'TMAP': tmap = body
        elif cid == b'TRKS': trks = body
    disktype = info[1]
    sides = 2 if disktype == 2 else 1
    print(f'{src}: creator={info[4:36].decode().strip()} type={disktype} sides={sides}', file=sys.stderr)
    img = bytearray(); bad = 0; tags = bytearray()
    for trk in range(80):
        nsec = 12 - trk // 16
        for side in range(sides):
            idx = tmap[trk*2 + side]
            secs = {}
            if idx != 0xff:
                sb, bc, nb = struct.unpack('<HHI', trks[idx*8:idx*8+8])
                bits = track_bits(d, sb, nb)
                nib = nibbles(bits + bits)
                i = 0; cur = None
                while i < len(nib) - 710:
                    if nib[i:i+3] == [0xD5, 0xAA, 0x96]:
                        try:
                            t, s, sd = DEC[nib[i+3]], DEC[nib[i+4]], DEC[nib[i+5]]
                            cur = s
                        except KeyError:
                            cur = None
                        i += 3; continue
                    if nib[i:i+3] == [0xD5, 0xAA, 0xAD] and cur is not None:
                        data, ok = decode_data(nib, i + 4)
                        if data and (ok or cur not in secs):
                            if cur not in secs or not secs[cur][1]:
                                secs[cur] = (data, ok)
                        cur = None; i += 3; continue
                    i += 1
            for s in range(nsec):
                if s in secs and secs[s][1]:
                    tags += secs[s][0][:12]; img += secs[s][0][12:]
                else:
                    bad += 1
                    print(f'  bad/missing T{trk} S{side} sec{s}', file=sys.stderr)
                    tags += bytes(12); img += (secs[s][0][12:] if s in secs else bytes(512))
    open(dst, 'wb').write(img)
    open(dst + '.tags', 'wb').write(tags)
    print(f'  -> {len(img)} bytes, {bad} bad sectors', file=sys.stderr)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
