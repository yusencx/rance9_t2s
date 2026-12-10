# -*- coding: utf-8 -*-
"""全面解析: (A)扫描所有 4 字节大写段名; (B)出撃/撃 命中点上下文; (C)NAME段字符串表结构
(判断是否 NUL 分隔 + 是否有偏移表)."""
import io
import re
import struct
import zlib

raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
rep = io.open(r'<PROJECT_ROOT>\work\dbg_struct2.txt', 'w', encoding='utf-8')

# A) 扫描段名候选
rep.write('=== 4字节大写段名候选 ===\n')
for m in re.finditer(rb'[A-Z][A-Z0-9]{3}', body):
    j = m.start()
    # 前后是否像段头(后跟 u32 长度)
    ln = struct.unpack_from('<I', body, j + 4)[0] if j + 8 <= len(body) else 0
    if ln < len(body):
        rep.write('@%d (%#x) %s len=%d\n' % (j, j, m.group().decode(), ln))

# B) 出撃 上下文
rep.write('\n=== 出撃 命中点 ===\n')
pat = '出撃'.encode('cp932')
s = 0
hits = []
while True:
    j = body.find(pat, s)
    if j < 0:
        break
    hits.append(j)
    s = j + 1
for j in hits:
    seg = body[max(0, j - 24):j + 24]
    rep.write('@%d hex=%s\n   sjis=%r\n' % (j, seg.hex(), seg.decode('cp932', errors='replace')))

# C) NAME 段: 检查表前是否有偏移/长度表
name_off = body.find(b'NAME')
# NAME 后第一个 NUL 串开始
p = name_off + 4
rep.write('\nNAME section start data @%d\n' % p)
# 找第一个可读串
rep.write('first 64 bytes: %s\n' % body[p:p + 64].hex())
# 字符串表: 从 name_off+4 起, 全部 NUL 分隔串
rep.write('\n=== NAME 串表统计(NUL分隔, 前5/后5/总长) ===\n')
q = p
strs = []
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        strs.append((q, body[q:e]))
    q = e + 1
rep.write('串数=%d, 表末=%d, body末=%d\n' % (len(strs), q, len(body)))
for off, b in strs[:5]:
    rep.write('  @%d %r\n' % (off, b.decode('cp932', errors='replace')))
rep.write('  ...\n')
for off, b in strs[-5:]:
    rep.write('  @%d %r\n' % (off, b.decode('cp932', errors='replace')))
# 是否所有 11078755 附近的串都在此表
rep.write('\n利克 所在串: \n')
A = '利克'.encode('cp932')
B = '基爾蒂'.encode('cp932')
for off, b in strs:
    if A in b or B in b:
        rep.write('  @%d %r\n' % (off, b.decode('cp932', errors='replace')))
rep.close()
print('sections/hits/strs done', flush=True)
