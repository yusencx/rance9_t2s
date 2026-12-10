# -*- coding: utf-8 -*-
"""为 NAME 转换新增替位字(滤/辑)追加到 slotmap(不动已有分配).
候选: 88-9F / E0-EA 双字节区, 文本层零出现, 与现有码无冲突, 可解码."""
import io
import json
import re
import struct
import zlib

slot = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
need = json.load(io.open(r'<PROJECT_ROOT>\work\name_need.json', encoding='utf-8'))
used_codes = set(slot.values())
# 文本层零出现判定: 用当前 ain 的 MSG1 全字符集
import sys
sys.path.insert(0, r'<PROJECT_ROOT>\tools')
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
for _ in range(cnt):
    ln = struct.unpack_from('<I', body, p)[0]; p += 4
    s = p; p += ln
    if ln == 0:
        continue
    try:
        t = dec(bytes(body[s:s + ln])).decode('cp932')
    except Exception:
        continue
    allch.update(inv.get(c, c) for c in t)
corpus = '\n'.join(allch)


def in_text(code):
    try:
        ch = struct.pack('>H', code).decode('cp932')
    except Exception:
        return True
    return ch in corpus


pool = []
for c1 in range(0xEA, 0x87, -1):
    if not (0x88 <= c1 <= 0x9F or 0xE0 <= c1 <= 0xEA):
        continue
    for c2 in list(range(0xFC, 0x7F, -1)):
        if c2 == 0x7F or not ((0x40 <= c2 <= 0x7E) or (0x80 <= c2 <= 0xFC)):
            continue
        code = (c1 << 8) | c2
        if code in used_codes:
            continue
        try:
            struct.pack('>H', code).decode('cp932')
        except Exception:
            continue
        if not in_text(code):
            pool.append(code)

added = {}
for ch in need:
    code = pool.pop()
    slot[ch] = code
    used_codes.add(code)
    added[ch] = '%04X' % code
json.dump(slot, io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('added=%s slot_total=%d' % (added, len(slot)), flush=True)
