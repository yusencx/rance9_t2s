# -*- coding: utf-8 -*-
"""闭环(权威): 从**部署文本** run/Rance9.ain 导出
  work/text_chars.json  (实际出现的全部字符)
  work/need_chars.json  (其中无 CP932 码、需替位槽的字)
用法: 在每次写回后用本脚本刷新, 再重跑 slotmap_v2 -> 重绘 -> 重写回.
说明: 保留集必须基于"实际部署文本"的码, 而非预测文本——否则会出现
      「某有码字(如 凜 0xEAA3) 的码被征用为替位槽」的漏网冲突."""
import io, json, struct, zlib
slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
inv = {}
for simp, code in slot.items():
    try:
        inv[struct.pack('>H', code).decode('cp932')] = simp
    except Exception:
        pass


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


raw = open(r'<PROJECT_ROOT>\run\Rance9.ain', 'rb').read()
body = zlib.decompress(raw[16:])
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
allch = set()
for idx in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    t = ''.join(inv.get(c, c) for c in t)   # 反投影: 替位码还原成简体字
    allch.update(t)

need = set()
for c in allch:
    if ord(c) < 0x80:
        continue
    try:
        c.encode('cp932')
        continue
    except Exception:
        pass
    need.add(c)

json.dump(sorted(allch), io.open(r'<PROJECT_ROOT>\work\text_chars.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(sorted(need), io.open(r'<PROJECT_ROOT>\work\need_chars.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('text_chars=%d need=%d' % (len(allch), len(need)), flush=True)
