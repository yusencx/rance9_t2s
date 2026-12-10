# -*- coding: utf-8 -*-
"""在 R10 官方串里搜 阿尔卡涅兹/卡奥斯/卡绯/卡尔/卡斯塔/卡丽特/卡瓦 等."""
import io, re

WORK = r'<PROJECT_ROOT>\work'
lines = io.open(WORK + r'\r10_strings.txt', encoding='utf-8', errors='replace').read().splitlines()
rep = io.open(WORK + r'\dbg_r10_kb.txt', 'w', encoding='utf-8')
for kw in ['卡涅', '喀涅', '卡内', '卡奥斯', '喀奥斯', '卡菲', '卡绯', '喀菲', '卡尔', '喀尔',
           '卡斯塔', '喀斯塔', '卡丽', '喀丽', '卡瓦', '喀瓦', '阿露卡', '阿尔卡', '卡秋莎',
           '葩', '卡奥斯', '卡欧斯']:
    ls = [x for x in lines if kw in x]
    rep.write('[%s] %d\n' % (kw, len(ls)))
    for x in ls[:6]:
        rep.write('    %s\n' % x[:80])
rep.close()
print('ok')
