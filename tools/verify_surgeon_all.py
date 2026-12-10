# -*- coding: utf-8 -*-
"""全量验surgeon ain: 每个proof final(替罪羊还原后) vs ain槽解码(替罪羊还原后)是否一致.
输出 work/dbg_surgeon_allcheck.txt"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
from particlefix import fix_particles
import opencc
_cc = opencc.OpenCC('t2s')
_d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
_NAME_RULES = [(_cc.convert(_f if _f else _s), _o) for _s, _o, _n, _f in _d['rules']
               if len(_f if _f else _s) == len(_o)]


def apply_names(s):
    for a, b in _NAME_RULES:
        s = s.replace(a, b)
    return s

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass
VETO = {59496, 62130}
finals = {}
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        idx = int(r['id'].strip('[]'))
        fin = r['t2s'] if idx in VETO else (r['llm'] if r.get('status', '').startswith('fixed') else r['t2s'])
        finals[idx] = fix_particles(apply_names(fin))
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln
rep = io.open(r'<PROJECT_ROOT>\work\dbg_surgeon_allcheck.txt', 'w', encoding='utf-8')
bad = 0
for idx, fin in sorted(finals.items()):
    start, ln = slots[idx]
    t = dec(bytes(body[start:start + ln])).decode('cp932', errors='replace')
    t2 = ''.join(inv.get(c, c) for c in t)
    if t2 != fin:
        bad += 1
        if bad <= 20:
            rep.write('DIFF [%d]\n  final=%s\n  ain  =%s\n' % (idx, fin, t2))
rep.write('checked=%d bad=%d\n' % (len(finals), bad))
rep.close()
print('checked=%d bad=%d' % (len(finals), bad), flush=True)
