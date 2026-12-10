# -*- coding: utf-8 -*-
"""闭环: 计算每条MSG1的目标文本(与写回逻辑一致) ->
  写 work/text_chars.json (所有需绘制字符) + work/need_chars.json (无CP932码需替罪羊的字).
覆盖: proof覆盖行用其final; 其余行 OpenCC t2s + 词典整词规则 + 语气词修正."""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
import opencc
from particlefix import fix_particles

cc = opencc.OpenCC('t2s')
slot_old = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv_old = {}
for simp, code in slot_old.items():
    try:
        inv_old[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
RULES = []
for s, o, _n, fake in d['rules']:
    src = fake if fake else s
    if len(src) == len(o):
        RULES.append((src, o))

VETO = {59496, 62130}
finals = {}
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        idx = int(r['id'].strip('[]'))
        fin = r['t2s'] if idx in VETO else (r['llm'] if r.get('status', '').startswith('fixed') else r['t2s'])
        finals[idx] = fix_particles(fin)


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
allch = set()
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    t = ''.join(inv_old.get(c, c) for c in t)
    if idx in finals:
        target = finals[idx]
    else:
        try:
            target = cc.convert(t)
        except Exception:
            target = t
        for src, o in RULES:
            target = target.replace(cc.convert(src), o)
        target = fix_particles(target)
    allch.update(target)

need = set()
for c in allch:
    if ord(c) < 0x80:
        continue
    try:
        c.encode('cp932')
        continue
    except Exception:
        pass
    need.add(c)

json.dump(sorted(allch), io.open(r'<PROJECT_ROOT>\work\text_chars.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(sorted(need), io.open(r'<PROJECT_ROOT>\work\need_chars.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('target_chars=%d need_scapegoat=%d' % (len(allch), len(need)), flush=True)
