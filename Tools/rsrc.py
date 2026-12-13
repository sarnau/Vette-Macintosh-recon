#!/usr/bin/env python3
"""Parse MacBinary files: list resources; optionally dump to directory."""
import struct, sys, os, collections

def macbin(path):
    d = open(path, 'rb').read()
    name = d[2:2+d[1]].decode('mac_roman')
    typ, cre = d[65:69], d[69:73]
    dlen, rlen = struct.unpack('>II', d[83:91])
    dstart = 128
    rstart = dstart + ((dlen + 127) // 128) * 128
    return name, typ, cre, d[dstart:dstart+dlen], d[rstart:rstart+rlen]

def resources(r):
    if len(r) < 16: return []
    doff, moff, dlen, mlen = struct.unpack('>IIII', r[:16])
    m = r[moff:moff+mlen]
    tl_off, nl_off = struct.unpack('>HH', m[24:28])
    tl = m[tl_off:]
    ntypes = struct.unpack('>H', tl[:2])[0] + 1
    out = []
    for i in range(ntypes):
        t, n, ro = struct.unpack('>4sHH', tl[2+i*8:10+i*8])
        for j in range(n + 1):
            rid, nmo, attr_off, _ = struct.unpack('>hHII', tl[ro+j*12:ro+j*12+12])
            attr = attr_off >> 24; off = attr_off & 0xffffff
            nm = ''
            if nmo != 0xffff:
                p = nl_off + nmo; nm = m[p+1:p+1+m[p]].decode('mac_roman')
            ln = struct.unpack('>I', r[doff+off:doff+off+4])[0]
            out.append((t.decode('mac_roman'), rid, nm, attr, r[doff+off+4:doff+off+4+ln]))
    return out

if __name__ == '__main__':
    for p in sys.argv[1:]:
        if p.startswith('--'): continue
        name, typ, cre, data, rf = macbin(p)
        rs = resources(rf)
        print(f'== {name}  [{typ.decode("mac_roman")}/{cre.decode("mac_roman")}] data={len(data)} rsrc={len(rf)} resources={len(rs)}')
        agg = collections.OrderedDict()
        for t, rid, nm, attr, body in rs:
            agg.setdefault(t, []).append((rid, nm, len(body)))
        for t, lst in agg.items():
            tot = sum(x[2] for x in lst)
            ids = ', '.join(f'{i}{"("+n+")" if n else ""}:{l}' for i, n, l in lst[:12])
            print(f'  {t!r:8} n={len(lst):3} bytes={tot:7}  {ids}{" ..." if len(lst) > 12 else ""}')
        if '--dump' in sys.argv:
            od = os.path.join(os.path.dirname(p), 'rsrc', os.path.basename(p)[:-4])
            os.makedirs(od, exist_ok=True)
            open(os.path.join(od, '_datafork'), 'wb').write(data)
            for t, rid, nm, attr, body in rs:
                open(os.path.join(od, f'{t.replace("/", "_").replace(" ", "_")}_{rid}'), 'wb').write(body)
