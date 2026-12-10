# -*- coding: utf-8 -*-
"""检查 dict_expand2 rules 每个目标字: 有无CP932; 无则需腾槽."""
import io, json
d = json.load(io.open(r'<PROJECT_ROOT>\work\dict_expand2.json', encoding='utf-8'))
out = io.open(r'<PROJECT_ROOT>\work\dbg_target_cp.txt', 'w', encoding='utf-8')
need_slot = set()
for s, o, _note, _fake in d['rules']:
    for ch in o:
        try:
            b = ch.encode('cp932')
            ok = 'OK %s len=%d' % (b.hex(), len(b))
        except Exception:
            ok = 'NO-SJIS -> need slot'
            need_slot.add(ch)
        out.write('%s cp932=%s\n' % (ch, ok))
out.write('need_slot=%s\n' % ''.join(sorted(need_slot)))
out.close()
print('need_slot_n=%d' % len(need_slot))
