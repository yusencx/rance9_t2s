# -*- coding: utf-8 -*-
"""contextual_ain.py: 人名/专名整词等长换标记码(照抄11eyes contextual_text.py思路).
标记码: .fnl未用SJIS码(20090空位中取), .ain里人名词的对应字换成标记码(2字节对2字节),
.fnl标记槽画目标简体形. 其他文本不动."""
import io, json, struct, zlib

# 人名整词规则: R9假繁词 -> 官中词 (dict_expand2 rules, 等长)
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
RULES = [(s, o) for s, o, _, _ in d['rules'] if len(s) == len(o)]
print('word rules n=', len(RULES), flush=True)

# 空闲SJIS码(20090)取前N个当标记
import sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
used_idx = set()
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        used_idx.add(fnl_char_to_index((b[0] << 8) | b[1]))
free = []
for c1 in range(0x81, 0xFD):
    for c2 in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
        if c2 == 0x7F:
            continue
        code = (c1 << 8) | c2
        if fnl_char_to_index(code) in used_idx:
            continue
        free.append(code)
print('free codes:', len(free))
# 每条规则按字分配标记码
markers = {}
mi = 0
for s, o in RULES:
    for a, b in zip(s, o):
        if a == b:
            continue
        key = (a, b)
        if key not in markers:
            markers[key] = free[mi]
            mi += 1
print('markers n=', len(markers), flush=True)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_markers.txt', 'w', encoding='utf-8')
for (a, b), code in markers.items():
    rep.write('%s->%s marker=%04X\n' % (a, b, code))
rep.close()
json.dump({('%s>%s' % (a, b)): code for (a, b), code in markers.items()},
          io.open(r'<PROJECT_ROOT>\work\marker_map.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=0)
