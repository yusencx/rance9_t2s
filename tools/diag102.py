# -*- coding: utf-8 -*-
"""确诊102 DIFF: final里的 德/增/德/螂 到底有没有cp932码, 有码解码回什么."""
import io
rep = io.open(r'<PROJECT_ROOT>\work\dbg_diagnose102.txt', 'w', encoding='utf-8')
for c in ['德', '增', '螂', '德']:
    try:
        b = c.encode('cp932')
        rep.write('%s cp932=%s back=%s\n' % (c, b.hex(), b.decode('cp932')))
    except Exception as e:
        rep.write('%s NO-CP932 %s\n' % (c, e))
rep.close()
print('ok', flush=True)
