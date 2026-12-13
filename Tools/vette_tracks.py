#!/usr/bin/env python3
"""Parse VETTE! course resources ('CLST') and map grids ('MAPS').

CLST (big-endian 32-bit longs):
  start point (x, z) [more points ...] -1
  then repeated sections:  type, data..., -1
    type 4  waypoint(s): (x, z) pairs the route drives through
    type 2  teleport onto the street grid at the first (x, z), then drive to the second
    type 0  freeway run: entry (x, z) followed by freeway piece IDs (small ints)
    type 3  finish (end of list)
    type 1  only in the unused prototypes: (x, z) pairs
Prototype layout (CLST 104, 1200, never loaded): a 30-byte header (x1, z1, heading1,
x2, z2, heading2 as i32, then three i16) before the normal list; the header matches
the start-position records the shipped game keeps in its globals (A5-20600).
World units: one map cell = 2048 units; map grid is 52 x 47 cells.
"""
import struct

CELL = 2048
GRID_W, GRID_H = 52, 47

def parse_clst(d):
    """Sections of a course; prototypes (length = 2 mod 4) get a 'header' section first."""
    head = []
    if len(d) % 4 == 2:
        x1, z1, h1, x2, z2, h2, a, b, c = struct.unpack('>6i3h', d[:30])
        head = [{'type': 'header', 'starts': [(x1, z1, h1), (x2, z2, h2)], 'words': (a, b, c)}]
        d = d[30:]
    if len(d) % 4:
        return None
    L = list(struct.unpack(f'>{len(d) // 4}i', d))
    groups, cur = [], []
    for v in L:
        if v == -1:
            groups.append(cur); cur = []
        else:
            cur.append(v)
    groups.append(cur)
    sections = head + [{'type': 'start', 'points': list(zip(groups[0][0::2], groups[0][1::2]))}]
    for g in groups[1:]:
        if not g:
            continue
        t, rest = g[0], g[1:]
        if t == 3:
            sections.append({'type': 'finish'}); break
        if t == 0:
            sections.append({'type': 'freeway', 'points': [(rest[0], rest[1])], 'pieces': rest[2:]})
        else:
            sections.append({'type': {4: 'waypoint', 2: 'street', 1: 'type1'}.get(t, f'type{t}'), 'points': list(zip(rest[0::2], rest[1::2]))})
    return sections

def map_planes(d):
    """MAPS 1000/1100 (2-byte header) and 3333 (no header): 52x47 cells of 4 bytes."""
    body = d[len(d) - GRID_W * GRID_H * 4:]
    return [[body[i * 4 + k] for i in range(GRID_W * GRID_H)] for k in range(4)]

def start_positions(root):
    """Opponent and player start for each course byte 0-3 (A5-20600 in ColorVette!: 30-byte records,
    i32 opponent x, z, player x, z, ...). Each start is the previous course's finish; course 4 reuses course 1's."""
    import os, struct
    from mpw_a5init import Globals
    g = Globals(open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_10'), 'rb').read())
    return [struct.unpack('>iiii', g.bytes(-20600 + 30 * c, 16)) for c in range(4)]

def course_index(rid):
    """Course byte for a CLST id (100s = course 1 ... 400s = course 4)."""
    return min(rid // 100 - 1, 3)

def route_legs(sections, free, start=None):
    """Split a course into the legs the opponent car actually drives (CODE 6 +0x109E).
    The car steers straight at each target point in turn. Section types 0, 1 and 2 teleport it:
    type 0 to a freeway entry (then it runs the FREE scripts on the MAPS 1100 grid), type 2/1
    to their first point on the street grid. Returns [(grid, [(x, z), ...])], grid 'street' or
    'freeway'; consecutive legs are not connected. start: the opponent's (x, z) start position,
    which the course's first targets are driven to from."""
    legs, cur = [], ([tuple(start)] if start else [])
    def close():
        if len(cur) > 1:
            legs.append(('street', list(cur)))
    for s in sections:
        t, pts = s['type'], s.get('points', [])
        if t == 'freeway':
            close(); cur = []
            x, z = pts[0]; path = [(x, z)]
            for pid in s['pieces']:
                for dx, dz in free.get(pid, []):
                    x += dx; z += dz; path.append((x, z))
            legs.append(('freeway', path))
        elif t in ('street', 'type1'):      # teleport to the first point, then drive on
            close(); cur = list(pts)
        elif t in ('start', 'waypoint'):
            cur += pts
    close()
    return legs
