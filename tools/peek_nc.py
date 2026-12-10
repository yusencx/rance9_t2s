# -*- coding: utf-8 -*-
import io
import json
c = json.load(io.open(r'<PROJECT_ROOT>\work\name_conv.json', encoding='utf-8'))
n = json.load(io.open(r'<PROJECT_ROOT>\work\name_need.json', encoding='utf-8'))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_nc.txt', 'w', encoding='utf-8')
rep.write('conv=%d\n' % len(c))
rep.write('need=%s\n' % [hex(ord(x)) for x in n])
for e in c:
    for ch in e['new']:
        if ord(ch) > 0xFFFF:
            rep.write('EXTB @%d %r -> %r\n' % (e['off'], e['old'], e['new']))
rep.close()
print('ok', flush=True)
