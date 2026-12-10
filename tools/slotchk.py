# -*- coding: utf-8 -*-
import json, struct
slot = json.load(open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
bad = [(k, v) for k, v in slot.items() if (v >> 8) < 0x88 or 0xA0 <= (v >> 8) <= 0xDF]
rep = open(r'<PROJECT_ROOT>\work\dbg_slotchk.txt', 'w', encoding='utf-8')
rep.write('bad_first_byte=%d\n' % len(bad))
for ch in ['玛', '实', '亚', '风', '挥', '产', '违', '卡', '你', '份']:
    c = slot.get(ch)
    if c:
        rep.write('%s %04X %s\n' % (ch, c, struct.pack('>H', c).decode('cp932')))
    else:
        rep.write('%s not-in-slot\n' % ch)
rep.close()
print('ok', flush=True)
