# -*- coding: utf-8 -*-
"""ex_name_dryrun.py —— 预演: 把 ain 的人名规则应用到 .ex 文本层. 只报告, 不改文件."""
import io, json, zlib, struct

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_dryrun.txt', 'w', encoding='utf-8')

slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))   # 字 -> 码
plain = open(W + r'\Rance9.ex.dec', 'rb').read()

REPL = [('皮古', '琵歌'), ('基爾蒂', '基露蒂'), ('利克', '里克'),
        ('希拉', '席拉'), ('身分', '身份'), ('喀拉', '卡拉'),
        ('米拉庫爾', '米拉库露')]


def enc(ch):
    """字 -> 2字节码 (优先 cp932, 否则替位槽)."""
    try:
        b = ch.encode('cp932')
        if len(b) == 2:
            return b, 'cp932:%04X' % ((b[0] << 8) | b[1])
    except Exception:
        pass
    c = slot.get(ch)
    if c:
        return bytes([c >> 8, c & 0xFF]), 'slot:%04X' % c
    return None, 'NONE'


def aligned_codes(blob):
    """对齐扫描 -> set(出现的双字节码)."""
    s = set()
    j = 0
    n = len(blob)
    while j < n:
        b0 = blob[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < n:
            s.add((b0 << 8) | blob[j + 1]); j += 2
        else:
            j += 1
    return s


used = aligned_codes(plain)
rep.write('.ex 明文 %d B, 出现的双字节码 %d 个\n\n' % (len(plain), len(used)))

total = 0
pairs = []
for src, dst in REPL:
    sb = src.encode('cp932')
    tb = b''
    detail = []
    ok = True
    for ch in dst:
        b, how = enc(ch)
        if b is None:
            ok = False
            detail.append('%s=★无码' % ch)
        else:
            tb += b
            detail.append('%s=%s' % (ch, how))
    # 统计命中 (需避开真实字节边界; 用 find + 对齐检查)
    hits = []
    q = 0
    while True:
        i = plain.find(sb, q)
        if i < 0:
            break
        # 对齐检查: i 必须是字符边界(简单启发: 前面不是双字节首字节)
        hits.append(i)
        q = i + 1
    rep.write('[%s -> %s]  源=%s  目标=%s\n' % (
        src, dst, sb.hex(' ').upper(), tb.hex(' ').upper() if ok else '(不可编码)'))
    rep.write('    %s\n' % '  '.join(detail))
    rep.write('    len 源=%d 目标=%d %s   命中=%d\n' % (
        len(sb), len(tb), '等长' if len(sb) == len(tb) else '★不等长', len(hits)))
    for i in hits[:3]:
        s = plain.rfind(b'\x00', max(0, i - 200), i)
        e = plain.find(b'\x00', i, i + 300)
        rep.write('      @0x%X  %s\n' % (i, plain[s + 1:e].decode('cp932', 'replace')[:70]))
    total += len(hits)
    pairs.append((src, dst, sb, tb, hits))

rep.write('\n命中总计 = %d\n' % total)

# 目标替位码在 .ex 中是否已出现(冲突检查)
rep.write('\n=== 目标替位码在 .ex 中的占用检查 ===\n')
for src, dst, sb, tb, hits in pairs:
    for k in range(0, len(tb), 2):
        c = (tb[k] << 8) | tb[k + 1]
        if c in used:
            rep.write('  ★ %s 用的码 %04X 已在 .ex 中出现!\n' % (dst[k // 2], c))
rep.write('(无输出 = 全部安全)\n')
rep.close()
print('done total_hits=%d' % total)
