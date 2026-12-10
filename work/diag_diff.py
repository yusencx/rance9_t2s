# -*- coding: utf-8 -*-
"""diag_diff.py —— 对比 原始.ex明文 vs 候选新文件明文, 列出每一处差异及其上下文."""
import io, struct, zlib, json

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_diagdiff.txt', 'w', encoding='utf-8')


def make_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = (i & 0x55) + ((i >> 1) & 0x55)
        tmp = (tmp & 0x33) + ((tmp >> 2) & 0x33)
        tmp = (tmp & 0x0F) + ((tmp >> 4) & 0x0F)
        if (tmp & 1) == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


tab = make_table()


def dec(path):
    d = open(path, 'rb').read()
    cs = struct.unpack_from('<I', d, 24)[0]
    return zlib.decompress(bytes(tab[b] for b in d[32:32 + cs]))


orig = dec(PROJ + r'\patch\original\Rance9.ex')
cur = dec(W + r'\Rance9.ex.new')
cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))
rep.write('orig=%d cur=%d\n' % (len(orig), len(cur)))

diffs = [k for k in range(min(len(orig), len(cur))) if orig[k] != cur[k]]
rep.write('差异字节 %d 个\n\n' % len(diffs))

# 聚合成段
segs = []
if diffs:
    st = diffs[0]; pv = diffs[0]
    for k in diffs[1:]:
        if k - pv > 6:
            segs.append((st, pv)); st = k
        pv = k
    segs.append((st, pv))
rep.write('差异段 %d 个\n\n' % len(segs))

for a, b in segs:
    lo = max(0, a - 24); hi = min(len(orig), b + 25)
    o = orig[lo:hi]; c = cur[lo:hi]
    try:
        os_ = ''.join(cmap.get(ch, ch) for ch in o.decode('cp932'))
    except Exception:
        os_ = repr(o)
    try:
        cs_ = ''.join(cmap.get(ch, ch) for ch in c.decode('cp932'))
    except Exception:
        cs_ = repr(c)
    rep.write('@0x%X..0x%X (%d B)\n' % (a, b, b - a + 1))
    rep.write('  orig: %s\n' % os_)
    rep.write('  cur : %s\n' % cs_)
    rep.write('  ob  : %s\n' % ' '.join('%02X' % x for x in o))
    rep.write('  cb  : %s\n\n' % ' '.join('%02X' % x for x in c))
rep.close()
print('diffbytes=%d segs=%d' % (len(diffs), len(segs)))
