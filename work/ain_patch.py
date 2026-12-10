# -*- coding: utf-8 -*-
"""ain_patch.py —— 把 ain 正文里残留的"阿尔喀涅兹"改为"阿尔卡涅兹"(等长, 只动 1 处).
结构: AI2 头 16 B + zlib; 头 @8=明文长, @12=filelen-16.
替换以"完整字节序列"匹配, 绝不碰资源路径里的日文/噪声字节.
"""
import io, json, struct, zlib

PROJ = r'<PROJECT_ROOT>'
W = PROJ + r'\work'
rep = io.open(W + r'\dbg_ainpatch.txt', 'w', encoding='utf-8')

SRC = PROJ + r'\run\Rance9.ain'
OUT = W + r'\Rance9.ain.exname'

raw = open(SRC, 'rb').read()
rep.write('ain %d B  head=%s\n' % (len(raw), raw[:16].hex(' ').upper()))
u8 = struct.unpack_from('<I', raw, 8)[0]
u12 = struct.unpack_from('<I', raw, 12)[0]
body = zlib.decompress(raw[16:])
rep.write('明文 %d B (@8 声明 %d, %s)  @12=%d filelen-16=%d\n' % (
    len(body), u8, 'OK' if len(body) == u8 else '★不符', u12, len(raw) - 16))

# 目标: 阿尔喀涅兹 -> 阿尔卡涅兹
OLD = bytes.fromhex('88A2E0579A5C9FB8E9DA')
NEW = bytes.fromhex('88A2E057E9B99FB8E9DA')
rep.write('\n源 %s -> 目标 %s\n' % (OLD.hex(' ').upper(), NEW.hex(' ').upper()))
rep.write('等长: %s\n' % (len(OLD) == len(NEW)))

# 对齐边界
bounds = set()
j = 0
n = len(body)
while j < n:
    bounds.add(j)
    b0 = body[j]
    if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < n:
        j += 2
    else:
        j += 1
bounds.add(n)

hits = []
q = 0
while True:
    i = body.find(OLD, q)
    if i < 0:
        break
    aligned = (i in bounds) and (i + len(OLD)) in bounds
    hits.append((i, aligned))
    rep.write('  命中 @0x%X  对齐=%s\n' % (i, aligned))
    q = i + 1
rep.write('命中 %d 处\n' % len(hits))

buf = bytearray(body)
done = 0
for i, aligned in hits:
    if aligned:
        buf[i:i + len(NEW)] = NEW
        done += 1
rep.write('已替换 %d 处\n' % done)

newbody = bytes(buf)
diff = sum(1 for a, b in zip(body, newbody) if a != b)
rep.write('差异字节 %d\n' % diff)

# 同时检查是否有其它含 9A5C 的中文名串(应只此一处)
rep.write('\n=== 其它含 9A5C 的位置 ===\n')
q = 0
while True:
    i = body.find(bytes.fromhex('9A5C'), q)
    if i < 0:
        break
    s = body.rfind(b'\x00', max(0, i - 40), i)
    e = body.find(b'\x00', i, i + 40)
    seg = body[s + 1:e]
    rep.write('  @0x%X  %r\n' % (i, seg[:50]))
    q = i + 1

# 压缩写回
enc = zlib.compress(newbody, 9)
head = bytearray(raw[:16])
struct.pack_into('<I', head, 8, len(newbody))
struct.pack_into('<I', head, 12, len(enc))
out = bytes(head) + enc
open(OUT, 'wb').write(out)

# 回解验证
chk = zlib.decompress(out[16:])
rep.write('\n新 ain %d B (原 %d, %+d)\n' % (len(out), len(raw), len(out) - len(raw)))
rep.write('回解一致: %s\n' % (chk == newbody))
rep.write('回解 == 预期: %s\n' % (chk == newbody))
# 确认新串出现、旧串消失
rep.write('新串出现 %d 次, 旧串残留 %d 次\n' % (chk.count(NEW), chk.count(OLD)))
rep.close()
print('done hits=%d replaced=%d diff=%d' % (len(hits), done, diff))
