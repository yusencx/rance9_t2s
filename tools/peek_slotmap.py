# -*- coding: utf-8 -*-
import io, json
m = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8-sig'))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_slotmap2.txt', 'w', encoding='utf-8')
rep.write('n=%d\n' % len(m))
ks = list(m.items())[:6]
for k, v in ks:
    rep.write('key=%s valtype=%s val=%s\n' % (k, type(v).__name__, v))
rep.close()
print('n=', len(m), flush=True)
