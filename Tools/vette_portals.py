#!/usr/bin/env python3
"""Decode VETTE! portals: the trigger rectangles that move the car between (or within) the
street grid (MAPS 1000) and the freeway grid (MAPS 1100).

usage: vette_portals.py <game folder>
A block's QUAD header word 1 selects a trigger-zone list (pointer table at A5-16968): rectangles
{i16 z0, x0, z1, x1} in cell coordinates (z first: CODE 6 +0x40BC compares words 0 and 2 with z), ended by -1. When the car is inside a rectangle that is
in the portal list (A5-12474), the routine at the same index (A5-12294, ColorVette! CODE 6) runs.
Portal routines set the car's x/z to constants (often keeping its offset inside the cell) or shift
it, and may switch the active grid (A5-9478 <- A5-9464 streets / A5-9460 freeway).
Only placements that move the car somewhere else on the map are returned.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vette_quad import load, CELL, GRID_W, GRID_USED

TRIGGERS, ROUTINES, ZONES = -12474, -12294, -16968

def decode(c6, off):
    """Effects of a portal routine: {'set': {x/z: v}, 'add': {x/z: v}, 'grid': name, 'heading': deg}."""
    w = lambda q: struct.unpack('>h', c6[q:q + 2])[0]
    l = lambda q: struct.unpack('>i', c6[q:q + 4])[0]
    fx = {110: 'x', 114: 'z'}
    res, p = {'set': {}, 'add': {}, 'grid': None, 'heading': None}, off
    for _ in range(80):
        h = c6[p:p + 2].hex()
        if h == '4e75':
            break
        if h == '217c':                                   # move.l #v,d(a0)
            f = w(p + 6)
            if f in fx: res['set'][fx[f]] = l(p + 2)
            elif f == 12: res['heading'] = l(p + 2)
            p += 8
        elif h in ('06a8', '04a8') and w(p + 6) in fx:     # add/sub.l #v,d(a0)
            res['add'][fx[w(p + 6)]] = l(p + 2) * (1 if h == '06a8' else -1); p += 8
        elif h == '2b6d' and w(p + 4) == -9478:            # active grid
            res['grid'] = 'street' if w(p + 2) == -9464 else 'freeway'; p += 6
        else:
            p += 2
    return res

def portals(root):
    game, quads, street = load(root, 1000)
    freeway = load(root, 1100)[2]
    G = game.g
    rd = lambda n: open(os.path.join(root, 'Resources', 'ColorVette!', n), 'rb').read()
    c0, c6 = rd('CODE_0')[16:], rd('CODE_6')[4:]
    trig, a = [], TRIGGERS
    while G.l(a) != -1:
        trig.append(G.l(a)); a += 4
    zones = {}                                             # descriptor -> [(record address, rect)]
    for k, q in enumerate(quads):
        p, rects = G.l(ZONES + 4 * q['hdr'][1]), []
        while G.w(p) != -1 and len(rects) < 64:
            rects.append((p, [G.w(p + 2 * i) for i in range(4)])); p += 8
        zones[k] = rects
    out = []
    for k, rec in enumerate(trig):
        jt = G.l(ROUTINES + 4 * k)
        off = struct.unpack('>H', c0[(jt - 0x22) // 8 * 8:(jt - 0x22) // 8 * 8 + 2])[0]
        eff = decode(c6, off)
        if not eff['set'] and not eff['add']:
            continue                                       # trigger that does not move the car
        for grid, cells in (('street', street), ('freeway', freeway)):
            for i, c in enumerate(cells[:GRID_USED]):
                for p, (z0, x0, z1, x1) in zones[c[0]]:
                    if p != rec:
                        continue
                    ox, oz = (i % GRID_W) * CELL, (i // GRID_W) * CELL
                    cx, cz = ox + (x0 + x1) / 2, oz + (z0 + z1) / 2
                    dx = eff['set'].get('x', cx + eff['add'].get('x', 0))
                    dz = eff['set'].get('z', cz + eff['add'].get('z', 0))
                    to_grid = eff['grid'] or grid
                    inside_map = 0 <= dx < GRID_W * CELL and 0 <= dz < (GRID_USED // GRID_W) * CELL
                    if not inside_map or (to_grid == grid and int(dx // CELL) == i % GRID_W and int(dz // CELL) == i // GRID_W):
                        continue   # shared ramp rectangle seen from its own grid: no effect there
                    out.append({'id': k, 'grid': grid, 'cell': (i % GRID_W, i // GRID_W),
                                'rect': (ox + x0, oz + z0, ox + x1, oz + z1),
                                'to_grid': to_grid, 'to': (round(dx), round(dz)),
                                'shift': bool(eff['add']), 'heading': eff['heading'], 'routine': off})
    return out

# Trigger routines that do not move the car (ColorVette! CODE 6 offsets), read from their code.
ZONE_KINDS = {
    0x5998: ('finish', 'Finish line of course 1 (course byte 0); in course 4 it advances to the next stage'),
    0x55F8: ('finish', 'Finish line of course 2 (course byte 1); in course 4 it advances to the next stage'),
    0x59BE: ('finish', 'Finish line of course 3 (course byte 2); ends course 4 too'),
    0x5AB8: ('water', 'Off the edge into the bay: ends the drive (CODE 6 +0x5AB8)'),
    0x5A94: ('water', 'Waterfront: into the bay when past the cell diagonal (x + z > 2048)'),
    0x567E: ('repair', 'Repair stop: rings the cable car bell; stopping here repairs all damage'),
    0x584C: ('wall', 'Ramp guard rail: pushes the car back (street grid only)'),
    0x5864: ('wall', 'Ramp guard rail: pushes the car back (street grid only)'),
    0x532E: ('wall', 'Ramp wall: push vector from a per-block table (A5-12848)'),
    0x5A6E: ('bridge', 'Bay Bridge: holds the chase camera at most 60 units above the car (A5-9864)'),
    0x5A84: ('bridge', 'Bay Bridge: holds the chase camera at most 60 units above the car (A5-9864)'),
    0x54E6: ('grass', 'Grass: traction halved and the speed threshold lowered by 50 (flag A5-13452)'),
}

def zones(root):
    """Trigger rectangles whose routine does not move the car: finish lines, water, obstacles, walls."""
    game, quads, street = load(root, 1000)
    freeway = load(root, 1100)[2]
    G = game.g
    c0 = open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_0'), 'rb').read()[16:]
    trig, a = [], TRIGGERS
    while G.l(a) != -1:
        trig.append(G.l(a)); a += 4
    lists = {}
    for k, q in enumerate(quads):
        p, rects = G.l(ZONES + 4 * q['hdr'][1]), []
        while G.w(p) != -1 and len(rects) < 64:
            rects.append((p, [G.w(p + 2 * i) for i in range(4)])); p += 8
        lists[k] = rects
    out = []
    for k, rec in enumerate(trig):
        jt = G.l(ROUTINES + 4 * k)
        off = struct.unpack('>H', c0[(jt - 0x22) // 8 * 8:(jt - 0x22) // 8 * 8 + 2])[0]
        if off not in ZONE_KINDS:
            continue
        kind, text = ZONE_KINDS[off]
        for grid, cells in (('street', street), ('freeway', freeway)):
            for i, c in enumerate(cells[:GRID_USED]):
                for p, (z0, x0, z1, x1) in lists[c[0]]:
                    if p == rec:
                        ox, oz = (i % GRID_W) * CELL, (i // GRID_W) * CELL
                        out.append({'id': k, 'grid': grid, 'cell': (i % GRID_W, i // GRID_W), 'kind': kind, 'text': text,
                                    'rect': (ox + x0, oz + z0, ox + x1, oz + z1), 'routine': off})
    return out

if __name__ == '__main__':
    for z in zones(sys.argv[1]):
        print(f"zone #{z['id']:2d} {z['grid']:7s} cell {z['cell']} {z['kind']:6s} {z['text']}")
    for p in portals(sys.argv[1]):
        print(f"#{p['id']:2d} {p['grid']:7s} cell {p['cell']} -> {p['to_grid']:7s} {p['to']}{' (shift)' if p['shift'] else ''}  CODE 6 +0x{p['routine']:X}")
