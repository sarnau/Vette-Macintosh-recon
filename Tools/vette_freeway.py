#!/usr/bin/env python3
"""Decode VETTE! freeway traffic data: FREE 1, FWTM 100, FWTP 100, JHPF 100.

usage: vette_freeway.py <Resources/VETTE!.Data dir> <out dir>
FREE 1    45 steering scripts (IDs 90-134), each 32 frames of signed (dx, dz) bytes added
          to a traffic car's position per frame (CODE 6 +0x155A).
FWTM 100  u16 count, then count x {u16 descriptor, u8 piece[4]}: the script a car on a
          freeway block (MAPS 1100 descriptor) takes for heading N, E, S, W (0 = leave).
FWTP 100  u16 count, then count x {u8 col, u8 row, (u8 col, u8 row, u8 piece) x 2}: when the
          player is in freeway cell (col, row), where a new car appears (first triple when
          the player heads north-ish, second when south-ish).
JHPF 100  39 x {i16 alternate piece, u16 x, u16 z, i8 heading/90, u8 0} for pieces 90-128:
          a spawned car's offset inside its cell and initial heading; every other spawn uses
          the alternate piece (the opposite lane).
Writes freeway_traffic.md and Freeway_traffic.png (scripts plotted, spawn cells on the map).
"""
import base64, os, struct, subprocess, sys

FIRST = 90
s8 = lambda b: b - 256 if b > 127 else b

def parse(src):
    rd = lambda n: open(os.path.join(src, n), 'rb').read()
    f = rd('FREE_1')
    free = {FIRST + k: [(s8(f[64 * k + 2 * i]), s8(f[64 * k + 2 * i + 1])) for i in range(32)] for k in range(len(f) // 64)}
    m = rd('FWTM_100'); n = struct.unpack('>h', m[:2])[0]
    fwtm = [struct.unpack('>H4B', m[2 + 6 * i:8 + 6 * i]) for i in range(n)]
    p = rd('FWTP_100'); n = struct.unpack('>h', p[:2])[0]
    fwtp = [tuple(p[2 + 8 * i:10 + 8 * i]) for i in range(n)]
    j = rd('JHPF_100')
    jhpf = {FIRST + i: struct.unpack('>hHHbB', j[8 * i:8 * i + 8]) for i in range(len(j) // 8)}
    return free, fwtm, fwtp, jhpf

def kind(k, steps):
    if 123 <= k <= 126:
        return 'straight ' + {123: 'east', 124: 'west', 125: 'north', 126: 'south'}[k]
    if 90 <= k <= 121:
        return f"quarter {(k - 90) % 4 + 1}/4 of a {'clockwise' if k < 106 else 'counter-clockwise'} turn"
    if k in (122, 127, 128, 129):
        return 'tight 90° ramp turn'
    return 'unused'

def main(src, out, city_dir):
    free, fwtm, fwtp, jhpf = parse(src)
    L = ['# VETTE! freeway traffic (FREE, FWTM, FWTP, JHPF)', '', '![paths](Freeway_traffic.png)', '',
         '## FREE 1: steering scripts', '',
         'Each script is 32 frames of signed (dx, dz) steps in world units per frame (x east, z north).', '',
         '| Piece | Kind | First step | Last step | Total displacement | Spawn offset x, z / heading (JHPF) | Alternate |', '|---:|---|---|---|---|---|---:|']
    for k, st in free.items():
        tot = (sum(a for a, b in st), sum(b for a, b in st))
        j = jhpf.get(k)
        js = f'{j[1]}, {j[2]} / {j[3] * 90}°' if j and (j[1] or j[2] or j[3]) else ''
        L.append(f'| {k} | {kind(k, st)} | {st[0]} | {st[-1]} | {tot} | {js} | {j[0] if j and j[0] else ""} |')
    L += ['', '## FWTM 100: script per freeway block and heading', '', '| Descriptor | N | E | S | W |', '|---:|---:|---:|---:|---:|']
    L += [f'| {d} | {n or "–"} | {e or "–"} | {s or "–"} | {w or "–"} |' for d, n, e, s, w in fwtm]
    L += ['', '## FWTP 100: spawn table', '', 'Player cell → spawn cell and script (heading north-ish / south-ish).', '',
          '| Player cell | Spawn (northbound) | Spawn (southbound) |', '|---|---|---|']
    L += [f'| {c},{r} | {a},{b} piece {pc} | {d},{e} piece {pd} |' for c, r, a, b, pc, d, e, pd in fwtp]
    open(os.path.join(out, 'freeway_traffic.md'), 'w').write('\n'.join(L) + '\n')
    figure(out, city_dir, free, fwtp)

def figure(out, city_dir, free, fwtp):
    W, H = 1700, 1150
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fcfcfb"/>',
         '<text x="20" y="30" font-size="16" font-weight="600" fill="#1a1a19">FREE steering scripts, integrated from the origin</text>',
         '<text x="20" y="48" font-size="11" fill="#5f5e5a">one grid square = one map cell (2048 units)</text>',
         '<text x="20" y="64" font-size="11" fill="#5f5e5a">blue: clockwise 90–105 · orange: counter-clockwise 106–121</text>',
         '<text x="20" y="80" font-size="11" fill="#5f5e5a">aqua: ramp turns 122, 127–129 · grey: straights 123–126</text>']
    cx, cy, sc = 240, 330, 0.0115
    for g in range(-8, 9):
        s.append(f'<line x1="{cx + g * 2048 * sc:.1f}" y1="{cy - 8 * 2048 * sc:.1f}" x2="{cx + g * 2048 * sc:.1f}" y2="{cy + 8 * 2048 * sc:.1f}" stroke="#eeede8"/>'
                 f'<line x1="{cx - 8 * 2048 * sc:.1f}" y1="{cy + g * 2048 * sc:.1f}" x2="{cx + 8 * 2048 * sc:.1f}" y2="{cy + g * 2048 * sc:.1f}" stroke="#eeede8"/>')
    def run(ids, x, z, col):
        pts = [(x, z)]
        for k in ids:
            for dx, dz in free[k]:
                x += dx; z += dz; pts.append((x, z))
        s.append('<polyline points="' + ' '.join(f'{cx + a * sc:.1f},{cy - b * sc:.1f}' for a, b in pts) +
                 f'" fill="none" stroke="{col}" stroke-width="2"/>')
        return x, z
    run(range(90, 106), -7125, 0, '#2a78d6')
    run(range(106, 122), 7211, 0, '#eb6834')
    for k, (x, z) in {122: (-4096, 6144), 127: (4096, 6144), 128: (-4096, -6144), 129: (4096, -6144)}.items():
        run([k], x, z, '#1baf7a')
    for k, (x, z) in {123: (-1024, -2048), 124: (1024, -3072), 125: (-512, -1024), 126: (512, 1024)}.items():
        run([k], x, z, '#8a8983')
    # spawn cells on the freeway plan
    png = os.path.join(city_dir, 'Freeway_top.png')
    b64 = base64.b64encode(open(png, 'rb').read()).decode()
    ox, oy, ps = 480, 60, 24 * 0.95
    s.append(f'<text x="{ox}" y="30" font-size="16" font-weight="600" fill="#1a1a19">FWTP spawn table on the freeway grid (MAPS 1100)</text>'
             f'<text x="{ox}" y="48" font-size="11" fill="#5f5e5a">ring = cell where the player is; dot = where the new car appears (blue northbound, orange southbound)</text>'
             f'<image x="{ox}" y="{oy}" width="{52 * ps:.0f}" height="{46 * ps:.0f}" xlink:href="data:image/png;base64,{b64}"/>')
    cell = lambda c, r: (ox + (c + .5) * ps, oy + (46 - r - .5) * ps)
    for c, r, a, b, pa, d, e, pd in fwtp:
        x, y = cell(c, r)
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="#1a1a19" stroke-width="1.2"/>')
        for (u, v), col in (((a, b), '#2a78d6'), ((d, e), '#eb6834')):
            x2, y2 = cell(u, v)
            s.append(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="3.5" fill="{col}" stroke="#fcfcfb" stroke-width="1"/>')
    s.append('</svg>')
    svg = os.path.join(out, 'Freeway_traffic.svg')
    open(svg, 'w').write('\n'.join(s))
    subprocess.run(['rsvg-convert', '-o', svg[:-4] + '.png', svg], check=True); os.remove(svg)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else sys.argv[2])
