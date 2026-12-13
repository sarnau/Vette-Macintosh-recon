#!/usr/bin/env python3
"""VETTE! driving physics (ColorVette! CODE 6), re-implemented with the game's integer arithmetic.

usage: vette_physics.py <game folder> [out dir]

Time base: A5-20424 holds the measured frame rate, 60 / ticks per frame, clamped to 4..29 (CODE 1 +0x2982;
the loop waits while it would be >= 30, so the game runs at most 20 fps). Every per-frame rate below is
divided by it, so the table values are per second and the result does not depend on the frame rate
(apart from rounding; remainders carry over in the car's fraction field +70 / +80).

Car record (PERF words 1..37 are copied to offsets 0..72 at CODE 6 +0x6BA):
  +26 speed (mph)   +28 gear (0 = neutral)   +30 gear count (PERF word 16)   +32 throttle   +34 brake
  +46 automatic (PERF word 24)   +66 engine accumulator   +68 rpm / 100   +70 fraction   +104 slide
  +12 heading, +100 travel direction (14 bits per turn)   +84 tag ('VETT' player, 'OPPO' opponent)
Car table index (A5-21804): player car 0..3 (PERF 100..400), opponent 4..7 (PERF 500..800, A5-21802 + 4).
Per-car tables (A5 globals, initialised data):
  A5-13280 drive (accumulator per second)      A5-13264 rev limit      A5-13232 idle rpm
  A5-13216 upshift rpm   A5-13200 downshift rpm   A5-12976 gear ratio [car][gear] (speed = rpm * ratio / 10)
  A5-13248 accumulator divisor per gear (rpm = accumulator / gear)
Per frame (CODE 6 +0x3982):
  brake:    speed -= BRAKEPERSEC / s (A5-13466, 53 from pref 1); rpm and accumulator follow the speed.
  throttle: accumulator += drive / s (33 in neutral; player only: halved on grass, -2 for an automatic);
            rpm = accumulator / gear (idle minimum); automatic shift (+0x375C); at the rev limit the
            frame's gain is taken back.
  coast:    accumulator -= 6 / s (8 with a manual gearbox, 30 in neutral).
  speed = rpm * ratio[car][gear] / 10.
Movement: the player moves speed * 6 / fps units per frame (+0x447C); the opponent speed * 58 / 10 / fps,
after the difficulty scale (+0xADA: A5-21542 = 0 -> 3/4, 1 -> 7/8, 2 -> full speed).
The opponent gets gear 1 and full throttle at the start (+0x8DA) and only brakes for cars ahead of it
(+0x1C06: look-ahead 700/550/370 units by speed); it does not slow for corners.
Handling constants come from 'pref' 1 (LOADPREFS overwrites the initialised globals at startup; the names are the
hidden CNTL sliders): SKID_SENS 65, BRAKEPERSEC 53, MINTURNRATE 10, MAXTURNRATE 304, SKID_RATE 1575, SKID_SCRUB 49,
TURNCORRECTION 2077 (the initialised data has 30, 30, 4, 200, 2730, 48, 1200).
Steering (keyboard, CODE 1 +0x27AA): wheel += 4 * (MINTURNRATE >> speed / 20, at least 1) per frame while a key is
held, clamped to +-MAXTURNRATE; heading += wheel per frame (not scaled by the frame rate). Releasing the keys returns
to the mouse wheel.
Skid (+0x3854): above SKID_SENS + [1000,120,100,75,60,50,40,30][7 / (200 / |wheel|) - 1] mph (50 less on grass) the
car slides (no skid once |wheel| > 200, where 200 / |wheel| is 0): slide = +-SKID_RATE, decaying by 1200 / s; the
view heading turns by slide / s, the travel direction by TURNCORRECTION / s, and the engine loses SKID_SCRUB / s.
"""
import json, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mpw_a5init import Globals

PLAYER = ['Stock Corvette', 'Callaway ZR-1', 'Callaway Twin Turbo', 'Callaway Sledgehammer']
OPPONENT = ['Porsche 928', 'Ferrari Testarossa', 'Lamborghini Countach', 'Ferrari F40']
# pref 1 words -> globals (LOADPREFS) and the CNTL slider that edits each
PREF_GLOBALS = [-13468, -13466, -21282, -9482, -20450, -20448, -13464, -13970, -13460, -13356, -13456]
PREF_NAMES = {-13468: 'SKID_SENS', -13466: 'BRAKEPERSEC', -20450: 'MINTURNRATE', -20448: 'MAXTURNRATE', -13464: 'SKID_RATE',
              -13970: 'TRAFFIC_DENSITY', -13460: 'SKID_SCRUB', -13356: 'GRAVITY_RATE', -13456: 'TURNCORRECTION'}
DIFFICULTY = [(3, 4), (7, 8), (1, 1)]   # opponent distance scale by A5-21542

def tables(root):
    g = Globals(open(os.path.join(root, 'Resources', 'ColorVette!', 'CODE_10'), 'rb').read())
    row = lambda a, n=8: [g.w(a + 2 * i) for i in range(n)]
    t = {'drive': row(-13280), 'limit': row(-13264), 'gdiv': row(-13248), 'idle': row(-13232),
         'up': row(-13216), 'down': row(-13200), 'ratio': [row(-12976 + 16 * k) for k in range(8)],
         'brake': g.w(-13466), 'skid': row(-13184), 'skid_add': g.w(-13468), 'slide': g.w(-13464),
         'wheel_step': g.w(-20450), 'wheel_max': g.w(-20448), 'scrub': g.w(-13460)}
    # LOADPREFS (CODE 5 +0xA04, called at startup from CODE 1 +0x1EF6) overwrites eleven globals from 'pref' 1, the
    # values of the hidden tuning sliders (CNTL 1111-1120); the shipped values replace the initialised data
    pref = struct.unpack('>11h', open(os.path.join(root, 'Resources', 'ColorVette!', 'pref_1'), 'rb').read()[:22])
    t['pref'] = dict(zip(PREF_GLOBALS, pref))
    t['grav'] = t['pref'][-13356]   # GRAVITY_RATE: gravity step per frame = grav / fps (CODE 6 +0x426C)
    for key, a in (('skid_add', -13468), ('brake', -13466), ('wheel_step', -20450), ('wheel_max', -20448),
                   ('slide', -13464), ('scrub', -13460)):
        t[key] = t['pref'][a]
    t['gears'], t['auto'] = [], []
    for rid in range(100, 900, 100):
        w = struct.unpack('>55h', open(os.path.join(root, 'Resources', 'VETTE!.Data', f'PERF_{rid}'), 'rb').read())
        t['gears'].append(w[16]); t['auto'].append(w[24])
    return t

class Car:
    def __init__(self, t, idx, player=False):
        self.t, self.idx, self.player = t, idx, player
        self.n, self.auto = t['gears'][idx], t['auto'][idx]
        if player and not self.auto:   # a manual gearbox: the driver shifts at the hint, but skips the ZR-1's overdrive
            r = t['ratio'][idx][1:self.n + 1]
            self.n = r.index(max(r)) + 1
        self.speed, self.gear, self.acc, self.rpm, self.frac = 0, 1, 0, 0, 0
        self.grass = False

    def _rpm(self):
        t, idle = self.t, self.t['idle'][self.idx]
        if idle >= self.acc:
            self.rpm = self.acc = idle
        else:
            d = t['gdiv'][self.gear]
            self.rpm = self.acc // d if d else self.acc

    def _div(self, v, fps):
        q, self.frac = divmod(v + self.frac, fps)
        return q

    def _shift(self):
        t, i = self.t, self.idx
        if not self.gear:
            return
        while True:
            if self.rpm > t['up'][i] and self.gear < self.n:
                self.gear += 1; self._rpm()
            elif self.rpm < t['down'][i] and self.gear != 1:
                self.gear -= 1; self._rpm()
            else:
                return

    def step(self, fps, throttle=True, brake=False):
        t, i = self.t, self.idx
        ratio = t['ratio'][i][self.gear]
        if brake:
            self.speed -= self._div(t['brake'], fps)
            if self.speed < 0:
                self.speed = 0; self.rpm = self.acc = t['idle'][i]
            else:
                self.rpm = self.speed * 10 // ratio if ratio else self.speed * 10
                d = t['gdiv'][self.gear]
                self.acc = self.rpm * d if d else self.rpm
            return
        if throttle:
            d6 = 33 if not self.gear else t['drive'][i]
            if self.player and self.grass:
                d6 -= d6 >> 1
            if self.player and self.auto:
                d6 -= 2
            q = self._div(d6, fps)
            self.acc += q
            self._rpm(); self._shift()
            if t['limit'][i] <= self.rpm:
                self.acc -= q; self._rpm()
        else:
            if self.acc:
                self.acc -= self._div(30 if not self.gear else 6 if self.auto else 8, fps)
            self._rpm(); self._shift()
        ratio = t['ratio'][i][self.gear]
        if ratio:
            self.speed = self.rpm * ratio // 10
        elif self.speed:
            self.speed = max(0, self.speed - self._div(2, fps))

def run(t, idx, fps=20, seconds=60, player=False):
    """Full throttle from rest: [(time, speed, gear, rpm)] per frame."""
    c, out = Car(t, idx, player), []
    for f in range(int(seconds * fps)):
        c.step(fps)
        out.append(((f + 1) / fps, c.speed, c.gear, c.rpm))
    return out

def summary(t, fps=20):
    rows = []
    for idx in range(8):
        tr = run(t, idx, fps, 120, player=idx < 4)
        top = max(s for _, s, _, _ in tr)
        at = lambda v: next((tm for tm, s, _, _ in tr if s >= v), None)
        n = t['gears'][idx]
        rows.append({'car': (PLAYER + OPPONENT)[idx], 'idx': idx, 'gears': n, 'automatic': bool(t['auto'][idx]),
                     'top': top, 'limit': t['limit'][idx] * 100, 'ratios': t['ratio'][idx][1:n + 1],
                     'up': t['up'][idx] * 100, 'down': t['down'][idx] * 100, 'drive': t['drive'][idx],
                     't60': at(60), 't100': at(100), 'ttop': at(top)})
    return rows

def scale(speed, diff):
    """Opponent speed after the difficulty scale (CODE 6 +0xADA)."""
    return speed - (speed >> 3) * (2 - diff) if diff < 2 else speed

def opponent_race(t, idx, diff, legs, fps=20):
    """Seconds for the opponent to drive <legs> ([(grid, [(x, z), ...])] from route_legs) from a standing start.
    Each frame it moves scale(speed) * 58 / 10 / fps units toward its target and stops on reaching it
    (+0xB9A); the next target is taken the frame after. Street targets are the course points, freeway
    targets one FREE step each, so on the freeway the car covers at most one step per frame."""
    c, f, frac = Car(t, idx), 0, 0
    for g, pts in legs:
        x, z = pts[0]
        for tx, tz in pts[1:]:
            while True:
                c.step(fps); f += 1
                q, frac = divmod(scale(c.speed, diff) * 58 // 10 + frac, fps)
                d = math.hypot(tx - x, tz - z)
                if q >= d:
                    x, z = tx, tz; break
                x += (tx - x) * q / d; z += (tz - z) * q / d
    return f / fps

def main(root, out=None):
    t = tables(root)
    rows = summary(t)
    for r in rows:
        print(f"{r['car']:24} gears {r['gears']} {'auto' if r['automatic'] else 'man.'}  top {r['top']:3} mph"
              f"  0-60 {r['t60'] or 0:5.1f} s  0-100 {r['t100'] or 0:5.1f} s")
    from vette_tracks import parse_clst, route_legs, start_positions, course_index
    from vette_freeway import parse as parse_freeway
    from export_tracks import NAMES
    free = parse_freeway(os.path.join(root, 'Resources', 'VETTE!.Data'))[0]
    starts = start_positions(root)
    courses = []
    for rid, name in sorted(NAMES.items()):
        secs = parse_clst(open(os.path.join(root, 'Resources', 'VETTE!.Data', f'CLST_{rid}'), 'rb').read())
        legs = route_legs(secs, free, starts[course_index(rid)][:2])
        L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for g, pts in legs for a, b in zip(pts, pts[1:]))
        times = {f'{OPPONENT[k]} @ {fps} fps': [round(opponent_race(t, 4 + k, d, legs, fps), 1) for d in range(3)]
                 for k in range(4) for fps in (10, 20)}
        courses.append({'id': rid, 'name': name, 'length': round(L), 'opponent_times': times})
        print(f'{name:12} {L:7.0f} units  ' + '  '.join(f'{k.split()[1][:6]}/{k.split()[-2]}fps {v[0]:5.1f}-{v[2]:5.1f}s' for k, v in times.items() if 'Porsche' in k or 'F40' in k))
    if out:
        os.makedirs(out, exist_ok=True)
        json.dump({'tables': t, 'cars': rows, 'courses': courses}, open(os.path.join(out, 'physics.json'), 'w'), indent=1)
    return t, rows, courses

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
