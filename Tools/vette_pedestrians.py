#!/usr/bin/env python3
"""Extract the pedestrian pool for the viewer (Viewer/pedestrians.json) from the colour application's globals.

usage: vette_pedestrians.py <game folder> <out.json>

CODE 1 +0x4002 hands each street block in view a figure from the pool at A5-1256 (longs, A5-relative instance
addresses, -1 terminated). An instance (20 bytes) is a jump-table offset, then x, z, yaw, tilt, roll (words); the
jump-table entry is `lea record(A5), a0; rts`, the object record whose distance levels give the near model and the
far one (Simpleman). Blocks whose QUAD descriptor is in the sorted word list at A5-9442 get no figure.
"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vette_quad import load
from export_viewer import VEHICLES

POOL, EXCLUDED, SENTINEL = -1256, -9442, 16000
NOTES = {
    "source": "ColorVette! CODE 1 +0x4002 (assign), +0x4112 (draw), +0x3FC2/+0x3EDE/+0x3F88 (hit/reset); pool A5-1256, instances A5-1616..-1276 (20 bytes: JT stub, x, z, yaw, tilt, roll), list A5-1176",
    "far_model_name": "Simpleman (6610), drawn from near_dist to far_dist; nothing drawn beyond far_dist",
    "units": "x,z block-local (0..2047, added to cell*2048); yaw/tilt degrees; standing figures (tilt 0) are drawn with yaw = player's heading (car +12); knocked down: yaw = player heading - 180, tilt = 90",
    "excluded_types_meaning": "QUAD descriptor index = word 0 of the cell in the active block grid A5-9478 (MAPS 1000 streets; pedestrians are never built on the freeway grid); the list at A5-9442 is ascending and ends with 16000",
    "order": "Every frame, for each visible cell walked far-to-near (6, 9 or 12 cells by A5-9482 >0/0/<0, around the player car's cell), unless its QUAD index is in excluded_types: if the cell had an entry last frame it keeps it; otherwise it takes pool[A5-9492] and A5-9492 += 1, wrapping to 0 at the -1 terminator (19 entries; instance A5-1336 appears twice, at positions 7 and 14). One figure per cell."
}
NAMES = {rid: name for name, (rid, _) in VEHICLES.items()}


def main(root, out):
    game, _, _ = load(root)
    g, jt = game.g, game.jt
    c = {}
    def code(seg):
        if seg not in c:
            c[seg] = open(os.path.join(root, 'Resources', 'ColorVette!', f'CODE_{seg}'), 'rb').read()[4:]
        return c[seg]
    pool, a = [], POOL
    while g.l(a) != -1:
        inst = g.l(a); a += 4
        stub, x, z, yaw, tilt = struct.unpack('>ihhhh', g.bytes(inst, 12))
        off, _, seg = struct.unpack('>HHH', jt[(stub - 0x22) // 8 * 8:(stub - 0x22) // 8 * 8 + 6])
        op, rec = struct.unpack('>Hh', code(seg)[off:off + 4])
        assert op == 0x41ED, hex(op)                     # lea d(A5),a0
        levels = game.models(rec)
        (near_dist, _, near), (far_dist, _, far) = levels[0], levels[1]
        pool.append({'model': near, 'name': NAMES[near], 'far': far, 'near_dist': near_dist, 'far_dist': far_dist,
                     'scale': g.w(rec + 2), 'x': x, 'z': z, 'yaw': yaw, 'tilt': tilt, 'instance': inst, 'object_record': rec})
    excluded, a = [], EXCLUDED                          # ascending; the scan stops at the first value >= the type
    while g.w(a) != SENTINEL:
        excluded.append(g.w(a)); a += 2
    data = {'source': NOTES['source'], 'pool': pool, 'far_model_name': NOTES['far_model_name'], 'units': NOTES['units'],
            'excluded_types': excluded, 'excluded_types_meaning': NOTES['excluded_types_meaning'], 'order': NOTES['order']}
    open(out, 'w').write(json.dumps(data, indent=1) + '\n')
    print(f'{len(pool)} pool entries, excluded block types {excluded}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
