# -*- coding: utf-8 -*-
"""Apply / rollback the simplified-Chinese fnl patch (game dir untouched by default).

apply:   copy patch/fixed/Rance9Font.fnl -> run/Rance9Font.fnl (test copy first).
         Use --game to target the real game dir (only after run/ verified).
rollback: restore run/ (or game) fnl from patch/original/Rance9Font.fnl.
verify:   sha256 + header filesize check before/after.
"""
import argparse
import hashlib
import shutil
import struct
import sys

PROJ = '<PROJECT_ROOT>'
FIXED = PROJ + '/patch/fixed/Rance9Font.fnl'
ORIG = PROJ + '/patch/original/Rance9Font.fnl'
RUN = PROJ + '/run/Rance9Font.fnl'
GAME = '<GAME_DIR>/Rance9Font.fnl'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def check(p):
    d = open(p, 'rb').read(12)
    assert d[:4] == b'FNA\0', p
    import os
    size = struct.unpack_from('<I', d, 8)[0]
    assert size == os.path.getsize(p), (p, size, os.path.getsize(p))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=['apply', 'rollback', 'verify'])
    ap.add_argument('--game', action='store_true')
    a = ap.parse_args()
    dst = GAME if a.game else RUN
    if a.action == 'apply':
        check(FIXED)
        shutil.copyfile(FIXED, dst)
        check(dst)
        print(f'applied -> {dst} sha={sha(dst)[:16]}')
    elif a.action == 'rollback':
        shutil.copyfile(ORIG, dst)
        check(dst)
        print(f'rolled back -> {dst} sha={sha(dst)[:16]}')
    else:
        for p in (ORIG, FIXED, RUN):
            try:
                check(p)
                print(f'OK {p} sha={sha(p)[:16]}')
            except Exception as e:
                print(f'BAD {p}: {e}')


if __name__ == '__main__':
    sys.exit(main())
