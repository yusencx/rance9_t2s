# -*- coding: utf-8 -*-
"""查ED9E/ED81/E5A5槽主是谁 + fnl里这三槽画的什么."""
import io, json
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {v: k for k, v in slot.items()}
rep = io.open(r'<PROJECT_ROOT>\work\dbg_holders.txt', 'w', encoding='utf-8')
for code in [0xED9E, 0xED81, 0xE5A5]:
    rep.write('%04X holder=%s\n' % (code, inv.get(code)))
rep.close()
print('ED9E=%s ED81=%s E5A5=%s' % (inv.get(0xED9E), inv.get(0xED81), inv.get(0xE5A5)), flush=True)
