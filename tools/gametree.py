# -*- coding: utf-8 -*-
"""游戏目录结构 + 全文件原始字节搜索(喀拉/夏普/基爾蒂)."""
import io
import os

GAME = r'<GAME_DIR>'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_gametree.txt', 'w', encoding='utf-8')
rep.write('=== 目录结构(2层) ===\n')
for root, dirs, files in os.walk(GAME):
    depth = root[len(GAME):].count(os.sep)
    if depth > 2:
        dirs[:] = []
        continue
    rep.write('[DIR] %s  (%d files)\n' % (root[len(GAME):] or '\\', len(files)))
    if depth <= 1:
        for f in sorted(files)[:40]:
            p = os.path.join(root, f)
            try:
                sz = os.path.getsize(p)
            except Exception:
                sz = -1
            rep.write('      %-40s %d\n' % (f, sz))

# 全文件搜索
rep.write('\n=== 原始搜索 ===\n')
for tg in ['喀拉', '夏普', '基爾蒂']:
    try:
        pat = tg.encode('cp932')
    except Exception:
        rep.write('%r 无cp932\n' % tg)
        continue
    rep.write('-- %r --\n' % tg)
    for root, dirs, files in os.walk(GAME):
        for f in files:
            p = os.path.join(root, f)
            try:
                data = open(p, 'rb').read()
            except Exception:
                continue
            c = data.count(pat)
            if c:
                rep.write('   %s : %d\n' % (p[len(GAME):], c))
rep.close()
print('ok', flush=True)
