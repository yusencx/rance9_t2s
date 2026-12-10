# -*- coding: utf-8 -*-
"""ex_name_scan.py —— 用 ain 的人名规则(dict_expand2)去扫 .ex, 列出所有"应改而未改"的串."""
import io, json, zlib

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_exnamescan.txt', 'w', encoding='utf-8')

d = json.load(io.open(W + r'\dict_expand2.json', encoding='utf-8'))
rep.write('type=%s keys=%s\n' % (type(d).__name__, list(d) if isinstance(d, dict) else ''))
rep.write('json 预览:\n%s\n\n' % json.dumps(d, ensure_ascii=False)[:1500])

# rules 是 [源, 目标, 说明, 假繁形] 4 元组; locks 是 [源, 目标] 2 元组
raw_rules = d.get('rules', [])
raw_locks = d.get('locks', [])
PAIRS_R = []
for x in raw_rules:
    if isinstance(x, (list, tuple)) and len(x) >= 4:
        PAIRS_R.append((x[3], x[1]))          # 用"假繁形"去搜
    elif isinstance(x, (list, tuple)) and len(x) == 2:
        PAIRS_R.append((x[0], x[1]))
for x in raw_locks:
    if isinstance(x, (list, tuple)) and len(x) == 2:
        PAIRS_R.append((x[0], x[1]))
rep.write('取出对照 %d 条\n\n' % len(PAIRS_R))


def has_cjk(s):
    return any(0x4E00 <= ord(c) <= 0x9FFF for c in s)


ex = open(W + r'\Rance9.ex.dec', 'rb').read()

# 把 ex 拆成 NUL 串 (带偏移)
strs = []
q = 0
n = len(ex)
while q < n:
    e = ex.find(b'\x00', q)
    if e < 0:
        e = n
    if e > q:
        try:
            strs.append((q, ex[q:e].decode('cp932')))
        except Exception:
            pass
    q = e + 1

rep.write('ex 串数=%d\n\n=== .ex 中命中"规则源侧"的串 ===\n' % len(strs))
hit = {}
for off, s in strs:
    for src, dst in PAIRS_R:
        if len(src) >= 2 and has_cjk(src) and src in s:
            hit.setdefault(src, (dst, []))[1].append((off, s))
for src in sorted(hit, key=lambda x: -len(hit[x][1])):
    dst, lst = hit[src]
    rep.write('\n[%s -> %s]  %d 串\n' % (src, dst, len(lst)))
    for off, s in lst[:6]:
        rep.write('   @0x%X  %s\n' % (off, s[:90]))

rep.write('\n\n=== rules 中所有源侧含 CJK 且长度>=2 的条目 ===\n')
cnt = 0
for src, dst in sorted(PAIRS_R):
    if len(src) >= 2 and has_cjk(src):
        rep.write('%s -> %s\n' % (src, dst))
        cnt += 1
rep.write('(共 %d 条)\n' % cnt)
rep.close()
print('done  hit_src=%d rules=%d' % (len(hit), len(PAIRS_R)))
