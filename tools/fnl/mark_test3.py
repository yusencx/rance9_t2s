# -*- coding: utf-8 -*-
"""Marker3b: patch rec[0] of run 0x3F0000 (all-sharers model test).

8848 entries share this run; if engine uses rec[0] for all of them regardless of
code, the screen should show MANY blocks. If nothing changes, run isn't the
dialogue path either -> dialogue glyphs come from DIRECT entries, and marker1's
failure needs another explanation (wrong entry? size variant? cache?).

Also fix mark_test2's confusion (it patched rec[128] of the 最新 run/ file which
already has marker1 - fine, both markers coexist).

Run rec[0] handle @0x3F0000+6. Replace with solid 1344B stream at EOF.
"""
import mmap
import struct
import zlib

RUN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
f = open(RUN, 'r+b')
mm = mmap.mmap(f.fileno(), 0)
h0 = struct.unpack_from('<I', mm, 0x3F0000 + 6)[0]
print(f'rec[0].handle={h0:#x} (expect 0x6ba371e)')
o = zlib.decompressobj()
orig = bytes(mm[h0:h0 + 2000])
out = bytes(o.decompress(orig))
used = len(orig) - len(o.unused_data)
print(f'used={used} declen={len(out)} nonzero={sum(1 for x in out if x)}')

solid = zlib.compress(bytes([0xFF]) * len(out), 9)
eof = len(mm)
mm.resize(eof + len(solid))
mm[eof:eof + len(solid)] = solid
struct.pack_into('<I', mm, 0x3F0000 + 6, eof)
struct.pack_into('<I', mm, 8, eof + len(solid))
mm.flush()
chk = struct.unpack_from('<I', mm, 0x3F0000 + 6)[0]
print(f'rec[0].handle -> {chk:#x}')
mm.close()
f.close()
print('MARKER3 WRITTEN (rec[0] solid)')
