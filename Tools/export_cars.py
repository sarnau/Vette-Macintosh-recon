#!/usr/bin/env python3
"""Chart and tabulate the VETTE! cars as the game drives them (see vette_physics.py).

usage: export_cars.py <game folder> <out dir>
Left: speed from a standing start at full throttle (the game's integer physics at 20 fps; the player's manual
gearboxes shift at the game's shift hint). Right: the speed each gear reaches at the rev limit
(limit x ratio / 10). PERF supplies only the gear count (word 16) and the automatic flag (word 24); the game
copies words 1-37 into the car record, so words 40-54 (per-gear values ending in a sentinel) are never read.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vette_physics as vp

COLORS = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948']  # validated categorical order
NAMES = vp.PLAYER + vp.OPPONENT

def axes(x0, y0, W, H, title, unit, xs, xlabel, ymax, ystep):
    gx = lambda v: x0 + 50 + (v - xs[0]) * (W - 70) / (xs[-1] - xs[0])
    gy = lambda v: y0 + H - 30 - v * (H - 85) / ymax
    p = [f'<text x="{x0}" y="{y0 + 14}" font-size="15" font-weight="600" fill="#1a1a19">{title}</text>',
         f'<text x="{x0}" y="{y0 + 30}" font-size="11" fill="#5f5e5a">{unit}</text>']
    for v in range(0, ymax + 1, ystep):
        p.append(f'<line x1="{x0 + 50}" x2="{x0 + W - 20}" y1="{gy(v):.1f}" y2="{gy(v):.1f}" stroke="#e8e7e2" stroke-width="1"/>'
                 f'<text x="{x0 + 44}" y="{gy(v) + 4:.1f}" font-size="11" fill="#5f5e5a" text-anchor="end">{v}</text>')
    for v in xs:
        p.append(f'<text x="{gx(v):.1f}" y="{y0 + H - 12}" font-size="11" fill="#5f5e5a" text-anchor="middle">{xlabel(v)}</text>')
    return p, gx, gy

def main(root, out):
    os.makedirs(out, exist_ok=True)
    t = vp.tables(root)
    rows = vp.summary(t)
    W, H = 1200, 470
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + 70}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H + 70}" fill="#fcfcfb"/>']
    p, gx, gy = axes(20, 20, 580, H, 'Speed from a standing start', 'mph, full throttle, game physics at 20 fps',
                     list(range(0, 31, 5)), lambda v: f'{v} s', 275, 25)
    s += p
    for k in range(8):
        tr = [(0, 0)] + [(tm, v) for tm, v, _, _ in vp.run(t, k, 20, 30, player=k < 4)]
        s.append(f'<polyline points="{" ".join(f"{gx(tm):.1f},{gy(v):.1f}" for tm, v in tr[::2])}" fill="none" '
                 f'stroke="{COLORS[k]}" stroke-width="2" stroke-linejoin="round"/>')
    p, gx, gy = axes(610, 20, 580, H, 'Top speed per gear', 'mph at the rev limit (limit × ratio / 10)',
                     list(range(1, 7)), lambda v: f'gear {v}', 275, 25)
    s += p
    for k in range(8):
        n = t['gears'][k]
        pts = [(g, t['limit'][k] * t['ratio'][k][g] // 10) for g in range(1, n + 1)]
        s.append(f'<polyline points="{" ".join(f"{gx(g):.1f},{gy(v):.1f}" for g, v in pts)}" fill="none" stroke="{COLORS[k]}" stroke-width="2" stroke-linejoin="round"/>')
        s += [f'<circle cx="{gx(g):.1f}" cy="{gy(v):.1f}" r="4" fill="{COLORS[k]}" stroke="#fcfcfb" stroke-width="2"/>' for g, v in pts]
    for k in range(8):   # legend, two rows
        x = 20 + (k % 4) * 290; y = H + 30 + (k // 4) * 20
        s.append(f'<rect x="{x}" y="{y - 9}" width="12" height="12" rx="2" fill="{COLORS[k]}"/>'
                 f'<text x="{x + 18}" y="{y + 1}" font-size="12" fill="#1a1a19">{NAMES[k]} (PERF {100 * (k + 1)})</text>')
    s.append('</svg>')
    svg = os.path.join(out, 'car_performance.svg')
    open(svg, 'w').write('\n'.join(s))
    subprocess.run(['rsvg-convert', '-o', svg[:-4] + '.png', svg], check=True); os.remove(svg)
    md = ['| PERF | Car | Gearbox | Rev limit | Shift up / down | Drive | Ratios | Top speed | 0–60 | 0–100 |',
          '|---:|---|---|---:|---|---:|---|---:|---:|---:|']
    for k, r in enumerate(rows):
        md.append(f"| {100 * (k + 1)} | {r['car']} | {r['gears']}-speed {'automatic' if r['automatic'] else 'manual'} | {r['limit']} rpm | "
                  f"{r['up']} / {r['down']} rpm | {r['drive']} | {' '.join(map(str, r['ratios']))} | {r['top']} mph | "
                  f"{r['t60']:.1f} s | {r['t100']:.1f} s |")
    open(os.path.join(out, 'cars.md'), 'w').write(
        '# VETTE! cars as the game drives them\n\n![chart](car_performance.png)\n\n'
        'From the game\'s per-car tables in the application globals (CODE 6 +0x3982; `Tools/vette_physics.py`). Speed = rpm × '
        'ratio / 10; the accumulator gains *Drive* per second at full throttle and rpm = accumulator / gear. '
        'Times are from a standing start at full throttle; the player\'s manual gearboxes shift at the game\'s shift hint '
        'and skip the ZR-1\'s 6th gear, an overdrive that tops out below 5th. The player\'s automatic loses 2 from *Drive*.\n\n'
        + '\n'.join(md) + '\n')
    print('\n'.join(md))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
