#!/usr/bin/env python3
"""Write the data file for Viewer/index.html (interactive 3D city viewer).

usage: export_viewer.py <game folder> <Viewer dir>
Produces vette_data.js defining window.VETTE_DATA = {palette, layers: {city, freeway}, courses}.
Portals: trigger rectangles and their destinations (see vette_portals.py).
Courses are split into legs on the street grid (checkpoints) and the freeway grid (FREE paths).
Each layer: tri = flat [x, y, z, ...] triangle vertices (fan-triangulated polygons),
tcol = colour index per triangle, line = [x, y, z, x, y, z, ...] segments, lcol per segment.
Axes are three.js style: x east, y up, -z north.
"""
import json, os, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_city, export_objs
from vette_quad import CELL, LEVEL, GRID_W
from vette_tracks import parse_clst, route_legs, start_positions, course_index
from vette_freeway import parse as parse_freeway
from vette_quad import load
from vette_objs import parse
from rsrc import macbin, resources
from mpw_a5init import Globals
from vette_portals import portals, zones
from vette_streets import cell_names, label_points
from export_tracks import NAMES
import vette_physics

# vehicle models (OBJS id, scale divisor from their object records) and the pool tag -> model mapping
VEHICLES = {'Porche': (100, 20), 'Testa': (200, 20), 'Lambo': (300, 20), 'F40': (400, 20), 'NuVette': (2000, 20), 'Police': (3300, 20), 'Taxi': (4000, 20), 'GenericC': (2900, 20),
            'GenericCGn': (9100, 20), 'GenericCred': (9300, 20), 'GenericCbr': (9500, 20), 'GenericCvlb': (9700, 20),
            'Bus': (2300, 20), 'Ambulanc': (2100, 20), 'FireC': (4500, 20), 'Tanker': (3800, 20), 'Truck': (4200, 20),
            'PickUp': (12100, 20), 'LoveBug': (12200, 40), 'rx7': (9000, 20), 'motor': (6500, 20),
            # pedestrians (flat figures) and their far model, see Viewer/pedestrians.json
            'Pedestrian3': (4800, 20), 'DrugDeal': (5000, 20), 'jogger': (5100, 20), 'juggler': (5200, 20), 'lawyer': (5300, 20),
            'nun': (5400, 20), 'blindman': (5700, 20), 'oldlady': (6200, 20), 'trafficp': (6300, 20), 'Simpleman': (6610, 20)}
# near models of the object records the pool slots point at (car +96, set at CODE 6 +0x261E); the same for every
# slot sharing a tag. The opponent's record depends on its car (+0x9EE), see OPPONENT_MODEL.
POOL_MODEL = {'VETT': 'NuVette', 'OPPO': 'F40', 'COP!': 'Police', 'TAXI': 'Taxi', 'TAX2': 'Taxi', 'TAX3': 'Taxi',
              'FIRE': 'FireC', 'AMBU': 'Ambulanc', 'TANK': 'Tanker', 'BUSS': 'Bus', 'BUS2': 'Bus', 'PICK': 'PickUp',
              'LOVE': 'LoveBug', 'CYCL': 'motor', 'CYC2': 'motor', 'SEMI': 'Truck', 'RX7C': 'rx7',
              'GGRY': 'GenericC', '2GRY': 'GenericC', '3GRY': 'GenericC', 'GGRN': 'GenericCGn', '2GRN': 'GenericCGn',
              '3GRN': 'GenericCGn', 'GRED': 'GenericCred', '2RED': 'GenericCred', '3RED': 'GenericCred',
              'GBRN': 'GenericCbr', '2BRN': 'GenericCbr', '3BRN': 'GenericCbr', 'GBLU': 'GenericCvlb',
              '2BLU': 'GenericCvlb', '3BLU': 'GenericCvlb'}
OPPONENT_MODEL = ['Porche', 'Lambo', 'Testa', 'F40']   # by A5-21802; the game swaps the Testarossa and Countach models
# the sounds the viewer plays, by its name, from Sounds/ (export_sounds.py)
VIEWER_SOUNDS = {'engine': '11584_Engine.wav', 'skid': '2052_skid.wav', 'thud': '56_thud.wav', 'police': '27989_police.wav',
                 'joel': '17399_joel.wav', 'horn': '3523_horn.wav', 'kill': '28441_kill.wav', 'crash': '2585_crash.wav',
                 'splash': '5403_splash.wav', 'bell': '19354_cable_car_bell.wav'}

LIFT = 2   # units per ground draw step: the game paints coplanar ground shapes in list order

def layer(faces):
    """Triangles and line segments for the viewer, with coplanar ground restacked in the game's draw order:
    the neutral underlay at the block's base, then each ground shape a little higher in list order, then flat
    ground-level model faces (road decks, ramps, lots) above all of the block's ground."""
    tri, tcol, line, lcol = [], [], [], []
    count, top, objn = {}, {}, {}
    cell_of = lambda pts: (int(sum(p[0] for p in pts) / len(pts) // CELL), int(sum(p[2] for p in pts) / len(pts) // CELL))
    for color, pts, is_line, tag in faces:   # first pass: highest ground lift per block
        if tag == 'ground':
            c = cell_of(pts); count[c] = count.get(c, 0) + 1
            top[c] = max(top.get(c, 0), LIFT * count[c] + (LIFT if is_line else 0) + 1)
    near_top = lambda c: max(top.get((c[0] + dx, c[1] + dz), 0) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
    base_of = {cell_of(pts): pts[0][1] for color, pts, is_line, tag in faces if tag == 'underlay'}   # block base heights
    count = {}
    for color, pts, is_line, tag in faces:
        c = cell_of(pts)
        parity = (c[0] + c[1]) % 2   # neighbouring blocks never share a height (edge strips overhang by 5 units)
        lift = 0
        if tag == 'underlay':   # the grey base ground stays at the block's base, under everything
            pass
        elif tag == 'ground':
            count[c] = count.get(c, 0) + 1
            lift = LIFT * count[c] + (LIFT if is_line else 0) + parity
        elif len(pts) >= 3 and max(p[1] for p in pts) - min(p[1] for p in pts) < 1 and \
                any(abs(pts[0][1] - base_of[(c[0] + dx, c[1] + dz)]) <= 4 for dx in (-1, 0, 1) for dz in (-1, 0, 1) if (c[0] + dx, c[1] + dz) in base_of):
            objn[c] = objn.get(c, 0) + 1   # flat model face at road level: above the ground, in model order
            lift = near_top(c) + LIFT * objn[c] + parity
        p = [(round(x), round(y) + lift, round(-z)) for x, y, z in pts]
        if is_line or len(p) < 3:
            for a, b in zip(p, p[1:]):
                line += [*a, *b]; lcol.append(color)
        else:
            for j in range(1, len(p) - 1):   # fan triangulation
                tri += [*p[0], *p[j], *p[j + 1]]; tcol.append(color)
    return {'tri': tri, 'tcol': tcol, 'line': line, 'lcol': lcol}

def main(root, out):
    os.makedirs(out, exist_ok=True)
    data = {'layers': {}, 'courses': []}
    cells = None
    for maps, key in ((1000, 'city'), (1100, 'freeway')):
        game, quads, c, faces, placed, decals, missing, hc = export_city.build(root, maps)
        cells = cells or c
        data['layers'][key] = layer(faces)
    data['palette'] = ['#%02x%02x%02x' % rgb for rgb in export_objs.PAL]
    grids = {'street': cells, 'freeway': load(root, 1100)[2]}
    alt = lambda g, x, z: grids[g][max(0, min(int(z // CELL), 45)) * GRID_W + max(0, min(int(x // CELL), GRID_W - 1))][1] * LEVEL
    free = parse_freeway(os.path.join(root, 'Resources', 'VETTE!.Data'))[0]
    STARTS = start_positions(root)
    for rid, name in sorted(NAMES.items()):
        secs = parse_clst(open(os.path.join(root, 'Resources', 'VETTE!.Data', f'CLST_{rid}'), 'rb').read())
        legs = [{'grid': g, 'pts': [[x, alt(g, x, z) + 40, -z] for x, z in pts]}   # freeway: one point per FREE step (the opponent's targets)
                for g, pts in route_legs(secs, free, STARTS[course_index(rid)][:2])]
        data['courses'].append({'id': rid, 'name': name, 'legs': legs})
    data['portals'] = []
    c6 = open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_6'), 'rb').read()[4:]
    def keep_axis(off):   # a routine that adds the position inside the block back (addl d0,+110 or +114) keeps that axis
        end = c6.index(b'\x4e\x75', off)
        return 'x' if b'\xd1\xa8\x00\x6e' in c6[off:end] else 'z' if b'\xd1\xa8\x00\x72' in c6[off:end] else None
    for pt in portals(root):   # trigger rectangle on one grid, destination on the same or the other grid
        x0, z0, x1, z1 = pt['rect']
        data['portals'].append({'id': pt['id'], 'grid': pt['grid'], 'to_grid': pt['to_grid'],
                                'shift': pt['shift'], 'heading': pt['heading'], 'keep': keep_axis(pt['routine']),
                                'rect': [x0, -z0, x1, -z1], 'alt': alt(pt['grid'], (x0 + x1) / 2, (z0 + z1) / 2) + 20,
                                'to': [pt['to'][0], alt(pt['to_grid'], *pt['to']) + 20, -pt['to'][1]]})
    data['zones'] = [{'grid': z['grid'], 'kind': z['kind'], 'text': z['text'], 'routine': z['routine'], 'rect': [z['rect'][0], -z['rect'][1], z['rect'][2], -z['rect'][3]],
                      'alt': alt(z['grid'], (z['rect'][0] + z['rect'][2]) / 2, (z['rect'][1] + z['rect'][3]) / 2) + 15}
                     for z in zones(root)]
    # freeway traffic: FREE scripts, FWTM script per block/heading, FWTP spawn table, JHPF spawn offsets
    free, fwtm, fwtp, jhpf = parse_freeway(os.path.join(root, 'Resources', 'VETTE!.Data'))
    data['traffic'] = {'free': {k: v for k, v in free.items()},
                       'fwtm': {d: [n, e, s_, w] for d, n, e, s_, w in fwtm},
                       'fwtp': [list(t) for t in fwtp],
                       'jhpf': {k: list(v[:4]) for k, v in jhpf.items()},
                       'desc': [c[0] for c in grids['freeway']], 'level': [c[1] for c in grids['freeway']]}
    # street names: label anchors per map, and per-cell names for the live address readout
    cn = cell_names(root)
    names = sorted({v for c in cn for v in c.values() if v})
    ix = lambda n: names.index(n) + 1 if n else 0
    data['streets'] = {'names': names,
                       'cells': [[ix(c['ns']), ix(c['ew']), ix(c['through']), ix(c['fw'])] for c in cn],
                       'labels': {'street': [], 'freeway': []}}
    edge = {'ns': (128, 1024), 'ew': (1024, 1920), 'through': (1024, 1024), 'fw': (1024, 1024)}
    for key, grid in (('ns', 'street'), ('ew', 'street'), ('through', 'street'), ('fw', 'freeway')):
        for name, c, r in label_points(cn, key):
            x, z = c * CELL + edge[key][0], r * CELL + edge[key][1]
            data['streets']['labels'][grid].append([name, x, alt(grid, x, z) + 60, -z, key])
    # vehicles: models at their record scale (1/20; LoveBug 1/40), the 32-vehicle pool, start positions, dash map
    rs = resources(macbin(os.path.join(root, 'Extracted Files', 'MacBinary', 'VETTE!.Data.bin'))[4])
    objs = {i: b for t, i, n, a, b in rs if t == 'OBJS'}
    data['vehicles'] = {}
    for name, (rid, scale) in VEHICLES.items():
        verts, polys, _ = parse(objs[rid])
        tri, tcol = [], []
        for flag, color, ix in polys:
            if flag & 4 or len(ix) < 3:
                continue
            p = [(-verts[k][0] / scale, -verts[k][1] / scale, verts[k][2] / scale) for k in ix]   # left-handed y-down -> three.js
            for j in range(1, len(p) - 1):
                tri += [round(v, 2) for v in (*p[0], *p[j], *p[j + 1])]; tcol.append(color)
        data['vehicles'][name] = {'tri': tri, 'tcol': tcol}
    g = Globals(open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_10'), 'rb').read())
    data['opponent_model'] = OPPONENT_MODEL
    data['pool'] = [POOL_MODEL[g.bytes(-13606 + 4 * k, 4).decode('latin1')] for k in range(32)]
    data['starts'] = [list(struct.unpack('>iiii', g.bytes(-20600 + 30 * c, 16))) for c in range(4)]   # opponent x, z, player x, z
    rd = lambda n: open(os.path.join(root, 'Resources', 'VETTE!.Data', n), 'rb').read()
    data['navmap'] = {'street': list(rd('MAPS_4444')[:52 * 47 * 2]), 'freeway': list(rd('MAPS_4445')[:52 * 46 * 2])}
    # road height for the car (CODE 6 +0x3D72): per cell the descriptor's height profile and the level, both grids
    data['road'] = {}
    for g, maps in (('street', 1000), ('freeway', 1100)):
        game_, quads_, cells_ = load(root, maps)
        data['road'][g] = {'desc': [c[0] for c in cells_],
                           'profile': [quads_[c[0]]['hdr'][0] if c[0] < len(quads_) else 0 for c in cells_],
                           'level': [c[1] for c in cells_]}
    g = Globals(open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_10'), 'rb').read())
    data['road']['pitch'] = {k: [b - 256 if b > 127 else b for b in g.bytes(a, 33)]   # degrees by heading / 11
                             for k, a in ((2, -13128), (4, -13092), (6, -13056), (8, -13020))}
    # street traffic and police: MAPS 3333 nav words (two u16 per cell), CURV 100 turn steps, speed-limit table
    nav = rd('MAPS_3333')
    data['nav'] = list(struct.unpack('>%dH' % (52 * 47 * 2), nav[:52 * 47 * 4]))
    curv = rd('CURV_100')
    data['curv'] = [[list(struct.unpack('>32h', curv[q * 256 + st * 128 + 64:q * 256 + st * 128 + 128])) for st in (0, 1)] for q in range(4)]
    data['limits'] = [g.w(-9654 + 2 * i) for i in range(8)]   # mph by nav-word bits 10-12
    # collisions (CODE 6 +0x405A): every zone rectangle that is not a trigger is solid; {z0, x0, z1, x1} in the block,
    # by QUAD descriptor (shared by both grids). COLL 100-105: per 4 degrees of heading two (dx, dz) half-diagonals.
    import vette_portals
    trig, a_ = set(), vette_portals.TRIGGERS
    while g.l(a_) != -1:
        trig.add(g.l(a_)); a_ += 4
    quads = load(root, 1000)[1]
    data['solids'] = []
    for q in quads:
        p, rects = g.l(vette_portals.ZONES + 4 * q['hdr'][1]), []
        while g.w(p) != -1 and len(rects) < 64:
            if p not in trig:
                rects.append([g.w(p + 2 * i) for i in range(4)])
            p += 8
        data['solids'].append(rects)
    data['coll'] = [list(struct.unpack('>364b', rd(f'COLL_{100 + k}')[:364])) for k in range(6)]
    data['pool_class'] = [g.bytes(-13670 + 2 * k, 1)[0] for k in range(32)]
    data['curved_walls'] = [[g.w(-12848 + 8 * i + 2 * j) for j in range(4)] for i in range(36)]   # +0x532E, by QUAD 208-240, 254-256
    # Tour mode: the Tour menu (MENU 777) and the sights' positions (A5-19916) and headings (A5-19604)
    m = open(os.path.join(root, 'Resources', 'ColorVette!', 'MENU_777'), 'rb').read()
    i, names_ = 14 + 1 + m[14], []
    while m[i]:
        names_.append(m[i + 1:i + 1 + m[i]].decode('mac_roman').strip()); i += m[i] + 5
    data['tour'] = [dict(zip(('name', 'x', 'z', 'y', 'heading'), (n, *struct.unpack('>iii', g.bytes(-19916 + 12 * k, 12)), g.w(-19604 + 2 * k))))
                    for k, n in enumerate(names_)]
    # dashboard and result pictures (see export_dash.py)
    pics = os.path.join(out, 'dash'); os.makedirs(pics, exist_ok=True)
    for n in [139, 140, 147, 24055, 16939, 16972, 28429, 4612, 18439, 3726, 21623, 9999, 4343, 9582, 7166, 13406, 21439, 10353, 134, 135, 136, 137, 138, 141] + list(range(10000, 10020)):
        src = os.path.join(root, 'Vette! PICT renders', 'Color', f'PICT_{n}.png')
        if os.path.exists(src):
            shutil.copy(src, os.path.join(pics, f'{n}.png'))
    # the in-dash map (PICT 25346) and the sounds the viewer plays (see export_sounds.py)
    shutil.copy(os.path.join(root, 'Vette! PICT renders', 'Color', 'PICT_25346.png'), os.path.join(out, 'navmap.png'))
    snd = os.path.join(out, 'sounds'); os.makedirs(snd, exist_ok=True)
    for name, wav in VIEWER_SOUNDS.items():
        shutil.copy(os.path.join(root, 'Sounds', wav), os.path.join(snd, name + '.wav'))
    # driving physics: the game's per-car tables (see vette_physics.py)
    data['physics'] = dict(vette_physics.tables(root), player=vette_physics.PLAYER, opponent=vette_physics.OPPONENT)
    with open(os.path.join(out, 'vette_data.js'), 'w') as f:
        f.write('window.VETTE_DATA = ' + json.dumps(data, separators=(',', ':')) + ';\n')
    print({k: (len(v['tcol']), len(v['lcol'])) for k, v in data['layers'].items()}, os.path.getsize(os.path.join(out, 'vette_data.js')))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
