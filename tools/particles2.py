# -*- coding: utf-8 -*-
"""语气词根因分析: 对比 patch/original(哈尼喵假繁源) vs run(当前简体),
看 阿/哩/嗚 等在源里是什么(判断是否SJIS字库妥协残留). 同时解析ain段结构."""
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


def load_entries(path, reproject):
    raw = open(path, 'rb').read()
    body = zlib.decompress(raw[16:])
    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    out = {}
    for idx in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        start = p; p += ln
        if ln == 0:
            continue
        try:
            t = dec(bytes(body[start:start + ln])).decode('cp932')
        except Exception:
            continue
        if reproject:
            t = ''.join(inv.get(c, c) for c in t)
        out[idx] = t
    return out, body


orig, obody = load_entries(r'<PROJECT_ROOT>\patch\original\Rance9.ain', False)
cur, cbody = load_entries(r'<PROJECT_ROOT>\run\Rance9.ain', True)

# 段结构
rep = io.open(r'<PROJECT_ROOT>\work\dbg_particles2.txt', 'w', encoding='utf-8')
rep.write('=== body[0:64] = %s\n' % obody[:64].hex())
for tag in (b'CODE', b'FUNC', b'MSG1', b'STRT', b'MAIN', b'NAME'):
    j = obody.find(tag)
    rep.write('%s at %d (%#x)\n' % (tag.decode(), j, j))
# MSG1 段长度: count 之后偏移
i = obody.find(b'MSG1')
cnt = struct.unpack_from('<I', obody, i + 4)[0]
p = i + 8
for _ in range(cnt):
    ln = struct.unpack_from('<I', obody, p)[0]; p += 4 + ln
rep.write('MSG1 data ends at %d (%#x), body len=%d\n' % (p, p, len(obody)))
rep.write('after MSG1 bytes: %s\n' % obody[p:p + 32].hex())
rep.write('\n=== 阿/哩/呜呒 源 vs 当前 (各20例) ===\n')
n = 0
for idx in sorted(cur):
    t = cur[idx]
    if ('阿' in t or '哩' in t or '呜呒' in t or '哦呜' in t or '呼呜' in t or '呵呜' in t):
        o = orig.get(idx, '<absent>')
        rep.write('[%d]\n  SRC=%s\n  CUR=%s\n' % (idx, o[:60], t[:60]))
        n += 1
        if n >= 20:
            break
rep.close()
print('done n=%d' % n, flush=True)
