# -*- coding: utf-8 -*-
"""修正: 为 滤/辑 重新分配替位码 —— 从最高位(最生僻)取, 且不出现在任何 NAME 串/MSG1文本."""
import io
import json
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
# 先移除错误的分配
for k in ['滤', '辑']:
    slot.pop(k, None)
used_codes = set(slot.values())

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
# MSG1 文本
i = body.find(b'MSG1')
cnt = struct.unpack_from('<I', body, i + 4)[0]
p = i + 8
ms = set()
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        ms.update(dec(bytes(body[s:s + ln])).decode('cp932'))
    except Exception:
        pass
# NAME 段全串
name_off = body.find(b'NAME')
q = name_off + 4
ns = set()
while q < len(body):
    e = body.find(b'\x00', q)
    if e < 0:
        break
    if e > q:
        try:
            ns.update(body[q:e].decode('cp932'))
        except Exception:
            pass
    q = e + 1
corpus = ms | ns


def in_any(code):
    try:
        ch = struct.pack('>H', code).decode('cp932')
    except Exception:
        return True
    return ch in corpus


# 从最高位开始(EAFC -> ...), 取最生僻
pool = []
for c1 in range(0xEA, 0x87, -1):
    if not (0x88 <= c1 <= 0x9F or 0xE0 <= c1 <= 0xEA):
        continue
    for c2 in range(0xFC, 0x7F, -1):
        if c2 == 0x7F or not ((0x40 <= c2 <= 0x7E) or (0x80 <= c2 <= 0xFC)):
            continue
        code = (c1 << 8) | c2
        if code in used_codes:
            continue
        try:
            struct.pack('>H', code).decode('cp932')
        except Exception:
            continue
        if not in_any(code):
            pool.append(code)
# pool[0] 为最高码
added = {}
for ch in ['滤', '辑']:
    code = pool.pop(0)
    slot[ch] = code
    added[ch] = '%04X' % code
json.dump(slot, io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('added=%s total=%d' % (added, len(slot)), flush=True)
