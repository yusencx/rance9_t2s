# -*- coding: utf-8 -*-
"""在 ain 全 body 搜一批繁体/日文原形, 定位知识页文本所在段."""
import io
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
secs = []
for tag in [b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME']:
    secs.append((tag.decode(), body.find(tag)))
secs.sort(key=lambda x: x[1])


def sec_of(off):
    n = '?'
    for t, o in secs:
        if o <= off:
            n = t
    return n


pats = ['親衛隊', '小隊長', '王國', '王国', '野心', '充滿', '目標', '最強', '劍士', '剣士',
        '喀拉之村', '喀拉', '基爾蒂', '夏普', '利薩斯', '莉亞', '巴頓', '漢蒂', '對罷', '罷',
        '哩', '卡', '喀']
rep = io.open(r'<PROJECT_ROOT>\work\dbg_batch.txt', 'w', encoding='utf-8')
for p in pats:
    try:
        b = p.encode('cp932')
    except Exception:
        rep.write('%r : 无cp932码\n' % p)
        continue
    pos = []
    s = 0
    while True:
        j = body.find(b, s)
        if j < 0:
            break
        pos.append(j)
        s = j + 1
    secs_hit = {}
    for j in pos:
        secs_hit[sec_of(j)] = secs_hit.get(sec_of(j), 0) + 1
    rep.write('%r : %d 处  %s\n' % (p, len(pos), secs_hit))
    for j in pos[:3]:
        seg = body[max(0, j - 24):j + 32]
        rep.write('    @%d [%s] %r\n' % (j, sec_of(j), seg.decode('cp932', errors='replace')))
rep.close()
print('ok', flush=True)
