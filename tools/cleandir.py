# -*- coding: utf-8 -*-
"""把 '完整汉化补丁' 整理为规范补丁包:
- 多余文件(探针DLL/中间产物/游戏原文件) 移到 _非补丁文件/  (不删除, 可恢复)
- 覆盖正确的终版 Rance9.ain / Rance9Font.fnl (来自 release/)
- 补上 backup/ + README.md + 安装.bat + 卸载.bat + manifest.json
"""
import io
import os
import shutil

D = r'<PROJECT_ROOT>\完整汉化补丁'
REL = r'<PROJECT_ROOT>\release'
TRASH = os.path.join(D, '_非补丁文件')

EXTRA = ['Rance9.ain.new', 'Rance9.ain.surgeon', 'Rance9.ain.surgeon2',
         'winmm.dll', 'winmm_orig.dll',
         'Rance9.exe', 'Rance9.ex', 'Rance9WA.afa', 'AliceStart.ini']
KEEP = ['Rance9.ain', 'Rance9Font.fnl']

os.makedirs(TRASH, exist_ok=True)
log = []
for f in EXTRA:
    p = os.path.join(D, f)
    if os.path.exists(p):
        shutil.move(p, os.path.join(TRASH, f))
        log.append('moved %s -> _非补丁文件/' % f)

# 用 release 的终版覆盖(确保与交付包一致)
for f in KEEP:
    shutil.copyfile(os.path.join(REL, f), os.path.join(D, f))
    log.append('copied release/%s' % f)

# 补 backup / README / bat / manifest
os.makedirs(os.path.join(D, 'backup'), exist_ok=True)
for f in ['Rance9.ain.orig', 'Rance9Font.fnl.orig']:
    shutil.copyfile(os.path.join(REL, 'backup', f), os.path.join(D, 'backup', f))
    log.append('copied release/backup/%s' % f)
for f in ['README.md', '安装.bat', '卸载.bat', 'manifest.json']:
    shutil.copyfile(os.path.join(REL, f), os.path.join(D, f))
    log.append('copied release/%s' % f)

io.open(r'<PROJECT_ROOT>\work\dbg_cleanup.txt', 'w', encoding='utf-8').write('\n'.join(log))
print('\n'.join(log), flush=True)
