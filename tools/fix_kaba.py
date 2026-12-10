# -*- coding: utf-8 -*-
"""fix_kaba.py —— 应用 罢->吧 / 喀X->卡X 修正, 并输出逐条 diff 供核验.
约束: 只改这两类, 其余一字不动; 全部等长(2字节->2字节); 反投影 roundtrip 硬校验.
输入 run/Rance9.ain (现状成品) -> 输出 run/Rance9.ain.kaba + diff 报告.
"""
import io, json, struct, zlib, re

WORK = r'<PROJECT_ROOT>\work'
RUN = r'<PROJECT_ROOT>\run'
slot = json.load(io.open(WORK + r'\simp_slot_map.json', encoding='utf-8'))
code2char = {}
for ch, code in slot.items():
    code2char[struct.pack('>H', code).decode('cp932', 'replace')] = ch

# ---------------- 规则 ----------------
# 喀: 只改"专名", 保留 阿尔喀涅兹 与 拟声词
KA_WORDS = [
    ('魔劍喀奥斯', '魔劍卡奥斯'),
    ('喀奥斯', '卡奥斯'),
    ('喀斯塔', '卡斯塔'),
    ('喀丽特', '卡丽特'),
    ('喀菲', '卡菲'),
    ('喀尔', '卡尔'),
    ('喀瓦', '卡瓦'),
]
# 罢: 保留真词
BA_KEEP = ['欲罢不能', '也罢', '作罢', '罢休', '罢工', '罢免', '罢手', '罢黜']


def fix_text(s):
    """对反投影后的显示文本应用规则."""
    # 1) 喀 -> 卡 (专名)
    for a, b in KA_WORDS:
        s = s.replace(a, b)
    # 2) 罢 -> 吧 (先保护真词)
    sen = '\x00'  # 哨兵, 避免误伤
    for i, k in enumerate(BA_KEEP):
        s = s.replace(k, sen + str(i) + sen)
    s = s.replace('罢', '吧')
    for i, k in enumerate(BA_KEEP):
        s = s.replace(sen + str(i) + sen, k)
    return s


def reproject(t):
    return ''.join(code2char.get(c, c) for c in t)


def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def encode(s):
    """显示文本 -> ain 槽字节; 等长由调用方校验."""
    fb = bytearray()
    for c in s:
        o = ord(c)
        if o < 128:
            fb.append(o)
            continue
        sc = slot.get(c)
        if sc is not None:
            fb += struct.pack('>H', sc)
            continue
        fb += c.encode('cp932')   # 无码则抛错
    return bytes(fb)


raw = open(RUN + r'\Rance9.ain', 'rb').read()
body = bytearray(zlib.decompress(raw[16:]))
NUL = '\x00'

# ---------------- MSG1 ----------------
m = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, m + 4)[0]
p = m + 8
slots = []
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    slots.append((p, ln)); p += ln

rep = io.open(WORK + r'\dbg_kaba_fix.txt', 'w', encoding='utf-8')
chg = 0
skipped = []
for i, (s, ln) in enumerate(slots):
    try:
        disp = reproject(dec(body[s:s + ln]).decode('cp932'))
    except Exception:
        continue
    if '罢' not in disp and '喀' not in disp:
        continue
    new = fix_text(disp)
    if new == disp:
        continue
    try:
        nb = encode(new)
    except Exception as e:
        skipped.append((i, disp, 'ENCODE %s' % e)); continue
    if len(nb) != ln or reproject(nb.decode('cp932')) != new:
        skipped.append((i, disp, 'LEN/RR'))
        continue
    body[s:s + ln] = enc(nb)
    chg += 1
    rep.write('[%d] %s\n  -> %s\n' % (i, disp, new))

# ---------------- NAME ----------------
n = body.find(b'NAME')
seg = bytearray(body[n:])
parts = []            # (start, end) 不含 NUL
q = 0
while q < len(seg):
    e = seg.find(b'\x00', q)
    if e < 0:
        e = len(seg)
    parts.append((q, e))
    q = e + 1

nchg = 0
for (a, b) in parts:
    if b <= a:
        continue
    blk = bytes(seg[a:b])
    try:
        t = reproject(blk.decode('cp932'))
    except Exception:
        continue
    if '罢' not in t and '喀' not in t:
        continue
    # 只处理"显示文本"(跳过资源路径/键名: 含反斜杠或全角斜杠)
    if '\\' in t or '／' in t:
        continue
    new = fix_text(t)
    if new == t:
        continue
    try:
        nb = encode(new)
    except Exception:
        skipped.append(('NAME', t, 'ENCODE'))
        continue
    if len(nb) != (b - a) or reproject(nb.decode('cp932')) != new:
        skipped.append(('NAME', t, 'LEN/RR'))
        continue
    seg[a:b] = nb          # NAME 段为明文(不加密), 与 MSG1 不同
    nchg += 1
    rep.write('[NAME] %s\n  -> %s\n' % (t, new))

body[n:] = seg

rep.write('\n=== 总计 MSG1 改 %d 条, NAME 改 %d 条, 跳过 %d ===\n' % (chg, nchg, len(skipped)))
for x in skipped[:40]:
    rep.write('SKIP %s\n' % (x,))
rep.close()

comp = zlib.compress(bytes(body), 9)
newf = bytearray(raw[:16])
newf[8:12] = struct.pack('<I', len(bytes(body)))
newf += comp
newf[12:16] = struct.pack('<I', len(bytes(newf)) - 16)
open(RUN + r'\Rance9.ain.kaba', 'wb').write(bytes(newf))
print('MSG1 changed=%d NAME changed=%d skipped=%d' % (chg, nchg, len(skipped)))
