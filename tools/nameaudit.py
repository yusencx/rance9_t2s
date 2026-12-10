# -*- coding: utf-8 -*-
"""人名终检: 部署文本里出现的所有专名 vs dict_expand2(rules+locks) vs R10官方串.
输出 work/dbg_nameaudit.txt"""
import io, json, struct, zlib, sys, re
from collections import Counter
inv = {}
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
TEXTS = []
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    TEXTS.append(''.join(inv.get(c, c) for c in t))
ALL = '\n'.join(TEXTS)

d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_nameaudit.txt', 'w', encoding='utf-8')

# 1) rules 的官方简体形 是否都出现在文本里(应出现)
rep.write('=== rules (需替换) 目标形在文本中的出现次数 ===\n')
for s, o, note, fake in d['rules']:
    rep.write('%-12s -> %-12s  出现=%d   [%s]\n' % (s, o, ALL.count(o), note))

# 2) rules 的"错误形"(源) 是否还残留
rep.write('\n=== rules 源形(应已消除) 残留 ===\n')
for s, o, note, fake in d['rules']:
    src = fake if fake else s
    n = ALL.count(src)
    flag = '  <-- 残留!' if (n > 0 and src != o) else ''
    rep.write('%-12s (原文%-12s) 残留=%d%s\n' % (s, src, n, flag))

# 3) locks 的锁定形 出现次数
rep.write('\n=== locks (锁定) 出现次数 ===\n')
for s, o, note in d['locks']:
    rep.write('%-14s -> %-14s 出现=%-5d [%s]\n' % (s, o, ALL.count(o), note))
rep.close()
print('ok texts=%d' % len(TEXTS), flush=True)
