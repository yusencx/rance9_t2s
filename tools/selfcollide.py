# -*- coding: utf-8 -*-
"""slotmap自查: 849键里哪些自己有cp932码且其码==别的键的替罪羊码(自撞).
即: 键c有原码B, B槽被征用画了别的字 -> c必须走替罪羊(已在slot里, ok);
危险的是: 键c的原码B槽被征用, 但c不在slot里 -> 写回会写B -> 显示错字.
输出 work/dbg_selfcollide.txt"""
import io, json, struct
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
used_codes = set(slot.values())
rep = io.open(r'<PROJECT_ROOT>\work\dbg_selfcollide.txt', 'w', encoding='utf-8')
# final全字符集
chars = set()
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        st = r.get('status', '')
        fin = r['llm'] if st.startswith('fixed') else r['t2s']
        chars.update(fin)
n_danger = 0
for c in sorted(chars):
    if ord(c) < 128 or c in slot:
        continue
    try:
        b = c.encode('cp932')
    except Exception:
        continue
    if len(b) == 2 and (b[0] << 8 | b[1]) in used_codes:
        # 找槽主
        owner = [k for k, v in slot.items() if v == (b[0] << 8 | b[1])][0]
        rep.write('DANGER %s 原码%04X槽被 %s 征用\n' % (c, (b[0] << 8 | b[1]), owner))
        n_danger += 1
rep.write('danger=%d\n' % n_danger)
rep.close()
print('danger=%d' % n_danger, flush=True)
