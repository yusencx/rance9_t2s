# -*- coding: utf-8 -*-
"""验slotmap键==jsonl final无码字集(同一口径): status fixed开头用llm否则t2s."""
import io, json
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
need = set()
for ln in io.open(r'<PROJECT_ROOT>\work\proof_full_v5.jsonl', encoding='utf-8'):
    ln = ln.strip()
    if not ln:
        continue
    batch = json.loads(ln)
    for r in batch.get('rows', []):
        st = r.get('status', '')
        fin = r['llm'] if st.startswith('fixed') else r['t2s']
        for c in fin:
            if ord(c) < 128:
                continue
            try:
                c.encode('cp932')
            except Exception:
                need.add(c)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_slotmap_v3.txt', 'w', encoding='utf-8')
rep.write('need=%d slot=%d\n' % (len(need), len(slot)))
rep.write('in-need-not-slot=%s\n' % ''.join(sorted(need - set(slot))))
rep.write('in-slot-not-need=%s\n' % ''.join(sorted(set(slot) - need)))
rep.close()
print('need=%d slot=%d diff1=%d diff2=%d' % (len(need), len(slot), len(need - set(slot)), len(set(slot) - need)), flush=True)
