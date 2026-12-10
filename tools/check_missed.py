# -*- coding: utf-8 -*-
"""全量验build_state done vs jobs: 哪些码没画(漏画), 特别查88EA链."""
import json
st = json.load(open(r'<PROJECT_ROOT>\work\build_state.json', encoding='utf-8'))
done = set(st['done'])
import opencc
cc = opencc.OpenCC('t2s')
used = json.load(open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
jobs = set()
for ch in used:
    try:
        b = ch.encode('cp932')
    except Exception:
        continue
    if len(b) == 2:
        jobs.add('%04X' % ((b[0] << 8) | b[1]))
for simp, code in slot.items():
    jobs.add('%04X' % code)
rep = open(r'<PROJECT_ROOT>\work\dbg_missed.txt', 'w', encoding='utf-8')
miss = sorted(jobs - done)
rep.write('jobs=%d done=%d missed=%d\n' % (len(jobs), len(done), len(miss)))
rep.write('88EA done=%s\n' % ('88EA' in done))
rep.write('miss sample=%s\n' % miss[:20])
rep.close()
print('jobs=%d done=%d missed=%d 88EA=%s' % (len(jobs), len(done), len(miss), '88EA' in done), flush=True)
