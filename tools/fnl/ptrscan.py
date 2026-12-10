# -*- coding: utf-8 -*-
"""全量验: fixed每个已画槽, 每面, dp/dc是否落在文件内且解压正常.
输出 work/dbg_ptrscan.txt"""
import mmap, struct, sys, zlib, json, os
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
FN = '<PROJECT_ROOT>/patch/fixed/Rance9Font.fnl'
size = os.path.getsize(FN)
fh = open(FN, 'rb')
mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
pos = 16
nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
faces = []
for _ in range(nr):
    nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    for _ in range(nf):
        h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
        faces.append({'h': h, 'table': pos, 'n': ng}); pos += ng * 10
st = json.load(open(r'<PROJECT_ROOT>\work\build_state.json', encoding='utf-8'))
done = st['done']
bad_oob = 0
bad_dec = 0
checked = 0
rep = open(r'<PROJECT_ROOT>\work\dbg_ptrscan.txt', 'w', encoding='utf-8')
for key in done:
    code = int(key, 16)
    idx = fnl_char_to_index(code)
    for fi, face in enumerate(faces):
        if idx >= face['n']:
            continue
        w, dp, dc = struct.unpack_from('<HII', mm, face['table'] + idx * 10)
        if dp == 0:
            continue
        checked += 1
        if dp + dc > size:
            bad_oob += 1
            if bad_oob <= 10:
                rep.write('OOB %s face%d dp=%d dc=%d size=%d\n' % (key, fi, dp, dc, size))
            continue
        try:
            zlib.decompress(bytes(mm[dp:dp + dc]))
        except Exception:
            bad_dec += 1
            if bad_dec <= 10:
                rep.write('BADDEC %s face%d dp=%d dc=%d\n' % (key, fi, dp, dc))
rep.write('checked=%d oob=%d baddec=%d\n' % (checked, bad_oob, bad_dec))
rep.close()
print('checked=%d oob=%d baddec=%d' % (checked, bad_oob, bad_dec), flush=True)
