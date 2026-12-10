# -*- coding: utf-8 -*-
"""全 ain body 搜索: 夏普 / 喀拉之村 / 利萨(KINGDOM) / カラの村 等, 报段位置."""
import io
import struct
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
secs = []
for tag in [b'VERS', b'KEYC', b'CODE', b'FUNC', b'STRT', b'MSG1', b'MAIN', b'NAME']:
    secs.append((tag.decode(), body.find(tag)))
secs.sort(key=lambda x: x[1])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_bodys.txt', 'w', encoding='utf-8')


def sec_of(off):
    name = '?'
    for t, o in secs:
        if o <= off:
            name = t
    return name


for tg in ['夏普', '喀拉之村', '喀拉', '利萨王国', '利薩斯王国', '基露蒂', 'カラの村', 'キルディ', 'リザース', 'リーザス']:
    try:
        pat = tg.encode('cp932')
    except Exception:
        rep.write('=== %r : 无cp932码 ===\n' % tg)
        continue
    poss = []
    s = 0
    while True:
        j = body.find(pat, s)
        if j < 0:
            break
        poss.append(j)
        s = j + 1
    rep.write('=== %r : %d 处 ===\n' % (tg, len(poss)))
    for j in poss[:6]:
        seg = body[max(0, j - 30):j + 40]
        rep.write('  @%d [%s] %r\n' % (j, sec_of(j), seg.decode('cp932', errors='replace')))
rep.close()
print('ok', flush=True)
