# -*- coding: utf-8 -*-
"""Marker4: DESTROY the original 爾 streams (overwrite with FF at same file pos).

If the engine reads glyph from anywhere in THIS file, destroying the canonical
bytes must change the screen. Positions (verified on ORIG):
- direct entry207050 payload @0x740000 (61x640B chunks, chained)
- indirect run rec[0] stream @0x6BA371E (53B) and rec[128] @0x6BA519E (53B)
Plan: copy ORIG -> run/, then in run/ file overwrite those exact ranges with 0xFF
(same lengths, no offset change, no size change). If screen STILL unchanged, the
engine is NOT reading run/Rance9Font.fnl at all (different path/file).
"""
import shutil
import zlib

SRC = '<GAME_DIR>/Rance9Font.fnl'
RUN = '<PROJECT_ROOT>/run/Rance9Font.fnl'
shutil.copyfile(SRC, RUN)
print('fresh copy from ORIG')

f = open(RUN, 'r+b')
# 1. direct payload: parse chain from 0x740000, overwrite each stream's COMPRESSED bytes
off = 0x740000
f.seek(off)
buf = f.read(12000)
rest = buf
pos = off
n = 0
while rest.startswith(b'\x78\xda'):
    o = zlib.decompressobj()
    o.decompress(rest)
    used = len(rest) - len(o.unused_data)
    f.seek(pos)
    f.write(bytes([0xFF]) * used)
    pos += used
    rest = rest[used:]
    n += 1
print('direct streams destroyed:', n)

# 2. indirect streams at fixed handles (53B each per earlier measurement)
for h in (0x6BA371E, 0x6BA519E):
    f.seek(h)
    f.write(bytes([0xFF]) * 53)
    print(f'indirect stream destroyed at {h:#x}')
f.close()
print('MARKER4 WRITTEN (in-place destroy, size unchanged)')
