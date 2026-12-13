#!/usr/bin/env python3
"""Export VETTE! OBJS models to Wavefront OBJ/MTL plus PNG previews and a contact sheet.

usage: export_objs.py <VETTE!.Data MacBinary> <out dir>
Colours: polygon colour 0-31 selects an 8x8 4-bit fill pattern from 'PATN' 2
(32 bytes each, loaded by colour CODE 4 and used by the span filler in CODE 1).
Pattern nibbles are device colour-table indices. In the driving view the game
activates 'pltt' 131, whose 14 colours the Palette Manager places on the
standard 16-colour slots (white 0, yellow 1, orange 2, red 3, ... black 15);
DEVICE_CLUT below is that placement, with slots 4 and 7 set from the game itself: the
renderer fills the sky with slot 4 (CODE 7 +0xF8) and car windows use pure slot 4, so slot 4
is the light blue; slot 7 (pier, brick buildings) is the salmon. Materials keep the index (c00..c31) and
use the pattern's average colour; previews draw the real dither patterns.
"""
import base64, colorsys, html, math, os, re, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsrc import macbin, resources
from vette_objs import parse
from pict2png import png

# 'pltt' 131 colours on the standard 4-bit colour-table slots (white 0 ... black 15)
DEVICE_CLUT = ['ffffff', 'ffc200', 'b04f00', 'ff0000', '78b5ff', '473d47', '0014d1', 'eb8763',
               '5cd100', '006600', '662300', '706b75', 'ffae9c', 'b8b0bd', '1e1926', '000000']
DEVICE_RGB = [tuple(int(h[k:k + 2], 16) for k in (0, 2, 4)) for h in DEVICE_CLUT]
PATTERNS = []   # 32 x (8 rows x 8 device indices), filled from 'PATN' 2
PAL = []        # 32 x average RGB of each pattern

def load_patterns(patn):
    PATTERNS.clear(); PAL.clear()
    for c in range(32):
        e = patn[32 * c:32 * c + 32]
        rows = [[(e[4 * r + x // 2] >> (4 - 4 * (x % 2))) & 15 for x in range(8)] for r in range(8)]
        PATTERNS.append(rows)
        px = [i for row in rows for i in row]
        PAL.append(tuple(round(sum(DEVICE_RGB[i][k] for i in px) / 64) for k in range(3)))

def safe(s):
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', s)

def write_obj(path, name, verts, polys):
    mtl = os.path.basename(path)[:-4] + '.mtl'
    used = sorted({c for f, c, ix in polys})
    with open(path[:-4] + '.mtl', 'w') as m:
        for c in used:
            r, g, b = PAL[c]
            inks = sorted({i for row in PATTERNS[c] for i in row})
            m.write(f'# colour {c}: PATN 2 pattern of device colours {" + ".join("#" + DEVICE_CLUT[i] for i in inks)}\n'
                    f'newmtl c{c:02d}\nKd {r/255:.3f} {g/255:.3f} {b/255:.3f}\n\n')
    with open(path, 'w') as o:
        o.write(f'# VETTE! OBJS "{name}" (game units; game is left-handed x right/y down/z forward, exported as x, -y, -z)\nmtllib {mtl}\no {safe(name)}\n')
        for x, y, z in verts[4:]:
            o.write(f'v {x} {-y} {-z}\n')
        cur = None
        for f, c, ix in polys:
            if c != cur:
                o.write(f'usemtl c{c:02d}\n'); cur = c
            ids = ' '.join(str(i - 3) for i in ix)
            if f == 4:
                o.write(f'l {ids}\n' if len(ix) > 1 else f'p {ids}\n')
            else:
                o.write(f'f {ids}\n')

def render(verts, polys, size=256):
    yaw, pitch = math.radians(35), math.radians(-25)
    pts = []
    for x, y, z in verts:
        y, z = -y, -z
        x1 = x * math.cos(yaw) - z * math.sin(yaw); z1 = x * math.sin(yaw) + z * math.cos(yaw)
        y1 = y * math.cos(pitch) - z1 * math.sin(pitch); z2 = y * math.sin(pitch) + z1 * math.cos(pitch)
        pts.append((x1, y1, z2))
    used = [pts[i] for f, c, ix in polys for i in ix] or pts[4:]
    xs = [p[0] for p in used]; ys = [p[1] for p in used]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1)
    s = (size - 16) / span; cx = (max(xs) + min(xs)) / 2; cy = (max(ys) + min(ys)) / 2
    scr = [((p[0] - cx) * s + size / 2, size / 2 - (p[1] - cy) * s, p[2]) for p in pts]
    img = bytearray([178, 186, 196] * size * size)  # grey so white sign lettering shows
    order = sorted(polys, key=lambda p: -sum(scr[i][2] for i in p[2]) / len(p[2]))
    for f, c, ix in order:
        poly = [scr[i] for i in ix]
        col = PAL[c]
        k = 1.0
        if len(poly) >= 3:
            a, b, d = (pts[ix[0]], pts[ix[1]], pts[ix[2]])
            n = ((b[1]-a[1])*(d[2]-a[2]) - (b[2]-a[2])*(d[1]-a[1]), (b[2]-a[2])*(d[0]-a[0]) - (b[0]-a[0])*(d[2]-a[2]), (b[0]-a[0])*(d[1]-a[1]) - (b[1]-a[1])*(d[0]-a[0]))
            ln = math.sqrt(sum(v * v for v in n)) or 1
            k = 0.65 + 0.35 * abs(n[1] * 0.6 + n[0] * 0.3 - n[2] * 0.7) / ln
            ys_ = [p[1] for p in poly]
            for yy in range(max(0, int(min(ys_))), min(size, int(max(ys_)) + 1)):
                xs_ = []
                for j in range(len(poly)):
                    (x0, y0, _), (x1, y1, _) = poly[j], poly[(j + 1) % len(poly)]
                    if (y0 <= yy + .5 < y1) or (y1 <= yy + .5 < y0):
                        xs_.append(x0 + (yy + .5 - y0) * (x1 - x0) / (y1 - y0))
                xs_.sort()
                for j in range(0, len(xs_) - 1, 2):
                    for xx in range(max(0, int(xs_[j] + .5)), min(size, int(xs_[j + 1] + .5))):
                        dc = DEVICE_RGB[PATTERNS[c][yy % 8][xx % 8]]
                        img[(yy * size + xx) * 3:(yy * size + xx) * 3 + 3] = bytes(min(255, int(v * k)) for v in dc)
        edges = list(zip(poly, poly[1:] + poly[:1])) if len(poly) > 2 else list(zip(poly, poly[1:]))
        ink = bytes(col) if len(poly) < 3 else bytes(int(v * k * 0.6) for v in col)
        for (x0, y0, _), (x1, y1, _) in edges:
            steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for t in range(steps + 1):
                xx = int(x0 + (x1 - x0) * t / steps); yy = int(y0 + (y1 - y0) * t / steps)
                if 0 <= xx < size and 0 <= yy < size:
                    img[(yy * size + xx) * 3:(yy * size + xx) * 3 + 3] = ink
    return img

def contact_sheet(out, items, cols=16, tile=128, label=30):
    """Previews in a grid with ID and name under each; SVG rasterised with rsvg-convert."""
    rows = (len(items) + cols - 1) // cols
    W, H = cols * tile, rows * (tile + label)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}">',
             f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for k, (rid, name, base) in enumerate(items):
        x, y = (k % cols) * tile, (k // cols) * (tile + label)
        b64 = base64.b64encode(open(os.path.join(out, 'Previews', base + '.png'), 'rb').read()).decode()
        parts.append(f'<image x="{x}" y="{y}" width="{tile}" height="{tile}" xlink:href="data:image/png;base64,{b64}"/>')
        parts.append(f'<text x="{x + tile / 2}" y="{y + tile + 12}" font-family="Helvetica, Arial, sans-serif" font-size="11" font-weight="bold" text-anchor="middle" fill="#202020">{html.escape(name)}</text>')
        parts.append(f'<text x="{x + tile / 2}" y="{y + tile + 25}" font-family="Helvetica, Arial, sans-serif" font-size="10" text-anchor="middle" fill="#707070">#{rid}</text>')
        parts.append(f'<rect x="{x + .5}" y="{y + .5}" width="{tile - 1}" height="{tile + label - 1}" fill="none" stroke="#e0e0e0"/>')
    parts.append('</svg>')
    svg = os.path.join(out, 'contact_sheet.svg')
    open(svg, 'w').write('\n'.join(parts))
    subprocess.run(['rsvg-convert', '-o', os.path.join(out, 'contact_sheet.png'), svg], check=True)
    os.remove(svg)

def main(src, out):
    os.makedirs(os.path.join(out, 'OBJ'), exist_ok=True); os.makedirs(os.path.join(out, 'Previews'), exist_ok=True)
    _, _, _, _, rf = macbin(src)
    rs = resources(rf)
    load_patterns(next(b for t, i, n, a, b in rs if t == 'PATN' and i == 2))
    objs = sorted((i, n, b) for t, i, n, a, b in rs if t == 'OBJS')
    rows = ['| ID | Name | Vertices | Polygons | Lines | Draw-order lists | Size (x × y × z) |', '|---:|---|---:|---:|---:|---:|---|']
    for rid, name, b in objs:
        verts, polys, end = parse(b)
        base = f'{rid}_{safe(name)}'
        write_obj(os.path.join(out, 'OBJ', base + '.obj'), name, verts, polys)
        img = render(verts, polys)
        png(os.path.join(out, 'Previews', base + '.png'), 256, 256, img)
        v = verts[4:]; ext = [max(p[k] for p in v) - min(p[k] for p in v) for k in range(3)]
        nl = struct.unpack('>h', b[end:end + 2])[0] + 1
        rows.append(f'| {rid} | {name} | {len(v)} | {sum(1 for p in polys if p[0] != 4)} | {sum(1 for p in polys if p[0] == 4)} | {nl} | {ext[0]} × {ext[1]} × {ext[2]} |')
    contact_sheet(out, [(rid, name, f'{rid}_{safe(name)}') for rid, name, b in objs])
    open(os.path.join(out, 'objects_table.md'), 'w').write('\n'.join(rows) + '\n')
    print(len(objs), 'objects exported')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
