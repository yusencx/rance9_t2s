# -*- coding: utf-8 -*-
"""全盘多编码扫描：确认游戏里到底哪份文件写着标题用的那个人名。"""
import os, mmap

GAME = r'<GAME_DIR>'
SAVE = r'<HOME>\Documents\AliceSoft\ランス９'

CANDS = ['基爾蒂', '基露蒂', '基爾蒂・夏普', '基露蒂・夏普', 'チルディ', '夏普']
ENCS = ['cp932', 'gbk', 'utf-16-le', 'utf-8']

pats = []
for c in CANDS:
    for e in ENCS:
        try:
            pats.append((c, e, c.encode(e)))
        except Exception:
            pass
print('可用模式:')
for c, e, p in pats:
    print('  %-14s %-9s %s' % (c, e, p.hex()))
print()

for base in (GAME, SAVE):
    print('#### %s ####' % base)
    for root, dirs, fs in os.walk(base):
        for f in fs:
            p = os.path.join(root, f)
            try:
                sz = os.path.getsize(p)
                if sz < 32 or sz > 2 * 1024 ** 3:
                    continue
                fh = open(p, 'rb')
                mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
            except OSError:
                continue
            hit = []
            for c, e, pat in pats:
                if mm.find(pat) >= 0:
                    hit.append('%s/%s' % (c, e))
            mm.close(); fh.close()
            if hit:
                print('  %-52s %s' % (os.path.relpath(p, base), hit))
    print()
print('done')
