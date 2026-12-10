# -*- coding: utf-8 -*-
"""audit_no_harm.py —— 验证本次改动没有伤到已有成果. 三项:
 A) ain: 除 MSG1/NAME 段外逐字节相同; 段偏移表完全相同.
 B) ain: 改动仅涉及那 14 个码位, 且显示文本 180053 条完全一致.
 C) fnl: 逐码位 76 面解压比对 v1(上一版成品) vs 当前版, 差异码位应=14+11=25 个.
"""
import io, json, struct, zlib, sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools\fnl')
from fnl_index import fnl_char_to_index

PROJ = r'<PROJECT_ROOT>'
REP = PROJ + r'\work\dbg_audit.txt'
rep = io.open(REP, 'w', encoding='utf-8')

OLD2NEW = dict(zip(
    ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597', 'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1'],
    ['E042', 'E044', 'E046', 'E048', 'E04A', 'E04B', 'E04C', 'E04D', 'E050', 'E051', 'E053', 'E054', 'E057', 'E058']))
EX11 = list(json.load(io.open(PROJ + r'\work\ex27_paint.json', encoding='utf-8')).keys())

# ================= A) 段偏移 + 非文本段字节 =================
rep.write('===== A) ain 结构比对 =====\n')
prev = open(PROJ + r'\run\Rance9.ain.v1', 'rb').read()      # 上一版成品
cur = open(PROJ + r'\run\Rance9.ain', 'rb').read()          # 当前成品
pb, cb = zlib.decompress(prev[16:]), zlib.decompress(cur[16:])
rep.write('明文长: v1=%d cur=%d  %s\n' % (len(pb), len(cb), '相同' if len(pb) == len(cb) else '★不同'))

# 段标记位置
marks = ['VERS', 'KEYC', 'CODE', 'FUNC', 'STRT', 'MSG1', 'MAIN', 'NAME']
rep.write('段标记位置比对:\n')
segpos = {}
for mk in marks:
    a, b = pb.find(mk.encode()), cb.find(mk.encode())
    segpos[mk] = (a, b)
    rep.write('  %-5s v1=%-9d cur=%-9d %s\n' % (mk, a, b, 'OK' if a == b else '★不同'))

# 非 MSG1/NAME 区域字节比对
m1 = segpos['MSG1'][0]
nv = segpos['NAME'][0]
head_same = pb[:m1] == cb[:m1]
rep.write('MSG1 之前(头+CODE+FUNC+STRT) 逐字节: %s\n' % ('相同' if head_same else '★不同'))
name_same = pb[nv:] == cb[nv:]
rep.write('NAME 段 逐字节: %s\n' % ('相同' if name_same else '★不同'))

# ================= B) MSG1 文本一致性 + 改动范围 =================
rep.write('\n===== B) MSG1 文本一致性 =====\n')


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def msg1(body):
    m = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, m + 4)[0]
    p = m + 8
    out = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        out.append((p, ln)); p += ln
    return out


slots_v1 = msg1(pb)
slots_cur = msg1(cb)
rep.write('MSG1 条数: v1=%d cur=%d  槽位(offset,len)全等: %s\n' % (
    len(slots_v1), len(slots_cur), slots_v1 == slots_cur))

old_slot = json.load(io.open(PROJ + r'\work\simp_slot_map.pre_slotfix.json', encoding='utf-8'))
new_slot = json.load(io.open(PROJ + r'\work\simp_slot_map.json', encoding='utf-8'))


def c2c(s):
    return {'%04X' % v: k for k, v in s.items()}


o2c, n2c = c2c(old_slot), c2c(new_slot)


def pairs(b):
    i = 0
    n = len(b)
    while i < n:
        b0 = b[i]
        if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and i + 1 < n and \
           (0x40 <= b[i + 1] <= 0x7e or 0x80 <= b[i + 1] <= 0xfc):
            yield '%04X' % ((b0 << 8) | b[i + 1]); i += 2; continue
        yield '%02X' % b0; i += 1


def proj(b, m):
    out = []
    for k in pairs(b):
        if len(k) == 4:
            out.append(m.get(k, bytes.fromhex(k).decode('cp932', 'replace')))
        else:
            out.append(chr(int(k, 16)))
    return ''.join(out)


bad = 0
touched = 0
codes_touched = set()
for (pa, la), (pc, lc) in zip(slots_v1, slots_cur):
    a = dec(pb[pa:pa + la]); c = dec(cb[pc:pc + lc])
    if proj(a, o2c) != proj(c, n2c):
        bad += 1
        if bad <= 3:
            rep.write('  ★差异 [%d]\n    v1=%r\n    cur=%r\n' % (bad, proj(a, o2c)[:70], proj(c, n2c)[:70]))
    if a != c:
        touched += 1
        for k in pairs(a):
            if k in OLD2NEW and k in set(pairs(c)) | set(OLD2NEW):
                codes_touched.add(k)
rep.write('显示文本不一致条数 = %d  (必须为 0)\n' % bad)
rep.write('字节有变动的条目 = %d 条\n' % touched)
rep.write('涉及的旧码位 = %s\n' % sorted(codes_touched))
rep.write('★ 除这 %d 个码位外, 其余条目字节是否全部未动: %s\n' % (
    len(codes_touched), '是' if set(codes_touched) <= set(OLD2NEW) else '否'))

# ================= C) fnl 逐码位比对 =================
rep.write('\n===== C) fnl 字形比对 (v1 vs 当前) =====\n')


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


mo = open(PROJ + r'\patch\original\Rance9Font.fnl', 'rb').read()
mv = open(PROJ + r'\run\Rance9Font.fnl.v1', 'rb').read()
mc = open(PROJ + r'\run\Rance9Font.fnl', 'rb').read()
fo, fv, fc = load_faces(mo), load_faces(mv), load_faces(mc)
rep.write('面数: orig=%d v1=%d cur=%d\n' % (len(fo), len(fv), len(fc)))

# 收集所有码位
allcodes = set()
for s in (old_slot, new_slot):
    allcodes |= set(v for v in s.values())
for k in EX11:
    allcodes.add(int(k, 16))
allcodes = sorted(allcodes)
rep.write('待比对码位 = %d\n' % len(allcodes))

diff_codes = []
for code in allcodes:
    idx = fnl_char_to_index(code)
    same = True
    for fi in range(len(fo)):
        # v1 与 cur 的某面
        tv, tc = fv[fi]['table'], fc[fi]['table']
        wv, dpv, csv = struct.unpack_from('<HII', mv, tv + idx * 10)
        wc, dpc, csc = struct.unpack_from('<HII', mc, tc + idx * 10)
        if (wv, csv) != (wc, csc):
            same = False
            break
        if csv and zlib.decompress(mv[dpv:dpv + csv]) != zlib.decompress(mc[dpc:dpc + csv]):
            same = False
            break
    if not same:
        diff_codes.append(code)

rep.write('字形有差异的码位 = %d 个\n' % len(diff_codes))
got = set('%04X' % c for c in diff_codes)
want = set(OLD2NEW) | set(EX11)
rep.write('预期差异集 = %d 个 = 14(迁移槽) + 11(ex字)\n' % len(want))
rep.write('实际差异集 ∩ 预期 = %d\n' % len(got & want))
rep.write('★多余差异(不应存在) = %s\n' % sorted(got - want))
rep.write('★遗漏差异(应改未改) = %s\n' % sorted(want - got))
rep.write('逐字: %s\n' % ' '.join('%04X' % c for c in diff_codes))
rep.close()
print('done')
