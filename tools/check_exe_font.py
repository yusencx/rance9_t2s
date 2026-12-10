# -*- coding: utf-8 -*-
"""Rance9.exe 里找 fnl/Font 相关字符串, 看引擎构造的字库路径."""
import io, re
data = open(r'<PROJECT_ROOT>\run\Rance9.exe', 'rb').read()
strs = re.findall(rb'[\x20-\x7e]{4,}', data)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_exestr.txt', 'w', encoding='utf-8')
for s in strs:
    t = s.decode('ascii')
    if 'fnl' in t.lower() or 'font' in t.lower():
        rep.write(t + '\n')
rep.close()
print('ok', flush=True)
