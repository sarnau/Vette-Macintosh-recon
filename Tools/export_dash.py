#!/usr/bin/env python3
"""Reassemble the VETTE! colour dashboard the way the game draws it (CODE 6 +0x5162 and the routines below).

usage: export_dash.py <game folder> <out png> [mph rpm gear gears seconds]
The dash, PICT 24055 (512 x 146), is drawn at screen row 197. There are no needles: the gauges are LED arcs,
blitted from an unlit and a lit picture.
  MPH (+0x29A6):  n = 0 below 5 mph, else ((mph - 5) >> 2 + 1) x 3 below 85, else 60; the lit arc (PICT 16972) covers
                  its bottom n rows over the unlit one (PICT 16939) at (120, 272). Digits (PICT 18439, 8 px) at x 144/152/160, y 310.
  RPM (+0x2762):  the lit arc (PICT 4612) covers v = rpm / 100 pixels from the left over the unlit one (PICT 28429) at
                  (272, 272); 18 px from 6500 rpm up (a quirk). Digits (rpm / 100) at x 316/324, y 310.
  Gear (+0x50A4): shifter gate PICT 9999 at (392, 278), gear PICT at (424, 291): 10000 + g (4 gears),
                  10006 + g (5 gears), 10013 + g (6 gears).
  Clock (+0x3520): 8 x 8 digits (PICT 3726) at y 240, x 192 (h), 208/216 (min), 232/240 (s).
The PICT renders come from 'Vette! PICT renders/Color'.
"""
import base64, os, subprocess, sys

DASH_Y = 197

def main(root, out, mph=120, rpm=5200, gear=4, gears=5, seconds=83):
    src = os.path.join(root, 'Vette! PICT renders', 'Color')
    uri = lambda n: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(src, f'PICT_{n}.png'), 'rb').read()).decode()
    parts = []
    def blit(n, x, y, w, h, sx=0, sy=0):   # copy the (sx, sy, w, h) part of PICT n to screen (x, y)
        if w > 0 and h > 0:
            parts.append(f'<svg x="{x}" y="{y - DASH_Y}" width="{w}" height="{h}" viewBox="{sx} {sy} {w} {h}">'
                         f'<image href="{uri(n)}" style="image-rendering:pixelated"/></svg>')
    blit(24055, 0, DASH_Y, 512, 146)
    n = 0 if mph < 5 else (((mph - 5) >> 2) + 1) * 3 if mph < 85 else 60
    blit(16939, 120, 272, 56, 61)
    blit(16972, 120, 272 + 61 - n, 56, n, 0, 61 - n)
    for k, d in enumerate(f'{mph:03d}'):
        blit(18439, 144 + 8 * k, 310, 8, 13, 8 * int(d))
    v = rpm // 100
    blit(28429, 272, 272, 72, 61)
    blit(4612, 272, 272, 18 if v >= 65 else v, 61)
    for k, d in enumerate(f'{v:02d}'[-2:]):
        blit(18439, 316 + 8 * k, 310, 8, 13, 8 * int(d))
    blit(9999, 392, 278, 122, 65)
    blit({4: 10000, 5: 10006}.get(gears, 10013) + gear, 424, 291, 40, 29)
    h, m, s = seconds // 3600, seconds // 60 % 60, seconds % 60
    for x, d in ((192, h % 10), (208, m // 10), (216, m % 10), (232, s // 10), (240, s % 10)):
        blit(3726, x, 240, 8, 8, 8 * d)
    svg = out[:-4] + '.svg'
    open(svg, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="292" viewBox="0 0 512 146">'
                         + ''.join(parts) + '</svg>')
    subprocess.run(['rsvg-convert', '-o', out, svg], check=True); os.remove(svg)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:8]))
