# -*- coding: utf-8 -*-
"""提取 チルディ.qnt 并 dump 可读文本, 定位知识页文本."""
import io, os, struct, zlib

GAME = r'<GAME_DIR>'
WORK = r'<PROJECT_ROOT>\work'
rep = io.open(WORK + r'\dbg_qnt3.txt', 'w', encoding='utf-8')

# 从 AFA 提取: 复用 allafa 逻辑, 直接扫描 afa 文件表
def parse_afa(path):
    b = open(path, 'rb').read()
    pos = 0
    out = {}
    # 头: 'AFAH' version u32, then table size + count? 用顺序解析
    # 先试: 0..4 magic AFAH, 4..8 ver, 8..12 ?
    magic = b[:4]
    rep.write('  magic=%r\n' % magic)
    return b


def find_qnt(path, needles):
    b = open(path, 'rb').read()
    res = []
    for nd in needles:
        try:
            pat = nd.encode('cp932')
        except Exception:
            continue
        st = 0
        while True:
            k = b.find(pat, st)
            if k < 0:
                break
            res.append((nd, k))
            st = k + 1
    return b, res


for fn in ['Rance9CG.afa', 'Rance9CGEx.afa']:
    p = os.path.join(GAME, fn)
    if not os.path.exists(p):
        continue
    rep.write('=== %s ===\n' % fn)
    b, res = find_qnt(p, ['チルディ', '夏普', '喀拉', '利萨', '基爾蒂', '基露蒂'])
    for nd, k in res:
        rep.write('  %s @%d\n' % (nd, k))
    rep.write('\n')

# 直接读之前提取的 mame.flat
mf = WORK + r'\mame.flat'
if os.path.exists(mf):
    b = open(mf, 'rb').read()
    rep.write('=== mame.flat size=%d head=%r ===\n' % (len(b), b[:16]))
    for nd in ['チルディ', '夏普', '喀拉', '利萨', '基爾蒂']:
        try:
            pat = nd.encode('cp932')
        except Exception:
            continue
        k = b.find(pat)
        if k >= 0:
            rep.write('  命中 %s @%d\n' % (nd, k))
rep.close()
print('ok')
