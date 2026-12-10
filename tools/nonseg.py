# -*- coding: utf-8 -*-
"""排查 MSG1 之外的文本: 在各段(CODE/FUNC/STRT/MSG1/MAIN/NAME/尾部)里搜
撃 / 利克 / 基爾蒂 / 里 / 击 等, 并 dump 各段可读串区间."""
import io
import json
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
o = open(r'<PROJECT_ROOT>\patch\original\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
obody = zlib.decompress(o[16:])
n = len(body)

rep = io.open(r'<PROJECT_ROOT>\work\dbg_nonseg.txt', 'w', encoding='utf-8')
rep.write('body len cur=%d orig=%d\n' % (n, len(obody)))

# 段边界
secs = []
for tag in [b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME']:
    secs.append((tag.decode(), body.find(tag)))
secs.sort(key=lambda x: x[1])
rep.write('sections: %s\n' % secs)

# MSG1 数据范围
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    p += ln
msg1_start = i
msg1_end = p
rep.write('MSG1 data range = [%d, %d)\n' % (msg1_start, msg1_end))
rep.write('after MSG1 (to MAIN) hex=%s\n' % body[msg1_end:body.find(b'MAIN')].hex())

# 目标串
targets = {
    '撃': [b'\x8c\x82', '撃'],
    '利克': [b'\x97\x98\x8d\x4c', '利克'],
    '基爾蒂': [b'\x8a\xee\x8e\xa2\x92\x63', '基爾蒂'],
}
for name, (pat, label) in targets.items():
    rep.write('\n=== %s (%s) ===\n' % (name, pat.hex()))
    for tag, off in secs:
        j = body.find(pat, off)
        rep.write('  段%s(@%d): first=%s\n' % (tag, off, j))
    # 全 body 所有出现位置(排除 MSG1 区间)
    poss = []
    start = 0
    while True:
        j = body.find(pat, start)
        if j < 0:
            break
        poss.append(j)
        start = j + 1
    inside = [x for x in poss if msg1_start <= x < msg1_end]
    outside = [x for x in poss if not (msg1_start <= x < msg1_end)]
    rep.write('  共%d处: MSG1内%d, MSG1外%d\n' % (len(poss), len(inside), len(outside)))
    for x in outside[:8]:
        # 解码上下文
        try:
            seg = body[max(0, x - 20):x + 20].decode('cp932', errors='replace')
        except Exception:
            seg = '?'
        rep.write('    @%d ctx=%r\n' % (x, seg))
rep.close()
print('ok', flush=True)
