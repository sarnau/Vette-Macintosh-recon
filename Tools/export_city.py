#!/usr/bin/env python3
"""Assemble the VETTE! city from QUAD 1000 and its two block grids and export them.

usage: export_city.py <game folder> <out dir>
For the street grid (MAPS 1000) writes VETTE_city.obj/.mtl, City_top.png (north-up plan) and
City_oblique.png (bird's-eye view); for the freeway grid (MAPS 1100), which the engine swaps in
while the car is on the freeway, the same as VETTE_freeway.obj/.mtl, Freeway_top.png and
Freeway_oblique.png. Also writes quad_types.md and city_blocks.md. World axes: x east (map column), z north (map row), altitude up;
OBJ output uses x, altitude, -z so north is -Z in a right-handed Y-up viewer.
"""
import math, os, subprocess, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vette_quad import load, CELL, LEVEL, GRID_W, GRID_USED
from vette_objs import parse
from rsrc import macbin, resources
import export_objs

ANGLE = 16384  # game angle units per turn
UNDERLAY = 11  # the renderer's ground fill (CODE 7 +0xF8), placed under land blocks
WATER = {0, 1, 123}   # empty and water blocks: the renderer fills these with water (device colour 6) instead

def rot(v, yaw, roll):
    x, y, z = v
    if roll:  # about the model's z axis
        c, s = math.cos(roll), math.sin(roll); x, y = x * c - y * s, x * s + y * c
    if yaw:   # same sense as the handlers' offsets: (0, -60) at 90 degrees -> (-60, 0)
        c, s = math.cos(yaw), math.sin(yaw); x, z = x * c + z * s, -x * s + z * c
    return x, y, z

def build(root, maps=1000):
    game, quads, cells = load(root, maps)
    rs = resources(macbin(os.path.join(root, 'Extracted Files', 'MacBinary', 'VETTE!.Data.bin'))[4])
    export_objs.load_patterns(next(b for t, i, n, a, b in rs if t == 'PATN' and i == 2))
    objs = {i: (n, parse(b)) for t, i, n, a, b in rs if t == 'OBJS'}
    hcache = {}
    def run(t, d2=0, d0=0, d1=0):
        if (t, d2, d0, d1) not in hcache:
            hcache[t, d2, d0, d1] = game.run(t, d2, d0, d1)
        return hcache[t, d2, d0, d1]
    faces, placed, decals, missing, absolute = [], [], 0, Counter(), set()
    surface = {}
    def has_surface(q):   # a block that draws ground of its own (bridge blocks only add the big bridge shapes over water)
        if q not in surface:
            surface[q] = any(dc['origin'] is None for t, a, b, c in quads[q]['ground'] for dc in run(t, c, a, b)['decals'])
        return surface[q]   # faces: (color, [(x, alt, z)], is_line, tag)
    for i in range(GRID_USED):
        q, level, _ = cells[i]
        row, col = divmod(i, GRID_W)
        ox, oz, base = col * CELL, row * CELL, level * LEVEL
        d = quads[q]
        # grey ground: the renderer's own fill (device colour 11). On the freeway it is always grey (CODE 7 +0x152);
        # on the streets only under land blocks, since water blocks switch the fill to water
        if maps == 1100 or (q not in WATER and has_surface(q)):
            faces.append((UNDERLAY, [(ox, base, oz), (ox + CELL, base, oz), (ox + CELL, base, oz + CELL), (ox, base, oz + CELL)], False, 'underlay'))
        for t, a, b, c in d['ground']:
            for dc in run(t, c, a, b)['decals']:
                if dc['origin']:   # big multi-cell shapes drawn at an absolute origin, once per frame
                    key = (dc['shape'], dc['color'], dc['origin'], dc['dx'], dc['dz'])
                    if key in absolute:
                        continue
                    absolute.add(key)
                    (bx, by, bz), alt0 = dc['origin'], -dc['origin'][1]
                else:
                    bx, bz, alt0 = ox, oz, base
                pts = [(bx + dc['dx'] + x, alt0 - y, bz + dc['dz'] + z) for x, y, z in game.shape(dc['shape'])]
                if dc['line'] or len(pts) > 3 and pts[0] == pts[-1]:
                    pts = pts[:-1] if not dc['line'] else pts
                faces.append((dc['color'], pts, dc['line'], 'ground')); decals += 1
        for t, dx, dz, dy in d['objects']:
            h = run(t)
            lods = game.models(h['record']) if h['record'] else []
            rid = next((m for _, f, m in lods if m is not None), None)
            if rid is None:
                missing[t] += 1; continue
            name, (verts, polys, _) = objs[rid]
            yaw = h['angles'].get(12, 0) * 2 * math.pi / ANGLE
            roll = h['angles'].get(16, 0) * 2 * math.pi / ANGLE
            px, pz, palt = ox + dx + h['offset'][0], oz + dz + h['offset'][1], base + dy + h['offset'][2]
            scale = game.g.w(h['record'] + 2)   # record word 2: model units per world unit
            wv = []
            for v in verts:
                x, y, z = rot([k / scale for k in v], yaw, roll)
                wv.append((px + x, palt - y, pz + z))
            for f, color, ix in polys:
                faces.append((color, [wv[k] for k in ix], f == 4, name))
            placed.append((rid, name, t, col, row, px, pz, palt, h['angles'].get(12, 0)))
    return game, quads, cells, faces, placed, decals, missing, hcache

def write_obj(out, base, title, faces):
    with open(os.path.join(out, base + '.mtl'), 'w') as m:
        for c in range(32):
            r, g, b = export_objs.PAL[c]
            m.write(f'newmtl c{c:02d}\nKd {r/255:.3f} {g/255:.3f} {b/255:.3f}\n\n')
    with open(os.path.join(out, base + '.obj'), 'w') as o:
        o.write(f'# VETTE! {title} + QUAD 1000 (ground shapes and placed OBJS models)\n'
                f'# units: game units (one block = 2048); axes x = east, y = up, -z = north\nmtllib {base}.mtl\n')
        n = 1
        for color, pts, line, tag in faces:
            o.write(f'usemtl c{color:02d}\n')
            for x, y, z in pts:
                o.write(f'v {x} {y} {-z}\n')
            ids = ' '.join(str(n + k) for k in range(len(pts)))
            o.write(f'{"l" if line or len(pts) < 3 else "f"} {ids}\n')
            n += len(pts)

def svg_render(out, name, faces, project, depth, size, bg, shade):
    W, H = size
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">', f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    for color, pts, line, tag in sorted(faces, key=depth):
        sp = [project(p) for p in pts]
        r, g, b = export_objs.PAL[color]
        k = shade(pts) if len(pts) >= 3 and not line else 1.0
        col = f'#{min(255, int(r * k)):02x}{min(255, int(g * k)):02x}{min(255, int(b * k)):02x}'
        d = ' '.join(f'{x:.1f},{y:.1f}' for x, y in sp)
        if line or len(sp) < 3:
            parts.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="0.8"/>')
        else:
            parts.append(f'<polygon points="{d}" fill="{col}" stroke="{col}" stroke-width="0.3" stroke-linejoin="round"/>')
    parts.append('</svg>')
    svg = os.path.join(out, name + '.svg')
    open(svg, 'w').write('\n'.join(parts))
    subprocess.run(['rsvg-convert', '-o', os.path.join(out, name + '.png'), svg], check=True)
    os.remove(svg)

def normal_shade(pts):
    a, b, c = pts[0], pts[1], pts[2]
    u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    ln = math.sqrt(sum(x * x for x in n)) or 1
    return 0.7 + 0.3 * abs(n[1] * 0.7 + n[0] * 0.5 + n[2] * 0.5) / ln

LAYERS = [(1000, 'City', 'VETTE_city', 'MAPS 1000'), (1100, 'Freeway', 'VETTE_freeway', 'MAPS 1100')]

def main(root, out):
    os.makedirs(out, exist_ok=True)
    grids = {}
    for maps, prefix, base, title in LAYERS:
        game, quads, cells, faces, placed, decals, missing, hc = build(root, maps)
        export_layer(out, prefix, base, title, faces)
        grids[title] = (cells, placed)
        print(f'{title}: {len(faces)} faces, {decals} ground shapes, {len(placed)} placed models, unresolved {dict(missing)}')
    write_tables(out, game, quads, grids, hc)

def export_layer(out, prefix, base, title, faces):
    write_obj(out, base, title, faces)
    rows = GRID_USED // GRID_W
    # north-up plan, 24 px per block, highest faces drawn last
    S = 24 / CELL
    svg_render(out, prefix + '_top', faces, lambda p: (p[0] * S, (rows * CELL - p[2]) * S),
               lambda f: (f[3] not in ('ground', 'underlay'), f[3] != 'underlay' and max(p[1] for p in f[1])), (GRID_W * 24, rows * 24), '#7a9cc6', normal_shade)
    # bird's-eye view from the south-east: rotate 30 degrees, tilt 40 degrees
    yaw, tilt = math.radians(-30), math.radians(40)
    cx, cz = GRID_W * CELL / 2, rows * CELL / 2
    def cam(p):
        x, z = p[0] - cx, p[2] - cz
        x, z = x * math.cos(yaw) - z * math.sin(yaw), x * math.sin(yaw) + z * math.cos(yaw)
        return x, p[1] * math.cos(tilt) + z * math.sin(tilt), z * math.cos(tilt) - p[1] * math.sin(tilt)
    proj = {p: cam(p) for f in faces for p in f[1]}
    xs = [p[0] for p in proj.values()]; ys = [p[1] for p in proj.values()]
    W = 3000; s = (W - 40) / (max(xs) - min(xs)); H = int((max(ys) - min(ys)) * s) + 40
    x0, y0 = min(xs), min(ys)
    svg_render(out, prefix + '_oblique', faces,
               lambda p: ((proj[p][0] - x0) * s + 20, H - 20 - (proj[p][1] - y0) * s),
               lambda f: -sum(proj[p][2] for p in f[1]) / len(f[1]), (W, H), '#7a9cc6', normal_shade)

def write_tables(out, game, quads, grids, hc):
    use, g_use, d_use, names = {}, {}, {}, {}
    for title, (cells, placed) in grids.items():
        use[title], g_use[title] = Counter(), Counter()
        d_use[title] = Counter(q for q, l, e in cells[:GRID_USED])
        for q, cnt in d_use[title].items():
            for e in quads[q]['objects']: use[title][e[0]] += cnt
            for e in quads[q]['ground']: g_use[title][e[0]] += cnt
        for rid, name, *_ in placed: names[rid] = name
    cols = list(grids)
    count = lambda c, t: ' | '.join(str(c[k][t]) for k in cols)
    L = ['# VETTE! QUAD entry types', '',
         'Decoded from the handler table at A5−16536 in ColorVette! (handlers live in CODE 7). '
         'Yaw/roll are in game angle units (16384 = 360°); offsets are added to the entry position (x east, z north, altitude up). '
         'The last columns count instances on the street grid (MAPS 1000) and the freeway grid (MAPS 1100).', '',
         '## Object types (second list)', '', f'| Type | Handler | Record | Model(s) by distance | Yaw | Roll | Offset x/z/alt | {" | ".join(cols)} | Notes |', '|---:|---|---:|---|---:|---:|---|---:|---:|---|']
    for t in sorted({e[0] for q in quads for e in q['objects']}):
        h = hc.get((t, 0, 0, 0)) or game.run(t)
        lods = game.models(h['record']) if h['record'] else []
        ms = ', '.join(f'≤{d}: {m}' if d != 0xffff else str(m) for d, f, m in lods)
        ms = ', '.join((f'{m} {names.get(m, "")}'.strip() if m is not None else 'nothing') + (f' (≤{d})' if d != 0xffff else '') for d, f, m in lods) or '—'
        L.append(f"| {t} | CODE {h['seg']} +0x{h['off']:X} | {h['record'] if h['record'] is not None else '—'} | {ms} | {h['angles'].get(12, '')} | {h['angles'].get(16, '')} | "
                 f"{'/'.join(map(str, h['offset'])) if any(h['offset']) else ''} | {count(use, t)} | {'; '.join(h['special'])} |")
    L += ['', '## Ground types (first list)', '', 'Each call draws ground shape *n* (table at A5−2344) in colour *c* at the given offset inside the block; '
          '`line` marks the line-drawing variant (jump-table +834). Variants depend on the entry\'s last word (d2).', '',
          f'| Type | Handler | d2 = 0 | d2 ≠ 0 | {" | ".join(cols)} |', '|---:|---|---|---|---:|---:|']
    fmt = lambda ds: '; '.join(f"shape {d['shape']} colour {d['color']} @({d['dx']},{d['dz']}){' line' if d['line'] else ''}" for d in ds) or 'nothing'
    for t in sorted({e[0] for q in quads for e in q['ground']}):
        a, b = game.run(t, 0), game.run(t, 1)
        L.append(f"| {t} | CODE {a['seg']} +0x{a['off']:X} | {fmt(a['decals'])} | {fmt(b['decals']) if b['decals'] != a['decals'] else 'same'} | {count(g_use, t)} |"
                 + (f" {'; '.join(a['special'])}" if a['special'] else ''))
    open(os.path.join(out, 'quad_types.md'), 'w').write('\n'.join(L) + '\n')
    B = ['# VETTE! city blocks (QUAD 1000 descriptors)', '',
         f'{len(quads)} descriptors; ' + ', '.join(f'{len(d_use[k])} are used by {k}' for k in cols) + '. hdr0 = ground-height profile used by the car physics (CODE 6 +0x3D72), hdr1 = second header word.', '',
         f'| # | {" cells | ".join(cols)} cells | hdr0 | hdr1 | Ground entries (type@a,b,c) | Objects (type@dx,dz,dy) |', '|---:|---:|---:|---:|---:|---|---|']
    for k, q in enumerate(quads):
        B.append(f"| {k} | {' | '.join(str(d_use[c].get(k, 0)) for c in cols)} | {q['hdr'][0]} | {q['hdr'][1]} | {' '.join(f'{t}@{a},{b},{c}' for t, a, b, c in q['ground'])} | "
                 f"{' '.join(f'{t}@{a},{b},{c}' for t, a, b, c in q['objects'])} |")
    open(os.path.join(out, 'city_blocks.md'), 'w').write('\n'.join(B) + '\n')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
