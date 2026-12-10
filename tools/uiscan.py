# -*- coding: utf-8 -*-
"""在 ain 全段 + 所有 .afa + exe 里搜 UI 文本(出击/出撃/利克/基爾蒂/リック).
.afa 是 AliceSoft 归档: 探测其内部结构(是否明文/压缩)."""
import io
import os
import struct
import zlib

RUN = r'<PROJECT_ROOT>\run'
exts = {}
for name, enc in [('出撃', 'cp932'), ('出击', 'cp932'), ('利克', 'cp932'), ('基爾蒂', 'cp932'),
                  ('基尔蒂', 'cp932'), ('リック', 'cp932'), ('撃', 'cp932')]:
    try:
        exts[name] = name.encode(enc)
    except Exception as e:
        exts[name] = None

rep = io.open(r'<PROJECT_ROOT>\work\dbg_uiscan.txt', 'w', encoding='utf-8')
rep.write('targets: %s\n' % {k: (v.hex() if v else None) for k, v in exts.items()})

# 1) ain 全段(排除 MSG1)
raw = open(os.path.join(RUN, 'Rance9.ain'), 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    p += ln
msg1_start, msg1_end = i, p
rep.write('\n=== ain (全段, 排除MSG1) ===\n')
for name, pat in exts.items():
    if not pat:
        continue
    poss = []
    s = 0
    while True:
        j = body.find(pat, s)
        if j < 0:
            break
        if not (msg1_start <= j < msg1_end):
            poss.append(j)
        s = j + 1
    rep.write('%-8s MSG1外出现=%d %s\n' % (name, len(poss), poss[:5]))

# 2) 所有文件
rep.write('\n=== 所有 run/ 文件 ===\n')
for f in sorted(os.listdir(RUN)):
    fp = os.path.join(RUN, f)
    if not os.path.isfile(fp):
        continue
    data = open(fp, 'rb').read()
    hits = {name: data.count(pat) for name, pat in exts.items() if pat and data.count(pat)}
    rep.write('%-24s %10d bytes  hits=%s\n' % (f, len(data), hits))

# 3) 游戏目录文件
GAME = r'<GAME_DIR>'
rep.write('\n=== 游戏目录文件 ===\n')
for f in sorted(os.listdir(GAME)):
    fp = os.path.join(GAME, f)
    if not os.path.isfile(fp):
        continue
    data = open(fp, 'rb').read()
    hits = {name: data.count(pat) for name, pat in exts.items() if pat and data.count(pat)}
    rep.write('%-24s %10d bytes  hits=%s\n' % (f, len(data), hits))

# 4) afa 头结构
rep.write('\n=== .afa 头 32 字节 ===\n')
for f in sorted(os.listdir(RUN)):
    if f.lower().endswith('.afa'):
        data = open(os.path.join(RUN, f), 'rb').read(64)
        rep.write('%-24s %s\n' % (f, data[:48].hex()))
rep.close()
print('ok', flush=True)
