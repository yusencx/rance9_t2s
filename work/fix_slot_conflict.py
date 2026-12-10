# -*- coding: utf-8 -*-
"""fix_slot_conflict.py —— 分析阶段:
 1) ain/ex 对这 14 个冲突槽的使用;
 2) 重算替位槽池 (避开 ain ∪ ex 的所有码位) 并给出新方案.
不写回任何文件.
"""
import io, json, struct, zlib
from collections import defaultdict

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
DEC = WORK + r'\Rance9.ex.dec'
REP = WORK + r'\dbg_fix_slot.txt'

slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
CONFLICT = ['E0D1', 'E2C1', 'E3A9', 'E3C1', 'E495', 'E4C1', 'E597',
            'E5B3', 'E5C1', 'E687', 'E6BF', 'E6C1', 'E8B9', 'E9C1']

rep = io.open(REP, 'w', encoding='utf-8')

# ---------- ain 全文 2 字节码位集合 ----------
raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
ain_used = defaultdict(int)
i = 0
n = len(body)
while i < n - 1:
    b0, b1 = body[i], body[i + 1]
    if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
        ain_used['%04X' % ((b0 << 8) | b1)] += 1
        i += 2
        continue
    i += 1
rep.write('ain 2字节码位去重 = %d\n' % len(ain_used))

# ---------- ex 全文 2 字节码位集合 ----------
plain = open(DEC, 'rb').read()
ex_used = defaultdict(int)
i = 0
n = len(plain)
while i < n - 1:
    b0, b1 = plain[i], plain[i + 1]
    if (0x81 <= b0 <= 0x9f or 0xe0 <= b0 <= 0xfc) and (0x40 <= b1 <= 0x7e or 0x80 <= b1 <= 0xfc):
        ex_used['%04X' % ((b0 << 8) | b1)] += 1
        i += 2
        continue
    i += 1
rep.write('ex  2字节码位去重 = %d\n' % len(ex_used))

rep.write('\n=== 14 个冲突槽在两处的出现 ===\n')
for k in CONFLICT:
    our = slot.get(bytes.fromhex(k).decode('cp932', 'replace'), None)
    # 反查: 这个槽服务哪个简体字
    who = [c for c, v in slot.items() if '%04X' % v == k]
    rep.write('  0x%s 服务的字=%s | ain=%d ex=%d\n' % (k, who, ain_used.get(k, 0), ex_used.get(k, 0)))

# ---------- 重算候选池 ----------
forbidden = set(ain_used) | set(ex_used)
# 加上单字节区排除 + 已有别的用途
def ok(code):
    if code < 0x8140:
        return False
    b0, b1 = code >> 8, code & 0xFF
    # 只许 88-9F / E0-EA 双字节 (规则 §8-9)
    if not (0x88 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xEA):
        return False
    if not (0x40 <= b1 <= 0x7E or 0x80 <= b1 <= 0xFC):
        return False
    if b1 == 0x7F:
        return False
    k = '%04X' % code
    if k in forbidden:
        return False
    try:
        ch = bytes([b0, b1]).decode('cp932')
    except Exception:
        return False
    return len(ch) == 1

pool = [c for c in range(0x8840, 0xEAFC) if ok(c)]
rep.write('\n可用候选槽 (避开 ain∪ex 全部码位) = %d 个\n' % len(pool))

# ---------- 给出新方案 ----------
need = []
for k in CONFLICT:
    who = [c for c, v in slot.items() if '%04X' % v == k]
    need.extend(who)
rep.write('\n需要重新安家的简体字 = %d 个: %s\n' % (len(need), ''.join(need)))

rep.write('\n=== 建议新槽 (前 %d) ===\n' % len(need))
newmap = {}
for ch, code in zip(need, pool):
    newmap[ch] = code
    rep.write('  %s  %s -> 0x%04X (%s)\n' % (
        ch, '%04X' % slot[ch], code, bytes([code >> 8, code & 0xFF]).decode('cp932', 'replace')))

json.dump({ch: newmap[ch] for ch in need},
          io.open(WORK + r'\slot_reassign.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
rep.close()
print('ok')
