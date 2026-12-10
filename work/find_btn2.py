# -*- coding: utf-8 -*-
"""在 .ain/.ex 里全容器搜 '行動' 系列字节 (cp932 原样 与 ain 变换后两种形态)。"""
import io, json, struct, zlib, sys
R = r'<PROJECT_ROOT>'

pats = {}
for s in ['行動結束', '行動終了', '行動', '終了', '結束', '作戦終了', 'ターン終了']:
    pats[s] = s.encode('cp932')

def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))

for name in [r'\release\Rance9.ain', r'\release\Rance9.ex']:
    raw = open(R + name, 'rb').read()
    print('=== %s  (%d B) ===' % (name, len(raw)))
    for s, pat in pats.items():
        n1 = raw.count(pat)
        # ain 变换后: 位置相关, 只能按块试; 这里用滑窗暴力找
        print('  %-10s cp932原样=%d' % (s, n1))
    # .ex 是明文?
    if name.endswith('.ex'):
        for s, pat in pats.items():
            if raw.count(pat):
                i = raw.find(pat)
                print('   EX 命中 %s @0x%X ctx=%r' % (s, i, raw[max(0,i-40):i+40]))
