# -*- coding: utf-8 -*-
"""verify_ex.py —— 严格验证: 原始.ex 与 新.ex 的"显示文本"逐字符 diff,
断言所有差异片段都落在预期的人名替换目标上, 无任何意外改动.
"""
import io, struct, zlib, json

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_verifyex.txt', 'w', encoding='utf-8')

ALLOW = ['琵歌', '基露蒂', '里克', '席拉', '身份', '卡拉', '卡斯塔姆',
         '卡斯塔德', '卡丽特', '卡勒明克', '托卡勒', '阿尔卡涅兹']


def make_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = (i & 0x55) + ((i >> 1) & 0x55)
        tmp = (tmp & 0x33) + ((tmp >> 2) & 0x33)
        tmp = (tmp & 0x0F) + ((tmp >> 4) & 0x0F)
        if (tmp & 1) == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


tab = make_table()


def dec(path):
    d = open(path, 'rb').read()
    cs = struct.unpack_from('<I', d, 24)[0]
    us = struct.unpack_from('<I', d, 28)[0]
    p = zlib.decompress(bytes(tab[b] for b in d[32:32 + cs]))
    assert len(p) == us, (len(p), us)
    return p


cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))
slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))
slotinv = {c: ch for ch, c in slot.items()}      # 码 -> 替位槽的字
rep.write('cmap=%d slot=%d\n' % (len(cmap), len(slot)))
orig = dec(PROJ + r'\patch\original\Rance9.ex')
new = dec(W + r'\Rance9.ex.new')
rep.write('orig=%d new=%d 等长=%s\n' % (len(orig), len(new), len(orig) == len(new)))


def to_disp(b):
    """字节 -> (显示字符串, 每字符对应的字节起点列表)."""
    out = []
    pos = []
    i = 0
    n = len(b)
    while i < n:
        b0 = b[i]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and i + 1 < n:
            code = (b0 << 8) | b[i + 1]
            try:
                ch = b[i:i + 2].decode('cp932')
            except Exception:
                ch = '\ufffd'
            out.append(slotinv[code] if code in slotinv else cmap.get(ch, ch))
            pos.append(i)
            i += 2
        else:
            out.append(chr(b0))
            pos.append(i)
            i += 1
    return ''.join(out), pos


so, po = to_disp(orig)
sn, pn = to_disp(new)
rep.write('显示串长 orig=%d new=%d 一致=%s\n' % (len(so), len(sn), len(so) == len(sn)))

if len(so) != len(sn):
    rep.write('★长度不同, 无法逐字符比对\n')
else:
    di = [k for k in range(len(so)) if so[k] != sn[k]]
    rep.write('显示层差异字符 %d 个\n\n' % len(di))
    # 聚合
    segs = []
    if di:
        st = di[0]; pv = di[0]
        for k in di[1:]:
            if k - pv > 4:
                segs.append((st, pv)); st = k
            pv = k
        segs.append((st, pv))
    rep.write('差异片段 %d 个\n\n' % len(segs))
    bad = 0
    for a, b in segs:
        lo = max(0, a - 18); hi = min(len(so), b + 19)
        o = so[lo:hi]; nn = sn[lo:hi]
        # 判断该片段是否属于允许的目标名
        ctx = nn
        hit = [t for t in ALLOW if any(t[k:k + (b - a + 1)] in ctx for k in range(len(t)))]
        ok = bool(hit)
        if not ok:
            bad += 1
        rep.write('%s %s\n     orig: ...%s...\n     new : ...%s...\n' % (
            'OK ' if ok else '★!!', hit or '(未匹配)', o, nn))
    rep.write('\n★ 无法归入预期人名的片段 = %d 个 (必须为 0)\n' % bad)

# 反向: 确认每个目标名都出现
rep.write('\n=== 目标名在新显示文本中的出现次数 ===\n')
for t in ALLOW:
    rep.write('  %-8s %d\n' % (t, sn.count(t)))
rep.write('\n=== 旧名残留 ===\n')
for t in ['皮古', '基尔蒂', '利克', '希拉', '身分', '喀拉', '喀斯塔姆',
          '喀斯塔德', '喀丽特', '喀勒明克', '托喀勒', '阿尔喀涅兹']:
    c = sn.count(t)
    rep.write('  %-10s %d %s\n' % (t, c, '' if c == 0 else '★残留!'))
rep.close()
print('done segs=%d' % len(segs) if len(so) == len(sn) else 'len mismatch')
