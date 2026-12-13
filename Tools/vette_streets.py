#!/usr/bin/env python3
"""Decode VETTE! street names: STRT 200 with MAPS 3333 (navigation map) and the MAPS 1000/1100 class byte.

usage: vette_streets.py <game folder>
STRT 200       u16 count (185), then 12-byte Pascal strings (space padded).
MAPS 3333      52 x 47 cells of two u16, no header (CODE 6 +0x5FE2):
               word 0 low byte = STRT index of the north-south street on the cell's west edge,
               word 1 low byte = STRT index of the east-west street on the cell's north edge.
               The dashboard shows the street and cross street picked from these by heading (+0x5FFE).
MAPS 1000 word 1, bits 13-15 = k: a street running through the cell (diagonal or curved):
               STRT 168 + k (Cervantes, Columbus, Embarcadero, Market, Ocean, tunnel) (+0x641C).
MAPS 1100 word 1: freeway name STRT 149 + (bits 13-15) + 8 * (bits 8-9) (+0x6544).
MAPS 4444/4445 are not names: two bytes per cell = pixel position on the on-screen course map
(x + A5-13288, y + 214), used to plot the car (+0x48BC).
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vette_quad import GRID_W, GRID_USED, parse_maps

def load_names(root):
    d = open(os.path.join(root, 'Resources', 'VETTE!.Data', 'STRT_200'), 'rb').read()
    n = struct.unpack('>h', d[:2])[0]
    return [d[2 + 12 * i + 1:2 + 12 * i + 1 + d[2 + 12 * i]].decode('mac_roman').strip() for i in range(n)]

def cell_names(root):
    """Per cell (index row * 52 + col): dict(ns, ew, through) for the streets, dict(fw) for the freeway."""
    names = load_names(root)
    rd = lambda n: open(os.path.join(root, 'Resources', 'VETTE!.Data', n), 'rb').read()
    nav = rd('MAPS_3333')
    street, freeway = parse_maps(rd('MAPS_1000')), parse_maps(rd('MAPS_1100'))
    nm = lambda i: names[i] if 0 < i < len(names) and names[i] not in ('', 'water') else None
    out = []
    for i in range(GRID_W * 47):
        w0, w1 = struct.unpack('>HH', nav[4 * i:4 * i + 4])
        cls = street[i][2] << 8
        k = cls >> 13
        fcls = freeway[i][2] << 8
        fw = nm(149 + (fcls >> 13) + ((fcls & 0x300) >> 5)) if freeway[i][0] and fcls else None
        out.append({'ns': nm(w0 & 0xff), 'ew': nm(w1 & 0xff), 'through': nm(168 + k) if k else None, 'fw': fw})
    return out

def runs(cells, key, axis):
    """Group consecutive cells with the same name along columns (axis 'ns') or rows (axis 'ew' / others).
    Returns [(name, (col0, row0), (col1, row1))]."""
    out = []
    rows = GRID_USED // GRID_W
    lines = ([[(c, r) for r in range(rows)] for c in range(GRID_W)] if axis == 'ns' else
             [[(c, r) for c in range(GRID_W)] for r in range(rows)])
    for line in lines:
        cur, start = None, None
        for c, r in line + [(None, None)]:
            n = cells[r * GRID_W + c][key] if c is not None else None
            if n != cur:
                if cur:
                    out.append((cur, start, prev))
                cur, start = n, (c, r)
            prev = (c, r)
    return out

def label_points(cells, key, spacing=6):
    """Label anchors for one name layer: connected groups of cells with the same name, one anchor about
    every `spacing` cells. Returns [(name, col, row)]."""
    rows, seen, out = GRID_USED // GRID_W, set(), []
    for start in range(GRID_W * rows):
        name = cells[start][key]
        if not name or start in seen:
            continue
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            i = stack.pop(); comp.append(i)
            c, r = i % GRID_W, i // GRID_W
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                j = (r + dr) * GRID_W + c + dc
                if 0 <= c + dc < GRID_W and 0 <= r + dr < rows and j not in seen and cells[j][key] == name:
                    seen.add(j); stack.append(j)
        picked = []
        cx = sum(i % GRID_W for i in comp) / len(comp); cz = sum(i // GRID_W for i in comp) / len(comp)
        for i in sorted(comp, key=lambda i: (i % GRID_W - cx) ** 2 + (i // GRID_W - cz) ** 2):
            c, r = i % GRID_W, i // GRID_W
            if all(max(abs(c - a), abs(r - b)) >= spacing for a, b in picked):
                picked.append((c, r))
        out += [(name, c, r) for c, r in picked]
    return out

if __name__ == '__main__':
    cells = cell_names(sys.argv[1])
    for key, axis in (('ns', 'ns'), ('ew', 'ew'), ('through', 'ew'), ('fw', 'ew')):
        rs = runs(cells, key, axis)
        print(key, len({r[0] for r in rs}), 'names,', len(rs), 'runs; e.g.', sorted({r[0] for r in rs})[:12])
