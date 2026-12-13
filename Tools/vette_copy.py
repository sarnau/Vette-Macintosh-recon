#!/usr/bin/env python3
"""Decode VETTE! copy-protection questions (COPY 1) and answers (A5 globals in CODE 10).

usage: vette_copy.py <COPY_1> <CODE_10>
"""
import sys

def dec(b):
    return bytes((x + 0x14) & 0xff for x in b)

def pstr(b):
    s = dec(b)
    return s[1:1 + s[0]].decode('mac_roman')

def main(copy_path, code_path):
    raw = open(copy_path, 'rb').read()
    recs = [r for r in raw[2:].split(b'\xff') if r]
    questions = [(pstr(recs[i]), pstr(recs[i + 1])) for i in range(0, len(recs) - 1, 2)]
    code = open(code_path, 'rb').read()
    # locate the 11-byte-per-entry answer table via the known answer #7 ("1933")
    base = code.find(bytes([(4 - 0x14) & 0xff]) + bytes(ord(c) - 0x14 for c in '1933')) - 7 * 11
    for k, (l1, l2) in enumerate(questions):
        ans = pstr(code[base + 11 * k:base + 11 * k + 11])
        print(f'{k}\t{ans}\t{l1} {l2}')

if __name__ == '__main__':
    main(*sys.argv[1:3])
