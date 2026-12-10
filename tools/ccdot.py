# -*- coding: utf-8 -*-
import opencc
cc = opencc.OpenCC('t2s')
rep = open(r'<PROJECT_ROOT>\work\dbg_ccdot.txt', 'w', encoding='utf-8')
for s in ['・', '·', '―', '～', '…']:
    r = cc.convert(s)
    rep.write('%r -> %r (U+%04X)\n' % (s, r, ord(r[0]) if r else 0))
rep.close()
print('ok', flush=True)
