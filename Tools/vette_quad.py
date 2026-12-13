#!/usr/bin/env python3
"""Decode VETTE! city blocks: 'QUAD' 1000 descriptors, 'MAPS' 1000 grid and the per-type handlers.

QUAD 1000 (big-endian words):
  word         length in words of the descriptor area
  descriptors  until a lone 0xFFFF:
     ground list:  hdr0, hdr1, then entries (type, a, b, c) ... 0xFFFF
                   (a, b, c arrive in d0, d1, d2: z offset, x offset, variant; handlers may override)
     object list:  entries (type, dx, dz, dy) ... 0xFFFF
MAPS 1000 (2-byte header, then 52 x 47 cells of two words, row-major, row 0 = south):
  word 0  descriptor index for the cell (QUAD pointer table, 300 slots)
  word 1  low byte: elevation level (x 224 units); high byte: not used by the block drawer
Each entry 'type' indexes a 4-byte handler table in the application globals. Ground
handlers (first list) draw flat shapes from a shape table; object handlers (second list)
return an object record (with a distance-level list of OBJS models) and may set the
model's yaw/roll or nudge its position. Everything here is read from ColorVette!.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mpw_a5init import Globals

CELL, LEVEL = 2048, 224
GRID_W, GRID_H, GRID_USED = 52, 47, 2392   # the drawer treats cells >= 2392 (52 x 46) as descriptor 0

# ColorVette! globals (A5-relative)
HANDLERS = -16536    # 4-byte jump-table offsets, indexed by entry type
OBJS_IDS = -30222    # OBJS resource IDs loaded at start-up, -1 terminated
GEOM_PTRS = -24064   # pointer to the loaded model for each OBJS_IDS slot
SHAPES = -2344       # ground shape pointers
SHAPE_VAR, COLOR_VAR = -9496, -9498   # A5 words a ground handler sets before drawing

def parse_quad(d):
    """List of descriptors: dict(hdr=(h0, h1), ground=[(type, a, b, c)], objects=[(type, dx, dz, dy)])."""
    w = lambda p: struct.unpack('>h', d[p:p + 2])[0]
    out, p = [], 2
    while w(p) != -1:
        lists = []
        for _ in range(2):
            s = p
            while w(p) != -1:
                p += 2
            lists.append([w(s + 2 * k) for k in range((p - s) // 2)])
            p += 2
        g, o = lists
        # one descriptor (191) has a stray word in its ground list; entries stay 4-word aligned from the start
        out.append({'hdr': tuple(g[:2]), 'ground': [tuple(g[k:k + 4]) for k in range(2, len(g) - 3, 4)],
                    'objects': [tuple(o[k:k + 4]) for k in range(0, len(o) - 3, 4)]})
    return out

def parse_maps(d):
    """MAPS 1000/1100: returns [(descriptor, level, extra)] for 52 x 47 cells."""
    body = d[len(d) - GRID_W * GRID_H * 4:]
    cells = []
    for i in range(GRID_W * GRID_H):
        q, v = struct.unpack('>hH', body[4 * i:4 * i + 4])
        cells.append((q, struct.unpack('b', bytes([v & 0xff]))[0], v >> 8))
    return cells

# A5 addresses that differ between the builds (B&W values, for cross-checking the B&W application)
BW = {'HANDLERS': -14200, 'OBJS_IDS': -30758, 'GEOM_PTRS': -24600, 'SHAPES': -2276,
      'SHAPE_VAR': -9428, 'COLOR_VAR': -9430, 'ORIGIN': (-9444, -9440, -9436),
      'DRAW': {810: 'poly', 818: 'line', 826: 'poly', 834: 'poly'}}

class Game:
    def __init__(self, code0, code7, a5init, build=None):
        b = build or {}
        self.handlers, self.shapes_at = b.get('HANDLERS', HANDLERS), b.get('SHAPES', SHAPES)
        self.shape_var, self.color_var = b.get('SHAPE_VAR', SHAPE_VAR), b.get('COLOR_VAR', COLOR_VAR)
        self.origin = b.get('ORIGIN', (-9512, -9508, -9504))   # drawing origin x, y, z (A5)
        self.draw = b.get('DRAW', {826: 'poly', 834: 'line', 842: 'poly', 850: 'poly'})   # jump-table slots of the shape drawers
        objs_ids, geom_ptrs = b.get('OBJS_IDS', OBJS_IDS), b.get('GEOM_PTRS', GEOM_PTRS)
        self.g = Globals(a5init)
        self.jt = code0[16:]
        self.c7 = code7[4:]
        ids, a = [], objs_ids
        while self.g.w(a) != -1:
            ids.append(self.g.w(a)); a += 2
        self.geom = {self.g.l(geom_ptrs + 4 * k): rid for k, rid in enumerate(ids)}

    def handler(self, t):
        """(segment, offset) of entry type t."""
        a = self.g.l(self.handlers + 4 * t)
        off, _, seg = struct.unpack('>HHH', self.jt[(a - 0x22) // 8 * 8:(a - 0x22) // 8 * 8 + 6])
        return seg, off

    def models(self, rec):
        """OBJS IDs of an object record's distance levels: [(max distance, flags, OBJS id or None)]."""
        p, out = self.g.l(rec + 4), []
        while True:
            dist, flags = self.g.w(p) & 0xffff, self.g.w(p + 2) & 0xffff
            out.append((dist, flags, self.geom.get(self.g.l(p + 8))))
            if dist == 0xffff or len(out) > 8:
                return out
            p += 12

    def run(self, t, d2=0, d0=0, d1=0):
        """Symbolically run handler t. Returns dict(record, angles, offset, decals, special)."""
        seg, off = self.handler(t)
        res = {'seg': seg, 'off': off, 'record': None, 'angles': {}, 'offset': [0, 0, 0], 'decals': [], 'special': []}
        if seg == 1 and off == 0x3B96:   # CODE 1 +0x3B96: shape 18 (ramp square, y -224) in colour 14 at z offset 1792
            res['decals'].append({'shape': 18, 'color': 14, 'dz': 1792, 'dx': 0, 'line': False, 'origin': None})
            return res
        if seg != 7:
            res['special'].append(f'code in CODE {seg}')
            return res
        c, p = self.c7, off
        w = lambda q: struct.unpack('>h', c[q:q + 2])[0]
        l = lambda q: struct.unpack('>i', c[q:q + 4])[0]
        # the drawer loads an entry's a, b, c into d0, d1, d2
        reg, var, lvar, cmp, alts, a0, stack, calls = {k: 0 for k in range(8)}, {}, {}, None, [], 0, [], []
        reg[0], reg[1], reg[2] = d0, d1, d2
        for _ in range(5000):
            op = c[p:p + 2].hex(); o = int(op, 16)
            if op == '4e75':
                if not calls:
                    break
                p = calls.pop(); continue
            elif op == '41ed':                          # lea d(A5),a0  -> object record / table
                res['record'] = a0 = w(p + 2); p += 4
            elif o & 0xf1ff == 0x303c:                  # move.w #v,dN
                reg[(o >> 9) & 7] = w(p + 2); p += 4
            elif o & 0xfff8 == 0x4240:                  # clr.w dN
                reg[o & 7] = 0; p += 2
            elif o & 0xf1f8 == 0x3000:                  # move.w dS,dD
                reg[(o >> 9) & 7] = reg[o & 7]; p += 2
            elif o & 0xfff8 == 0x3b40:                  # move.w dN,d(A5)
                var[w(p + 2)] = reg[o & 7]; p += 4
            elif op == 'e340':                          # asl.w #1,d0
                reg[0] = (reg[0] << 1) & 0xffff; p += 2
            elif op == '3430' and w(p + 2) == 0:        # move.w 0(a0,d0.w),d2
                reg[2] = self.g.w(a0 + reg[0]); p += 4
            elif op == '2b7c':                          # move.l #v,d(A5): absolute drawing origin
                lvar[w(p + 6)] = l(p + 2); p += 8
            elif op == '42ad':                          # clr.l d(A5)
                lvar[w(p + 2)] = 0; p += 4
            elif op == '426d':                          # clr.w d(A5)
                var[w(p + 2)] = 0; p += 4
            elif op == '2f2d':                          # move.l d(A5),-(sp): save origin
                p += 4
            elif op == '2b5f':                          # move.l (sp)+,d(A5): restore origin
                lvar.pop(w(p + 2), None); p += 4
            elif op == '3f07':
                stack.append(reg[7]); p += 2
            elif op == '3e1f':
                reg[7] = stack.pop(); p += 2
            elif op == '55cf':                          # dbcs d7 (carry is clear here: acts as dbf)
                reg[7] -= 1
                p = p + 2 + w(p + 2) if reg[7] != -1 else p + 4
            elif op in ('0c45', '0c47'):                # cmpi.w #v,d5/d7
                cmp = reg[int(op[3])] - w(p + 2); p += 4
            elif o & 0xf100 == 0x7000:                  # moveq #v,dN
                reg[(o >> 9) & 7] = struct.unpack('b', c[p + 1:p + 2])[0]; p += 2
            elif o & 0xfff8 == 0x0640:                  # addi.w #v,dN
                reg[o & 7] += w(p + 2); p += 4
            elif op == '337c':                          # move.w #v,d(a1) -> rotation
                res['angles'][w(p + 4)] = w(p + 2) & 0xffff; p += 6
            elif op in ('06a9', '04a9', '0691', '0491'):  # add/sub.l #v,(d)(a1) -> position
                sign = 1 if op[:2] == '06' else -1
                field = w(p + 6) if op[2:] == 'a9' else 0
                res['offset'][{0: 1, 4: 0, 8: 2}[field]] += sign * l(p + 2)
                p += 8 if op[2:] == 'a9' else 6
            elif op == '3b7c':                          # move.w #v,d(A5)
                var[w(p + 4)] = w(p + 2); p += 6
            elif op == '4ead' and w(p + 2) in self.draw:   # draw ground shape (as a polygon, or as a line)
                ox_, oy_, oz_ = self.origin
                org = (lvar[ox_], lvar.get(oy_, 0), lvar[oz_]) if ox_ in lvar else None
                res['decals'].append({'shape': var.get(self.shape_var), 'color': var.get(self.color_var),
                                      'dz': reg[0], 'dx': reg[1], 'line': self.draw[w(p + 2)] == 'line', 'origin': org})
                p += 4
            elif op == '0c42':                          # cmpi.w #v,d2
                cmp = reg[2] - w(p + 2); p += 4
            elif op == '4a6d':                          # tst.w d(A5): option flags, assumed off
                cmp = 0; p += 4
            elif op in ('0c2d', '0c6d'):                # cmpi.b/w #v,d(A5): game-state test, state taken as 0
                v = c[p + 3] if op == '0c2d' else w(p + 2)
                res['special'].append(f'tests A5{w(p + 4):+d} against {v}')
                if op == '0c2d' and len(alts) < 4:
                    alts.append(p)
                cmp = -v; p += 6
            elif op == '336d':                          # move.w d(A5),d(a1): animated rotation
                res['special'].append(f'angle +{w(p + 4)} animated from A5{w(p + 2):+d}'); p += 6
            elif op in ('6700', '6600'):                # beq/bne.w
                take = (cmp == 0) == (op == '6700')
                p = p + 2 + w(p + 2) if take else p + 4
            elif c[p] in (0x66, 0x67, 0x6c, 0x6d, 0x6e, 0x6f) and c[p + 1]:   # bne/beq/bge/blt/bgt/ble.s
                take = {0x67: cmp == 0, 0x66: cmp != 0, 0x6c: cmp >= 0, 0x6d: cmp < 0, 0x6e: cmp > 0, 0x6f: cmp <= 0}[c[p]]
                p = p + 2 + struct.unpack('b', c[p + 1:p + 2])[0] if take else p + 2
            elif op == '6000':
                p = p + 2 + w(p + 2)
            elif c[p] == 0x60 and c[p + 1]:
                p = p + 2 + struct.unpack('b', c[p + 1:p + 2])[0]
            elif op == '4eba':                          # jsr d(pc): shared drawing subroutine
                res['special'].append(f'calls CODE 7 +{p + 2 + w(p + 2):#x}')
                calls.append(p + 4); p = p + 2 + w(p + 2)
            else:                                       # computed (e.g. spinning) object: take its record
                res['special'].append(f'computed handler (op {op} at +{p:#x})')
                while c[p:p + 2].hex() not in ('41ed', '4e75'):
                    p += 2
                if c[p:p + 2].hex() == '41ed':
                    res['record'] = w(p + 2)
                break
        return res

    def shape(self, n):
        """Ground shape n: list of (x, y, z) points (y up is negative)."""
        p = self.g.l(self.shapes_at + 4 * n) + 2
        pts = []
        while p < self.shapes_at and self.g.w(p) == -1:   # the last shape ends where the pointer table starts
            pts.append((self.g.w(p + 2), self.g.w(p + 4), self.g.w(p + 6))); p += 8
        return pts

def load(root, maps=1000):
    rd = lambda *a: open(os.path.join(root, 'Resources', *a), 'rb').read()
    game = Game(rd('ColorVette!', 'CODE_0'), rd('ColorVette!', 'CODE_7'), rd('ColorVette!', 'CODE_10'))
    return game, parse_quad(rd('VETTE!.Data', 'QUAD_1000')), parse_maps(rd('VETTE!.Data', f'MAPS_{maps}'))
