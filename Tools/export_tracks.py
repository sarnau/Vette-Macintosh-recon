#!/usr/bin/env python3
"""Render VETTE! race courses over the city map grid and dump them as text.

usage: export_tracks.py <Resources/VETTE!.Data dir> <out dir>
"""
import base64, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vette_tracks import parse_clst, map_planes, route_legs, start_positions, course_index, CELL, GRID_W, GRID_H
from vette_freeway import parse as parse_freeway
FREE = {}
STARTS = []
from pict2png import png

NAMES = {100: 'Course 1a', 101: 'Course 1b', 102: 'Course 1c', 200: 'Course 2a', 202: 'Course 2b', 203: 'Course 2c',
         204: 'Course 2d', 201: 'Course 2e', 300: 'Course 3a', 301: 'Course 3b', 400: 'Course 4a', 401: 'Course 4b'}
UNUSED = {104: 'Prototype 104', 1200: 'Prototype 1200'}   # older layout, never loaded by the game
COLORS = ['#e6194b', '#3cb44b', '#4363d8', '#f58231', '#911eb4', '#42d4f4', '#f032e6', '#9a6324', '#469990', '#800000', '#000075', '#808000']
S = 12  # pixels per map cell

def background(src):
    street = map_planes(open(os.path.join(src, 'MAPS_1000'), 'rb').read())[2]
    free = map_planes(open(os.path.join(src, 'MAPS_1100'), 'rb').read())[2]
    img = bytearray()
    for y in range(GRID_H - 1, -1, -1):  # flip rows: data is stored south-up
        for x in range(GRID_W):
            i = y * GRID_W + x
            if free[i]: c = (252, 236, 190)
            elif street[i]: c = (225, 225, 225) if street[i] < 30 else (200, 225, 190)
            else: c = (170, 200, 230)
            img += bytes(c)
    return img

def to_px(x, z):
    return x / CELL * S, (GRID_H - z / CELL) * S  # north up

def svg_for(courses, bg_b64, title, freeway=False):
    """freeway=False: street grid with checkpoint legs; True: freeway grid with the traced FREE legs."""
    W, H = GRID_W * S, GRID_H * S
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W + 290}" height="{H + 40}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{W + 290}" height="{H + 40}" fill="#ffffff"/>',
           f'<text x="8" y="24" font-size="18" font-weight="bold">{title}</text>',
           (f'<g transform="translate(0,36)"><image x="0" y="{S}" width="{W}" height="{H - S}" xlink:href="data:image/png;base64,{bg_b64}"/>' if freeway else   # render covers rows 0-45
            f'<g transform="translate(0,36)"><image x="0" y="0" width="{W}" height="{H}" style="image-rendering:pixelated" xlink:href="data:image/png;base64,{bg_b64}"/>')]
    for k, (rid, secs) in enumerate(courses):
        col = COLORS[k % len(COLORS)]
        legs = route_legs(secs, FREE, STARTS[course_index(rid)][:2] if rid in NAMES else None)
        for grid, pts in legs:
            q = [to_px(*p) for p in pts]
            if grid == 'street' and freeway:
                continue
            if grid == 'street':   # checkpoints in order; the player picks the streets between them
                out.append('<polyline points="' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in q) +
                           f'" fill="none" stroke="{col}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>')
                for x, y in q[1:-1]:
                    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{col}"/>')
            elif freeway:          # traced FREE path on the freeway grid
                out.append('<polyline points="' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in q[::4] + q[-1:]) +
                           f'" fill="none" stroke="{col}" stroke-width="3" stroke-linejoin="round"/>')
            if grid == 'freeway':  # entry ▲ and exit ▼ of the freeway leg
                (ex, ey), (fx, fy) = q[0], q[-1]
                out.append(f'<path d="M{ex:.1f},{ey - 7:.1f} l6,11 h-12 z" fill="#fff" stroke="{col}" stroke-width="2.5"/>')
                if freeway:
                    out.append(f'<path d="M{fx:.1f},{fy + 7:.1f} l6,-11 h-12 z" fill="{col}" stroke="#000" stroke-width="1"/>')
        if legs[0][0] == ('freeway' if freeway else 'street'):
            sx, sy = to_px(*legs[0][1][0])
            out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="6" fill="{col}" stroke="#000"/>')
        if legs[-1][0] == ('freeway' if freeway else 'street'):
            fx, fy = to_px(*legs[-1][1][-1])
            out.append(f'<rect x="{fx - 6:.1f}" y="{fy - 6:.1f}" width="12" height="12" fill="#fff" stroke="{col}" stroke-width="3"/>')
    out.append('</g>')
    ly = 60
    out.append(f'<text x="{W + 12}" y="{ly}" font-size="13" font-weight="bold">Legend</text>')
    for k, (rid, secs) in enumerate(courses):
        ly += 20
        out.append(f'<line x1="{W + 12}" y1="{ly - 4}" x2="{W + 40}" y2="{ly - 4}" stroke="{COLORS[k % len(COLORS)]}" stroke-width="3"/><text x="{W + 46}" y="{ly}" font-size="12">{NAMES.get(rid) or UNUSED.get(rid, rid)} (CLST {rid})</text>')
    notes = (('● start   □ finish', '▲ freeway entry ▼ freeway exit', '— traced FREE steering path', 'background: freeway grid render (MAPS 1100)',
              'freeway space is separate from the streets;', 'the car rejoins the streets elsewhere', 'north is up') if freeway else
             ('● start   □ finish', '— checkpoints in order (the player', '   chooses the streets between them)', '△ freeway entry (leg continues on the', '   freeway map, Freeway_*.png)',
              'yellow: freeway cells (MAPS 1100)', 'grey/green: streets/parks (MAPS 1000)', 'blue: water / outside map', 'north is up (data is stored south-up)'))
    for txt in notes:
        ly += 20
        out.append(f'<text x="{W + 12}" y="{ly}" font-size="11" fill="#444">{txt}</text>')
    out.append('</svg>')
    return '\n'.join(out)

def main(src, out):
    os.makedirs(out, exist_ok=True)
    bg = background(src)
    tmp = os.path.join(out, '_bg.png')
    png(tmp, GRID_W, GRID_H, bg)
    b64 = base64.b64encode(open(tmp, 'rb').read()).decode(); os.remove(tmp)
    allc = []
    lines = []
    unused = []
    for rid in sorted(NAMES) + sorted(UNUSED):
        secs = parse_clst(open(os.path.join(src, f'CLST_{rid}'), 'rb').read())
        (allc if rid in NAMES else unused).append((rid, [s for s in secs if s['type'] != 'header']))
        lines.append(f'## {NAMES.get(rid) or UNUSED[rid]} (CLST {rid}{", unused" if rid in UNUSED else ""})\n')
        for s in secs:
            if s['type'] == 'header':
                lines.append(f"- header: starts {s['starts']}, words {s['words']}"); continue
            pts = ', '.join(f'({x}, {z}) [cell {x // CELL},{z // CELL}]' for x, z in s.get('points', []))
            extra = f" pieces={s['pieces']}" if 'pieces' in s else ''
            lines.append(f"- {s['type']}: {pts}{extra}")
        lines.append('')
    open(os.path.join(out, 'courses.md'), 'w').write('# VETTE! course data (decoded CLST)\n\nThe game loads CLST (course + 1) × 100 + variant, with the variant chosen at random (mod 3 for course 1, mod 5 for course 2, mod 2 for courses 3 and 4). CLST 104 and 1200 are never loaded: they are prototypes with a 30-byte start-position header.\n\n' + '\n'.join(lines))
    FREE.update(parse_freeway(src)[0])
    STARTS[:] = start_positions(os.path.dirname(os.path.dirname(os.path.abspath(src))))
    fw = os.path.join(os.path.dirname(os.path.abspath(out)), 'City', 'Freeway_top.png')
    fw_b64 = base64.b64encode(open(fw, 'rb').read()).decode() if os.path.exists(fw) else None
    groups = [('Unused prototypes', unused), ('All courses', allc)] + [(f'Course {n}', [c for c in allc if c[0] // 100 == n]) for n in (1, 2, 3, 4)]
    for title, cs in groups:
        svg = os.path.join(out, title.replace(' ', '_') + '.svg')
        open(svg, 'w').write(svg_for(cs, b64, f'VETTE! — {title}'))
        subprocess.run(['rsvg-convert', '-o', svg[:-4] + '.png', svg], check=True)
        os.remove(svg)
        if fw_b64 and any(s['type'] == 'freeway' for _, secs in cs for s in secs):   # freeway legs on the freeway grid
            svg = os.path.join(out, 'Freeway_' + title.replace(' ', '_') + '.svg')
            open(svg, 'w').write(svg_for(cs, fw_b64, f'VETTE! — {title}: freeway legs', freeway=True))
            subprocess.run(['rsvg-convert', '-o', svg[:-4] + '.png', svg], check=True)
            os.remove(svg)
    print('courses:', len(allc))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
