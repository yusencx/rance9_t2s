# -*- coding: utf-8 -*-
"""FINAL builder: rebuild fnl with repainted glyphs.

Design (all verified):
- Table 10B/entry @0x26, n=683634. Entry: u32 off, u16 sjis, u16 z, u16 aux.
- DIRECT (off>=0x68509C): payload = [prefix?] + chained zlib (declen 320/640).
- INDIRECT (off<0x68509C): off -> run start; run = K records of
  (u16 0x35, u16 0, u16 0x48, u32 handle); run ends at record failing pattern.
  Each handle -> exactly 53B? No: used=53 for あ streams (compressed len 53?).
  Actually used=53 means stream consumed 53B = handle spacing. So each handle's
  stream is contained in 53B. declen 1344 each, all identical per run?
  あ run: 343 recs, 342 identical + 1 empty. So run = 343 size-variants of same
  glyph?? 343 sizes?! More likely: run covers a CONTIGUOUS code range's SAME-size
  glyphs... no, handles all decode to same あ bitmap.

  Hmm wait: maybe run belongs to MULTIPLE entries (shared run): entries 238156-60
  all off=0x3F0000 with different codes (9f11,9f8c,a082,...). So run at 0x3F0000
  serves MANY entries; engine indexes run by... entry order? aux c (ee/db/9a...)?
  あ aux c=0xee=238. Run len 343 > 238. Maybe engine picks rec[aux_c]? Plausible:
  rec index = entry.aux_c (0xee=238 < 343 ✓).

  For REBUILD, simplest correct: for each used code, replace the CONTENT of its
  run's rec[aux_c] stream (53B slot, same compressed len? our zlib len differs!)
  53B fixed slots: our compressed glyph must fit 53B. SimHei 1-bit 1344B
  compresses to ~50-120B. Might exceed 53. Alternative: append new streams at end
  and rewrite handles (u32, any value). Run records keep positions, handles
  updated. Table entry offs unchanged (run stays in place, same count).
  New data appended at EOF; update header filesize u32.

- DIRECT entries: append new payload (prefix + our chunks), update entry off.
  Chunk declens: copy representative pattern of that entry (same count+declens).

Cells: {320:(32,80), 640:(64,80), 1344:(96,112)}, stride=W//8, 1-bit MSB.
Render: SimHei; fit ink height to original; same bbox origin; threshold.

Mapping: fake-trad -> simp via OpenCC t2s (char-level, collisions harmless).
Corpus: ain tokens + fixed strings. Only repaint codes in corpus (used codes);
others untouched (byte-identical rebuild for safety? No - rebuild only appends;
unmodified entries keep old offs. File grows slightly. Fine.)

v0 target: full used-code repaint (~3.7k codes) + ship.
"""
import mmap
import struct
import zlib

FNL = '<GAME_DIR>/Rance9Font.fnl'
FIRST_DATA = 0x68509C
CELLS = {320: (32, 80), 640: (64, 80), 1344: (96, 112)}


def load():
    f = open(FNL, 'rb')
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    n = (FIRST_DATA - 0x26) // 10
    return mm, bytearray(mm[0x26:FIRST_DATA]), n


def run_records(mm, off):
    recs = []
    p = off
    while len(recs) < 2000:
        a, b, c = struct.unpack_from('<HHH', mm, p)
        hh = struct.unpack_from('<I', mm, p + 6)[0]
        if a != 0x35 or b != 0 or c != 0x48:
            break
        recs.append(hh)
        p += 10
    return recs, p


def stream_at(mm, h, maxlen=4000):
    o = zlib.decompressobj()
    out = o.decompress(mm[h:h + maxlen])
    used = (h + maxlen - 0) - len(o.unused_data) - h
    used = maxlen - len(o.unused_data)
    return bytes(out), used


if __name__ == '__main__':
    mm, table, n = load()
    # verify aux_c indexing: 爾 indirect entry aux: off=0x3F0000? check its run
    want = 0xA28E
    for k in range(n):
        if struct.unpack_from('<H', table, k * 10 + 4)[0] == want:
            off, code, z, aux = struct.unpack_from('<IHHH', table, k * 10)
            print(f'entry{k} off={off:#x} aux={aux:#x}')
            if off < FIRST_DATA:
                recs, end = run_records(mm, off)
                print(f'  run len={len(recs)} aux_c={aux} handle[aux_c]={hex(recs[aux]) if aux < len(recs) else "OOB"}')
