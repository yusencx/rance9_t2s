# -*- coding: utf-8 -*-
"""查76面标记槽有效性 + ain.new里里克/克里姆处实际字节."""
import json, mmap, struct, sys, zlib
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
markers = json.load(open(r'<PROJECT_ROOT>\work\marker_map.json', encoding='utf-8'))
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
rep = open(r'<PROJECT_ROOT>\work\dbg_faces76.txt', 'w', encoding='utf-8')
for k, code in markers.items():
    idx = fnl_char_to_index(code)
    bad = []
    for fi, f in enumerate(faces):
        if idx >= f['n']:
            bad.append('face%d OOB(n=%d)' % (fi, f['n']))
            continue
        w, dp, dc = struct.unpack_from('<HII', mm, f['table'] + idx * 10)
        if dp == 0 or dc == 0:
            bad.append('face%d EMPTY' % fi)
    rep.write('%s %04X idx=%d %s\n' % (k, code, idx, 'OK-all-76' if not bad else '; '.join(bad)))
rep.close()
print('faces', len(faces), 'done')

# ain.new: 找一处里克, 看字节
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain.new', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
def dec(b):
    return bytes((x - kk - 0x60) & 0xFF for kk, x in enumerate(b))
def enc(b):
    return bytes((x + kk + 0x60) & 0xFF for kk, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
rep2 = open(r'<PROJECT_ROOT>\work\dbg_ainspot.txt', 'w', encoding='utf-8')
shown = 0
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 200:
        continue
    rawb = bytes(body[start:start + ln])
    # 找含标记码8140(里)的条目: enc(8140字节)
    emb = enc(struct.pack('>H', 0x8140))
    if emb in rawb:
        t = dec(rawb).decode('cp932', errors='replace')
        rep2.write('slot len=%d %s\n' % (ln, t))
        shown += 1
        if shown >= 8:
            break
rep2.close()
print('spots', shown)
