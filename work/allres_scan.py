# -*- coding: utf-8 -*-
"""全资源字节扫描：找「基爾蒂・夏普」「基爾蒂」「夏普」的 CP932 字节序列，
用于判定豆知識标题人名到底来自哪个容器（还是被烤进图片）。"""
import os, mmap

G = r'<GAME_ROOT>\GAL\Rance09_Chs'.replace(r'\Rance09_Chs', r'\SEEACG Rance09_Chs')
PATTERNS = {
    '基爾蒂・夏普': '基爾蒂・夏普'.encode('cp932'),
    '基露蒂・夏普': '基露蒂・夏普'.encode('cp932'),
    '基爾蒂': '基爾蒂'.encode('cp932'),
    '夏普': '夏普'.encode('cp932'),
    '知識的情報': '知識的情報'.encode('cp932'),
}
print('patterns:', {k: v.hex() for k, v in PATTERNS.items()})

files = []
for root, dirs, fs in os.walk(G):
    for f in fs:
        p = os.path.join(root, f)
        try:
            sz = os.path.getsize(p)
        except OSError:
            continue
        if sz > 1024:
            files.append((p, sz))
files.sort(key=lambda x: -x[1])
print('files=%d total=%.1f MB' % (len(files), sum(s for _, s in files) / 1048576))

for p, sz in files:
    rel = os.path.relpath(p, G)
    counts = {}
    with open(p, 'rb') as fh:
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        for name, pat in PATTERNS.items():
            n = 0
            i = mm.find(pat)
            first = i
            while i >= 0:
                n += 1
                i = mm.find(pat, i + 1)
            if n:
                counts[name] = (n, first)
        mm.close()
    if counts:
        print('  %-28s %10d B  %s' % (rel, sz, counts))
print('done')
