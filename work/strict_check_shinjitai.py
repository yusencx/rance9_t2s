# -*- coding: utf-8 -*-
"""严格校验: 差异字节必须**全部**落在允许区间内, 否则报错。
允许区间 = 13 码位 x 76 面的记录项 [rec+2, rec+10)  +  文件头 filesize [8,12)。
"""
import mmap, struct, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index
import mass_build_surgeon as M

FIX = r'<PROJECT_ROOT>\patch\fixed\Rance9Font.fnl'
BAK = r'<PROJECT_ROOT>\work\Rance9Font.prev13.fnl'

CODES = [int.from_bytes(s.encode('cp932'), 'big') for s in M.JA_SHINJITAI]

fmt = open(FIX, 'rb'); fm = mmap.mmap(fmt.fileno(), 0, access=mmap.ACCESS_READ)
bmt = open(BAK, 'rb'); bm = mmap.mmap(bmt.fileno(), 0, access=mmap.ACCESS_READ)
old_eof = len(bm)

nf, bf = M.load_faces(fm), M.load_faces(bm)
assert len(nf) == len(bf) == 76, len(nf)

allowed = set(range(8, 12))          # filesize
recs = []
for ci, code in enumerate(CODES):
    idx = fnl_char_to_index(code)
    for fi in range(76):
        rn = nf[fi]['table'] + idx * 10
        ro = bf[fi]['table'] + idx * 10
        assert rn == ro, 'record table 不一致 fi=%d' % fi
        allowed.update(range(rn + 2, rn + 10))
        recs.append((code, fi, rn))

print('允许区间字节数 = %d (= 4 头 + %d 记录 x 8)' % (len(allowed), len(recs)))

diffs = []
for off in range(0, old_eof, 1 << 22):
    end = min(off + (1 << 22), old_eof)
    a = fm[off:end]; b = bm[off:end]
    if a == b:
        continue
    for i in range(len(a)):
        if a[i] != b[i]:
            diffs.append(off + i)
print('实际差异字节数 = %d' % len(diffs))
if diffs:
    print('差异范围 = [0x%X, 0x%X]' % (min(diffs), max(diffs)))

outside = [p for p in diffs if p not in allowed]
print('落在允许区间外的差异 = %d' % len(outside))
if outside:
    for p in outside[:20]:
        print('  !!! 0x%X' % p)
    print('=> 失败 ✘')
    sys.exit(1)

# 每个记录的 dp/cs 是否都指向新追加区(>= old_eof)
bad = 0
for code, fi, rn in recs:
    w, dp, cs = struct.unpack_from('<HII', fm, rn)
    if dp < old_eof:
        bad += 1
        print('  !!! code=0x%04X face=%d dp=0x%X < old_eof' % (code, fi, dp))
print('dp 指向旧区(应重绘却未重绘)的记录 = %d' % bad)
print('=> 全部差异落在 %d 条记录项内, 其余字节零改动 ✔' % len(recs))
