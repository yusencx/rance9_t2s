# -*- coding: utf-8 -*-
"""audit_full.py —— 全量字形比对: v1(上一版成品) vs cur(当前), 遍历所有码位.
证明: 除 14新槽 + 13旧槽 + 11ex字 = 38 个外, 其余**全部码位 76 面字形逐字节相同**.
"""
import io, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
REP = PROJ + r'\work\dbg_audit_full.txt'
rep = io.open(REP, 'w', encoding='utf-8')


def load_faces(mm):
    pos = 16
    nr = struct.unpack_from('<i', mm, pos)[0]; pos += 4
    fs = []
    for _ in range(nr):
        nf = struct.unpack_from('<i', mm, pos)[0]; pos += 4
        for _ in range(nf):
            h, uk, ng = struct.unpack_from('<iii', mm, pos); pos += 12
            fs.append({'height': h, 'table': pos, 'n': ng}); pos += ng * 10
    return fs


mv = open(PROJ + r'\run\Rance9Font.fnl.v1', 'rb').read()
mc = open(PROJ + r'\run\Rance9Font.fnl', 'rb').read()
fv, fc = load_faces(mv), load_faces(mc)
rep.write('v1 面数=%d  cur 面数=%d  v1=%d B  cur=%d B\n' % (
    len(fv), len(fc), len(mv), len(mc)))

N = min(len(fv), len(fc))
# 预取每个面的 (table, n)
tv = [(fv[i]['table'], fv[i]['n']) for i in range(N)]
tc = [(fc[i]['table'], fc[i]['n']) for i in range(N)]

diff = []
same_cnt = 0
skip = 0
skip_oob = 0
# 遍历所有合法 CP932 双字节码位
for hi in range(0x81, 0xFD):
    if 0xA0 <= hi <= 0xDF:
        continue
    for lo in range(0x40, 0xFD):
        if lo == 0x7F:
            continue
        code = (hi << 8) | lo
        idx = fnl_char_to_index(code)
        if idx <= 0:
            continue
        # 该码位是否在任一版被绘制
        drawn = False
        mismatch = False
        oob = False
        for i in range(N):
            t1, n1 = tv[i]
            t2, n2 = tc[i]
            if idx >= n1 and idx >= n2:
                # 两版都越界 -> 该面无此字形(index 超出 nr_glyphs), 跳过
                oob = True
                continue
            if idx >= n1 or idx >= n2:
                mismatch = True
                break
            w1, d1, c1 = struct.unpack_from('<HII', mv, t1 + idx * 10)
            w2, d2, c2 = struct.unpack_from('<HII', mc, t2 + idx * 10)
            if c1 or c2:
                drawn = True
            if (w1, c1) != (w2, c2):
                mismatch = True
                break
            if c1 and zlib.decompress(mv[d1:d1 + c1]) != zlib.decompress(mc[d2:d2 + c2]):
                mismatch = True
                break
        if mismatch:
            diff.append(code)
        elif drawn:
            same_cnt += 1
        elif oob:
            skip_oob += 1
        else:
            skip += 1

rep.write('已绘制且两版相同 = %d 个码位\n' % same_cnt)
rep.write('两版均未绘制 = %d\n' % skip)
rep.write('index 越界(超出 nr_glyphs, 无字形) = %d  ← 旧版脚本误判为"差异"的就是这批\n' % skip_oob)
rep.write('字形有差异 = %d 个\n' % len(diff))
rep.write('\n差异码位清单:\n')
for c in diff:
    rep.write('  0x%04X %s\n' % (c, bytes([c >> 8, c & 0xFF]).decode('cp932', 'replace')))
rep.close()
print('same=%d diff=%d skip=%d' % (same_cnt, len(diff), skip))
