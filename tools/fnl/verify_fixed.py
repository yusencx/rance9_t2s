# -*- coding: utf-8 -*-
"""Verify patched fnl (read-only): re-parse + spot-render grid (11eyes verify style)."""
import mmap
import random
import struct
import sys
import zlib

sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

from PIL import Image

P = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
fh = open(P, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
assert mm[:4] == b'FNA\0'
fsize = struct.unpack_from('<I', mm, 8)[0]
print('header size:', hex(fsize), 'actual:', hex(len(mm)), 'match:', fsize == len(mm))

pos = 16
nf = struct.unpack_from('<i', mm, pos)[0]
pos += 4
faces = []
for _ in range(nf):
    nff = struct.unpack_from('<i', mm, pos)[0]
    pos += 4
    for _ in range(nff):
        h, uk, ng = struct.unpack_from('<iii', mm, pos)
        pos += 12
        faces.append((h, pos, ng))
        pos += ng * 10
print('faces:', len(faces))

# sample 40 used codes on face0: decompress + check nonzero + save grid
import json
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
import opencc
cc = opencc.OpenCC('t2s')
random.seed(7)
sample = random.sample(used, 40)
H, TAB = faces[0][0], faces[0][1]
N = faces[0][2]
tiles = []
bad = 0
for ch in sample:
    b = ch.encode('cp932')
    idx = fnl_char_to_index((b[0] << 8) | b[1])
    assert idx < N, (ch, idx, N)
    w, dp, dc = struct.unpack_from('<HII', mm, TAB + idx * 10)
    try:
        out = zlib.decompress(bytes(mm[dp:dp + dc]))
    except Exception as e:
        print('DECOMP-FAIL', ascii(ch), e)
        bad += 1
        continue
    stride = (w + 31) // 32 * 4
    assert len(out) == stride * H, (ch, len(out), stride * H)
    if not any(out):
        print('BLANK', ascii(ch))
        bad += 1
    im = Image.new('1', (stride * 8, H))
    px = im.load()
    for r in range(H):
        for ci in range(stride):
            v = out[r * stride + ci]
            for bit in range(8):
                if v & (0x80 >> bit):
                    px[ci * 8 + bit, (H - 1) - r] = 1
    tiles.append((cc.convert(ch), im))
print('bad:', bad, '/', len(sample))
cols, rows = 10, 4
W = max(t.width for _, t in tiles)
grid = Image.new('1', (cols * (W + 4), rows * (H + 4)), 0)
for i, (simp, t) in enumerate(tiles[:40]):
    grid.paste(t, ((i % cols) * (W + 4), (i // cols) * (H + 4)))
grid = grid.resize((grid.width * 2, grid.height * 2), Image.NEAREST)
grid.save(r'<PROJECT_ROOT>\work\verify_grid.png')
print('saved grid; labels:', ''.join(s for s, _ in tiles[:40]))
