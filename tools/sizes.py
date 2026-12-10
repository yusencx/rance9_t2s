# -*- coding: utf-8 -*-
import io
import os
rep = io.open(r'<PROJECT_ROOT>\work\dbg_sizes.txt', 'w', encoding='utf-8')
for p in [r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl',
          r'<GAME_DIR>/Rance9Font.fnl',
          r'<PROJECT_ROOT>\run\Rance9Font.fnl']:
    rep.write('%s = %d\n' % (p, os.path.getsize(p)))
rep.write('\n--- build8 log head ---\n')
s = io.open(r'<PROJECT_ROOT>\work\dbg_build8.log', encoding='utf-8', errors='replace').read().splitlines()
for ln in s[:3] + s[-2:]:
    rep.write(ln + '\n')
rep.close()
print('ok', flush=True)
