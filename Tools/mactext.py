#!/usr/bin/env python3
"""Convert a classic Mac text file (Mac Roman, CR line ends) to UTF-8 with LF, spelling out the typographic
characters as ASCII the way `Extracted Files/Read me first.txt` does (the copyright sign is kept).

    python3 -I "Tools/mactext.py" "Resources/Read me first/_datafork" "Extracted Files/Read me first.txt"
"""
import sys

ASCII = {'™': '[tm]', '…': '...', '—': '--', '–': '-', '“': '"', '”': '"', '‘': "'", '’': "'", '•': '*'}

if __name__ == '__main__':
    s = open(sys.argv[1], 'rb').read().decode('mac_roman').replace('\r', '\n')
    for a, b in ASCII.items():
        s = s.replace(a, b)
    open(sys.argv[2], 'w', encoding='utf-8').write(s)
