# -*- coding: utf-8 -*-
"""Marker experiment: patch DIRECT 爾 payload chunks -> solid block, save to run/.

run/Rance9Font.fnl is a full copy (safe to modify; original backed in patch/original).
Patch: entry207050 off=0x740000, 16 chained zlib chunks (declen 640 each).
Replace each chunk's bitmap with solid-filled 1s (same declen), recompress,
splice into file copy. Update NOTHING else (same lengths? compressed lens differ
-> MUST rebuild offsets? No: entry off points to payload start; following payloads
are found via OTHER entries' offs, not adjacency! Chained chunks parse sequentially
from entry off. So changing compressed lens only affects THIS entry's payload.
Other entries unaffected. File size changes: allowed? Engine uses offs from table;
EOF appends fine. But IN-PLACE growth overwrites next payload!

Solution for marker: write new payload at EOF, update entry207050.off -> EOF pos,
update header filesize u32. Minimal, safe.
"""
import mmap
import shutil
import struct
import zlib

SRC = '<GAME_DIR>/Rance9Font.fnl'
DST = '<PROJECT_ROOT>/run/Rance9Font.fnl'
FIRST_DATA = 0x68509C

shutil.copyfile(SRC, DST)
print('copied to run/')

f = open(DST, 'r+b')
mm = mmap.mmap(f.fileno(), 0)
n = (FIRST_DATA - 0x26) // 10

# read direct payload chunks of entry207050
off = 0x740000
rest = bytes(mm[off:off + 8000])
chunks = []
while rest.startswith(b'\x78\xda'):
    o = zlib.decompressobj()
    out = bytes(o.decompress(rest))
    chunks.append(out)
    rest = bytes(o.unused_data)
print('chunks:', len(chunks), sorted(set(len(c) for c in chunks)))

# build marker payload: solid 1s same declens
new_payload = b''
for c in chunks:
    solid = bytes([0xFF]) * len(c)
    new_payload += zlib.compress(solid, 9)
print('new payload len:', len(new_payload))

# append at EOF, update entry off + header filesize
eof = len(mm)
new_off = eof
mm.resize(eof + len(new_payload))
mm[new_off:new_off + len(new_payload)] = new_payload
struct.pack_into('<I', mm, 0x26 + 207050 * 10, new_off)
struct.pack_into('<I', mm, 8, eof + len(new_payload))
mm.flush()
print(f'entry207050.off -> {new_off:#x}, filesize -> {eof + len(new_payload)}')
mm.close()
f.close()
print('MARKER WRITTEN to run/Rance9Font.fnl')
