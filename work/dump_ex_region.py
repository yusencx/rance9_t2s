# -*- coding: utf-8 -*-
"""dump_ex_region.py —— dump Rance9.ex.dec 的按钮标签区域, 并做 CP932 码位覆盖检查."""
import io, json, struct

DEC = r'<PROJECT_ROOT>\work\Rance9.ex.dec'
STATE = r'<PROJECT_ROOT>\work\build_state.json'
REP = r'<PROJECT_ROOT>\work\dbg_ex_region.txt'

plain = open(DEC, 'rb').read()
rep = io.open(REP, 'w', encoding='utf-8')


def strs(b, start, end, minlen=1):
    """把区域按 NUL 切分并 CP932 解码, 输出 (offset, text)."""
    out = []
    i = start
    while i < end:
        j = b.find(b'\x00', i)
        if j < 0 or j > end:
            j = end
        seg = b[i:j]
        if len(seg) >= minlen:
            try:
                s = seg.decode('cp932')
            except Exception:
                s = None
            if s and all(0x20 <= ord(c) or ord(c) > 0x7f for c in s):
                if any(0x3040 <= ord(c) <= 0x9fff for c in s):
                    out.append((i, s))
        if j >= end:
            break
        i = j + 1
    return out


rep.write('=== 0xA3E00 .. 0xA4C00 (按钮标签/页面名区) ===\n')
for off, s in strs(plain, 0xA3E00, 0xA4C00, 2):
    rep.write('@0x%06X %s\n' % (off, s))

rep.write('\n=== 0x60800 .. 0x60B00 ===\n')
for off, s in strs(plain, 0x60800, 0x60B00, 2):
    rep.write('@0x%06X %s\n' % (off, s))

# ---- 码位覆盖检查: ex 文本里的汉字码位是否都在 fnl done 集合 ----
done = set(json.load(io.open(STATE, encoding='utf-8'))['done'])
rep.write('\n=== fnl done 集合大小 = %d ===\n' % len(done))

# 扫描整个 dec 的 CP932 双字节, 收集落在 CJK 的码位
codes = {}
i = 0
n = len(plain)
while i < n - 1:
    b0, b1 = plain[i], plain[i + 1]
    if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc):
        if (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
            try:
                ch = bytes([b0, b1]).decode('cp932')
            except Exception:
                i += 1
                continue
            if len(ch) == 1 and 0x4e00 <= ord(ch) <= 0x9fff:
                codes.setdefault('%04X' % ((b0 << 8) | b1), set()).add(ch)
            i += 2
            continue
    i += 1

rep.write('ex 中出现的 CJK 码位去重 = %d 个\n' % len(codes))
missing = {k: v for k, v in codes.items() if k not in done}
rep.write('其中【不在 fnl done 集合】= %d 个:\n' % len(missing))
for k in sorted(missing):
    rep.write('  0x%s %s\n' % (k, '/'.join(sorted(missing[k]))))

rep.close()
print('ok')
