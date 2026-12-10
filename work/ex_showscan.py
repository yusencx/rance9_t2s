# -*- coding: utf-8 -*-
"""ex_showscan.py —— 用 char_map_v3 把 .ex 明文转成"玩家实际看到的显示文本",
再扫 dict_expand2 的全部规则+lock,找出"显示文本里仍残留的旧译名" = 必须改文本的那些."""
import io, json

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_showscan.txt', 'w', encoding='utf-8')

cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))   # 字 -> 显示字
plain = open(W + r'\Rance9.ex.dec', 'rb').read()
d = json.load(io.open(W + r'\dict_expand2.json', encoding='utf-8'))

# 构造对照: 简体形(源) -> 目标
PAIRS = []
for x in d.get('rules', []):
    if isinstance(x, list) and len(x) >= 4:
        PAIRS.append((x[0], x[1], x[3]))
    elif isinstance(x, list) and len(x) == 2:
        PAIRS.append((x[0], x[1], x[0]))
for x in d.get('locks', []):
    if isinstance(x, list) and len(x) >= 2:
        PAIRS.append((x[0], x[1], x[0]))
rep.write('对照 %d 条 (rules+locks)\n' % len(PAIRS))

# 拆 .ex 为 NUL 串, 转显示文本
def show_of(seg):
    try:
        s = seg.decode('cp932')
    except Exception:
        return None
    return ''.join(cmap.get(c, c) for c in s)


strs = []
q = 0
n = len(plain)
while q < n:
    e = plain.find(b'\x00', q)
    if e < 0:
        e = n
    if e > q:
        s = show_of(plain[q:e])
        if s:
            strs.append((q, s))
    q = e + 1
rep.write('.ex 串 %d\n\n' % len(strs))

rep.write('=== 显示文本中命中的"源词 (未改)" ===\n')
hit = {}
for off, s in strs:
    for src, dst, srcf in PAIRS:
        if len(src) >= 2 and src in s:
            hit.setdefault((src, dst), []).append((off, s))
for (src, dst), lst in sorted(hit.items(), key=lambda kv: -len(kv[1])):
    rep.write('\n[%s -> %s]  %d 串\n' % (src, dst, len(lst)))
    for off, s in lst[:4]:
        i = s.find(src)
        rep.write('   @0x%X ...%s...\n' % (off, s[max(0, i - 12):i + 18]))
rep.close()
print('done  hit_pairs=%d' % len(hit))
