#!/usr/bin/env python3
"""Export VETTE! 'INST' sounds to WAV.

usage: export_sounds.py <VETTE!.Data MacBinary> <out dir>
INST = 8-bit unsigned PCM. Most have an 8-byte header (loopStart, loopEnd, rateCode, count);
the long recordings are headerless. The driver mixes at 11,127 Hz (22,254 Hz output, each value written twice) and
the game passes the playback rate with every Play call; the header's rateCode (a base note for the unused sequencer)
is ignored. So heli and horn play at 22,254 Hz, the engine at 4,584 Hz at idle (BogasPitch 27000 / 65536 x 11,127; up
to 14,432 Hz at full revs) and everything else at 11,127 Hz. Looped sounds also get a '_loop' file with the loop
section repeated four times.
"""
import os, struct, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsrc import macbin, resources

MIX_RATE = 11127            # Hz: BGAS +0x1F4A, 185 mix steps per 60 Hz tick
RATES = {17804: 22254, 3523: 22254, 11584: 4584}   # heli, horn (rate 131072 / 2); Engine at idle pitch

def decode(d, rid):
    """-> (samples, rate, loop (start, end) or None, has_header)."""
    a, b, r, n = struct.unpack('>HHHH', d[:8])
    rate = RATES.get(rid, MIX_RATE)
    if r in (0x1900, 0x2500):
        s = d[8:8 + n] if n else d[8:]
        return s, rate, (a, b) if b > a else None, True
    return d, rate, None, False

def write_wav(path, samples, rate):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(rate)
        w.writeframes(samples)   # WAV 8-bit is unsigned, same as the Mac data

def main(src, out):
    os.makedirs(out, exist_ok=True)
    rows = ['| ID | Name | Header | Samples | Rate | Seconds | Loop |', '|---:|---|---|---:|---:|---:|---|']
    for t, rid, name, attr, d in sorted(resources(macbin(src)[4]), key=lambda r: r[1]):
        if t != 'INST':
            continue
        s, rate, loop, hdr = decode(d, rid)
        base = f'{rid}_{name.replace(" ", "_")}'
        write_wav(os.path.join(out, base + '.wav'), s, rate)
        if loop:
            write_wav(os.path.join(out, base + '_loop.wav'), s[:loop[0]] + s[loop[0]:loop[1]] * 4 + s[loop[1]:], rate)
        rows.append(f'| {rid} | {name} | {"yes" if hdr else "no"} | {len(s)} | {rate} | {len(s) / rate:.2f} | {f"{loop[0]}–{loop[1]}" if loop else ""} |')
    open(os.path.join(out, 'sounds.md'), 'w').write('# VETTE! sounds (INST)\n\nPlayback rates as the game plays them, from the sound driver and its call sites (see Tools/export_sounds.py). Engine is listed at its idle pitch.\n\n' + '\n'.join(rows) + '\n')
    print(len(rows) - 2, 'sounds')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
