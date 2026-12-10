# -*- coding: utf-8 -*-
"""slotmap污染盘点: 848个替罪羊码里, 哪些在原ain解密文本层出现过(真污染),
哪些只是我的位置加密误报. 同时看fnl当前状态(是否被污染版覆盖)."""
import io, json, struct, zlib, ast
sm = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8-sig'))
corpus = set()
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    ms = ln.split('] ', 1)
    if len(ms) < 2:
        continue
    try:
        corpus.add(ast.literal_eval(ms[1].strip()))
    except Exception:
        continue
text = '\n'.join(corpus)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_pollution.txt', 'w', encoding='utf-8')
bad = []
for simp, code in sorted(sm.items(), key=lambda x: x[1]):
    try:
        ch = struct.pack('>H', code).decode('cp932')
    except Exception:
        bad.append((simp, code, 'UNDECODABLE'))
        continue
    if ch in text:
        bad.append((simp, code, 'IN-TEXT:' + ch))
rep.write('total=%d bad=%d\n' % (len(sm), len(bad)))
for simp, code, why in bad:
    rep.write('BAD %s -> %04X %s\n' % (simp, code, why))
rep.close()
print('total=%d bad=%d' % (len(sm), len(bad)), flush=True)
