# -*- coding: utf-8 -*-
"""诊断: (1) '汉蒂・卡拉'里的分隔符码是多少, 其槽是否被画/'熊猫方块';
(2) 修复: 无字形槽(has_glyph False)不该留空, 应回退用原字形或画替代."""
import io, json, mmap, struct, sys, zlib, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
ORIG = '<GAME_DIR>/Rance9Font.fnl'
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
osize = os.path.getsize(ORIG)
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
rep = io.open(r'<PROJECT_ROOT>\work\dbg_dot.txt', 'w', encoding='utf-8')
# 所有中点类候选
for ch in ['・', '·', '･', '•', '‧']:
    try:
        b = ch.encode('cp932')
    except Exception:
        rep.write('%s NO-CP932\n' % ch)
        continue
    if len(b) != 2:
        rep.write('%s single-byte %02X\n' % (ch, b[0]))
        continue
    code = (b[0] << 8) | b[1]
    idx = fnl_char_to_index(code)
    face = faces[0]
    w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
    painted = dp >= osize
    rep.write('%s code=%04X idx=%d w=%d painted=%s dc=%d\n' % (ch, code, idx, w, painted, dc))
rep.close()
print('ok', flush=True)
