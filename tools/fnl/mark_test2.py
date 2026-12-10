# -*- coding: utf-8 -*-
"""Marker2: patch indirect run rec (read-only src + patch run/ copy on top).

Model under test: indirect entry (off=run start, aux) -> engine uses run[aux].
爾 indirect entry242353: off=0x3F0000 aux=0x80=128. Run has 343 recs.
Patch: rec[128].handle -> new solid-block stream appended at EOF.
Blast radius (aux-index model): ALL entries with off==0x3F0000 and aux==0x80
will show blocks. List their chars so user knows what to look for.
Also verifies marker1 (direct entry207050) is still in place.
"""
import mmap
import shutil
import struct
import zlib

SRC = '<GAME_DIR>/Rance9Font.fnl'
RUN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
FIRST_DATA = 0x68509C
ORIG_SIZE = 186700750

# sanity: run copy must already contain marker1
import hashlib
cur = open(RUN, 'rb').read()
print('run size now:', len(cur))

f = open(RUN, 'r+b')
mm = mmap.mmap(f.fileno(), 0)
n = (FIRST_DATA - 0x26) // 10

off1 = struct.unpack_from('<I', mm, 0x26 + 207050 * 10)[0]
print(f'marker1 check: entry207050.off={off1:#x} (expect {ORIG_SIZE:#x})')

# entries sharing run 0x3F0000 with aux==0x80
RUNOFF = 0x3F0000
AUX = 0x80
group = []
for k in range(n):
    off, code, z, aux = struct.unpack_from('<IHHH', mm, k * 10)
    if off == RUNOFF and aux == AUX:
        group.append((k, code))
print(f'entries off=0x3F0000 aux=0x80: {len(group)}')
chars = []
for k, code in group[:40]:
    raw = struct.pack('<H', code)
    try:
        chars.append(raw.decode('cp932'))
    except Exception:
        chars.append('?')
print('sample chars:', ''.join(chars))

# read run recs
recs = []
p = RUNOFF
while True:
    a, b, c = struct.unpack_from('<HHH', mm, p)
    hh = struct.unpack_from('<I', mm, p + 6)[0]
    if a != 0x35 or b != 0 or c != 0x48:
        break
    recs.append(hh)
    p += 10
print('run len:', len(recs))
h = recs[AUX]
o = zlib.decompressobj()
orig_stream = bytes(mm[h:h + 2000])
out = bytes(o.decompress(orig_stream))
used = len(orig_stream) - len(o.unused_data)
print(f'rec[128] handle={h:#x} used={used} declen={len(out)} nonzero={sum(1 for x in out if x)}')

# build solid marker, append at EOF, repoint handle, fix filesize
solid = zlib.compress(bytes([0xFF]) * len(out), 9)
eof = len(mm)
new_off = eof
mm.resize(eof + len(solid))
mm[new_off:new_off + len(solid)] = solid
struct.pack_into('<I', mm, RUNOFF + AUX * 10 + 6, new_off)
struct.pack_into('<I', mm, 8, eof + len(solid))
mm.flush()

# verify
chk = struct.unpack_from('<I', mm, RUNOFF + AUX * 10 + 6)[0]
print(f'rec[128].handle -> {chk:#x} (expect {new_off:#x})')
o2 = zlib.decompressobj()
v = bytes(o2.decompress(mm[chk:chk + len(solid) + 16]))
print('verify declen:', len(v), 'all-FF:', all(x == 0xFF for x in v))
mm.close()
f.close()
print('MARKER2 WRITTEN')
