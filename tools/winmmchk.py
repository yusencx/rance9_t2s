# -*- coding: utf-8 -*-
"""确认 winmm.dll 是探针(含filemon字符串), 以及 run/ 里哪些是游戏硬链接."""
import io
import os
import re

D = r'<PROJECT_ROOT>\完整汉化补丁'
RUN = r'<PROJECT_ROOT>\run'
GAME = r'<GAME_DIR>'

rep = io.open(r'<PROJECT_ROOT>\work\dbg_winmm.txt', 'w', encoding='utf-8')

# 探针特征串
data = open(os.path.join(D, 'winmm.dll'), 'rb').read()
for pat in [b'filemon', b'rance9_probe', b'[openA]', b'[IAT]', b'resolv', b'winmm_orig']:
    rep.write('winmm.dll contains %r : %s\n' % (pat, pat in data))
# 导出表: 是否转发到 winmm_orig
rep.write('contains "winmm_orig.dll" : %s\n' % (b'winmm_orig' in data))

# run/ 里的文件是否与游戏原目录同名文件一致(hardlink/复制)
rep.write('\n=== run/ 与 游戏目录 同名文件对比 ===\n')
for f in ['Rance9.exe', 'Rance9.ex', 'Rance9WA.afa', 'AliceStart.ini', 'winmm.dll']:
    pr = os.path.join(RUN, f)
    pg = os.path.join(GAME, f)
    if os.path.exists(pr) and os.path.exists(pg):
        import hashlib

        def sh(p):
            h = hashlib.sha256()
            with open(p, 'rb') as fh:
                for b in iter(lambda: fh.read(1 << 20), b''):
                    h.update(b)
            return h.hexdigest()
        rep.write('%-18s run=%d game=%d same=%s\n' % (f, os.path.getsize(pr), os.path.getsize(pg), sh(pr) == sh(pg)))
    else:
        rep.write('%-18s run_exists=%s game_exists=%s\n' % (f, os.path.exists(pr), os.path.exists(pg)))

# 补丁目录里对应文件是否与 run 一致
rep.write('\n=== 补丁目录 vs run ===\n')
for f in ['Rance9.exe', 'Rance9.ex', 'Rance9WA.afa', 'AliceStart.ini', 'winmm.dll', 'winmm_orig.dll']:
    pd = os.path.join(D, f)
    pr = os.path.join(RUN, f)
    if os.path.exists(pd) and os.path.exists(pr):
        rep.write('%-18s patch=%d run=%d\n' % (f, os.path.getsize(pd), os.path.getsize(pr)))
rep.close()
print('ok', flush=True)
