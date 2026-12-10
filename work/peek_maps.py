# -*- coding: utf-8 -*-
import io, json

W = r'<PROJECT_ROOT>\work'
rep = io.open(W + r'\dbg_maps.txt', 'w', encoding='utf-8')

for name in ('simp_slot_map.json', 'char_map_v2.json', 'char_map_v3.json'):
    try:
        d = json.load(io.open(W + '\\' + name, encoding='utf-8'))
    except Exception as e:
        rep.write('%s 读取失败 %s\n' % (name, e)); continue
    rep.write('=== %s : type=%s len=%d ===\n' % (name, type(d).__name__, len(d)))
    if isinstance(d, dict):
        items = list(d.items())
        rep.write('  前3项: %s\n' % items[:3])
        rep.write('  后3项: %s\n' % items[-3:])
        for ch in ('卡', '库', '份', '庫', '分', '露', '里', '尔', '爾'):
            if ch in d:
                rep.write('  [键]%s -> %s\n' % (ch, d[ch]))
            if ch in d.values():
                rep.write('  [值]%s <- %s\n' % (ch, [k for k, v in d.items() if v == ch]))
    rep.write('\n')
rep.close()
print('done')
