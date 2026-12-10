# -*- coding: utf-8 -*-
"""标题/旁白字从哪来: '其中某个平凡的民宅内' 在ain里吗? 还是CG图/系统串?"""
import io, struct, zlib
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
rep = io.open(r'<PROJECT_ROOT>\work\dbg_title.txt', 'w', encoding='utf-8')
n = 0
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 200:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    if '其中某个平凡' in t or '好的' in t and '完成了' in t or '开始游戏' in t:
        rep.write('[%d] %s\n' % (idx, t))
        n += 1
rep.write('hits=%d\n' % n)
# 全文搜'平凡'看ain解压体里有没有(可能在CODE/STRT段,不在MSG1)
rep.write('plain-where=%d\n' % body.find('平凡'.encode('cp932')))
rep.close()
print('hits=%d' % n, flush=True)
