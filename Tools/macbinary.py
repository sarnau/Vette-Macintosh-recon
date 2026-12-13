#!/usr/bin/env python3
"""Wrap a macOS file (data fork, resource fork, Finder type/creator/flags) as a minimal MacBinary file.

Used for the colour application that `unar` unpacks from the installer's StuffIt archive:

    python3 -I Tools/macbinary.py "<unpacked>/ColorVette!" "Extracted Files/Color VETTE! (unstuffed)/ColorVette!.bin"

The header carries only the name, type, creator, Finder flags and fork lengths (no dates, no CRC), like the copy
in `Extracted Files/`.
"""
import os, struct, subprocess, sys


def finder_info(path):
    try:
        out = subprocess.run(['xattr', '-px', 'com.apple.FinderInfo', path], capture_output=True, text=True, check=True).stdout
        return bytes.fromhex(''.join(out.split()))
    except (subprocess.CalledProcessError, FileNotFoundError):
        return bytes(32)


def main(src, dst):
    data = open(src, 'rb').read()
    rp = os.path.join(src, '..namedfork', 'rsrc')
    rsrc = open(rp, 'rb').read() if os.path.exists(rp) else b''
    fi = finder_info(src)
    name = os.path.basename(src).encode('mac_roman')[:63]
    h = bytearray(128)
    h[1] = len(name); h[2:2 + len(name)] = name
    h[65:73] = fi[0:8]          # type, creator
    h[73] = fi[8]               # Finder flags, high byte
    h[83:91] = struct.pack('>II', len(data), len(rsrc))
    pad = lambda b: b + bytes(-len(b) % 128)
    open(dst, 'wb').write(bytes(h) + pad(data) + pad(rsrc))
    print(f'{dst}: data {len(data)}, resources {len(rsrc)}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
