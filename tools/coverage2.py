# -*- coding: utf-8 -*-
"""核心诊断: 部署版ain MSG1全文本里出现的所有字符, 有多少不在used_chars/slotmap里
(不在=未被重画=仍显示原日文字体 -> 与SimHei混排, 字体/粗细/大小不一致)."""
import io, json, struct, zlib
used = json.load(io.open(r'<PROJECT_ROOT>\work\used_chars.json', encoding='utf-8'))['chars']
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
painted = set(used) | set(slot.keys())
raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
allch = set()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    start = p; p += ln
    if ln == 0 or ln > 4000:
        continue
    try:
        t = dec(bytes(body[start:start + ln])).decode('cp932')
    except Exception:
        continue
    allch.update(t)
rep = io.open(r'<PROJECT_ROOT>\work\dbg_coverage2.txt', 'w', encoding='utf-8')
cjk = set(c for c in allch if '\u4e00' <= c <= '\u9fff' or '\u3400' <= c <= '\u4dbf')
notpainted = sorted(c for c in cjk if c not in painted)
rep.write('msg1_allchars=%d cjk=%d painted=%d notpainted_cjk=%d\n' % (
    len(allch), len(cjk), len(painted), len(notpainted)))
rep.write('notpainted=%s\n' % ''.join(notpainted))
# 检查截图句
for ln in io.open(r'<PROJECT_ROOT>\work\msg1_plain.txt', encoding='utf-8'):
    pass
rep.close()
print('all=%d cjk=%d notpainted=%d' % (len(allch), len(cjk), len(notpainted)), flush=True)
