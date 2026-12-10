# -*- coding: utf-8 -*-
"""确诊: final里每个有码字, 其cp932字节解码回什么. 以[653]为例."""
import io, json, struct
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    for r in json.loads(ln).get('rows', []):
        if r.get('id') == '[653]':
            fin = r['llm']
            break
rep = io.open(r'<PROJECT_ROOT>\work\dbg_diag653.txt', 'w', encoding='utf-8')
rep.write('fin=%s\n' % fin)
for c in fin:
    if ord(c) < 128:
        rep.write('%s ascii\n' % c)
        continue
    try:
        b = c.encode('cp932')
        back = b.decode('cp932')
        rep.write('%s cp932=%s roundtrip=%s %s\n' % (c, b.hex(), back, 'OK' if back == c else 'MISMATCH'))
    except Exception as e:
        code = slot.get(c)
        rep.write('%s NO-CP932 slot=%04X\n' % (c, code if code else 0))
rep.close()
print('ok', flush=True)
