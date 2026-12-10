# -*- coding: utf-8 -*-
"""人名对齐 R10（2026-12-10）：基露蒂 -> 琪尔蒂。

依据: work/r10_strings.txt（R10 中文资源串）里出现 12 次「琪尔蒂」，0 次「基露蒂」；
旧 r10check.py 把 0 命中误判为 OK（note 不含 "R10" 就放行）。

改动范围（全部等长 6B -> 6B）:
  - ain MSG1 正文: 1756 处（逐条 解密 -> 替换 -> 重新加密）
  - ain NAME 段: 2 处（明文 NUL 字符串）
  - ex 明文: 15 处
  基露蒂 = 8AEE 9849 E4DA
  琪尔蒂 = EE4C E057 E4DA  (琪=cp932 IBM 扩展区 0xEE4C; 尔=替位槽 0xE057; 蒂=0xE4DA)
"""
import io
import json
import struct
import zlib

R = r'<PROJECT_ROOT>'
W = R + r'\work'
AIN = R + r'\patch\fixed\Rance9.ain'
EX = R + r'\patch\fixed\Rance9.ex'
AIN_BAK = W + r'\Rance9.ain.prev_r10name'
EX_BAK = W + r'\Rance9.ex.prev_r10name'

SRC = bytes.fromhex('8aee9849e4da')   # 基露蒂
DST = bytes.fromhex('ee4ce057e4da')   # 琪尔蒂
EXPECT_MSG = 1756
EXPECT_NAME = 2
EXPECT_EX = 15


def dec(b):
    return bytes((x - k - 0x60) & 0xFF for k, x in enumerate(b))


def enc(b):
    return bytes((x + k + 0x60) & 0xFF for k, x in enumerate(b))


def make_table():
    t = bytearray(256)
    for i in range(256):
        v = i
        tmp = (i & 0x55) + ((i >> 1) & 0x55)
        tmp = (tmp & 0x33) + ((tmp >> 2) & 0x33)
        tmp = (tmp & 0x0F) + ((tmp >> 4) & 0x0F)
        if (tmp & 1) == 0:
            v = ((v << (8 - tmp)) | (v >> tmp)) & 0xFF
        else:
            v = ((v >> (8 - tmp)) | (v << tmp)) & 0xFF
        t[i] = v
    return bytes(t)


def patch_ain():
    raw = open(AIN, 'rb').read()
    body = bytearray(zlib.decompress(raw[16:]))
    orig = bytes(body)

    i = body.find(b'MSG1')
    cnt = struct.unpack_from('<I', body, i + 4)[0]
    p = i + 8
    msg_hits = 0
    msg_entries = 0
    msg_spans = []
    for _ in range(cnt):
        ln = struct.unpack_from('<I', body, p)[0]; p += 4
        b = bytes(body[p:p + ln])
        t = dec(b)
        c = t.count(SRC)
        if c:
            msg_hits += c
            msg_entries += 1
            msg_spans.append((p, ln, c))
            body[p:p + ln] = enc(t.replace(SRC, DST))
        p += ln
    assert msg_hits == EXPECT_MSG, 'MSG1 命中 %d，预期 %d，中止' % (msg_hits, EXPECT_MSG)

    ni = body.rfind(b'NAME')
    name_hits = bytes(body[ni + 4:]).count(SRC)
    assert name_hits == EXPECT_NAME, 'NAME 命中 %d，预期 %d，中止' % (name_hits, EXPECT_NAME)
    body[ni + 4:] = bytes(body[ni + 4:]).replace(SRC, DST)

    assert len(body) == len(orig)
    comp = zlib.compress(bytes(body), 9)
    newf = bytearray(raw[:16])
    newf[8:12] = struct.pack('<I', len(body))
    newf += comp
    newf[12:16] = struct.pack('<I', len(newf) - 16)

    # 回解验证
    back = zlib.decompress(bytes(newf[16:]))
    assert back == bytes(body), 'ain 回解不一致'
    # 段结构 / 长度不变
    assert back.find(b'MSG1') == i, 'MSG1 位置变化'
    p2 = i + 8
    for _ in range(cnt):
        ln = struct.unpack_from('<I', back, p2)[0]; p2 += 4 + ln
    # 差异只能落在 MSG1 条目内和 NAME 内
    diff = [k for k in range(len(orig)) if orig[k] != back[k]]
    allowed = set()
    for off, ln, c in msg_spans:
        for q in range(off, off + ln):
            allowed.add(q)
    for q in range(ni + 4, len(orig)):
        allowed.add(q)
    outside = [k for k in diff if k not in allowed]
    assert not outside, '越界差异 %d 处: %s' % (len(outside), outside[:10])

    if not __import__('os').path.exists(AIN_BAK):
        open(AIN_BAK, 'wb').write(raw)
    open(AIN, 'wb').write(bytes(newf))
    print('AIN: MSG1 %d 处 / %d 条, NAME %d 处; diff %d B; size %d -> %d' %
          (msg_hits, msg_entries, name_hits, len(diff), len(raw), len(newf)))
    return bytes(body)


def patch_ex():
    raw = open(EX, 'rb').read()
    tab = make_table()
    inv = bytearray(256)
    for i, v in enumerate(tab):
        inv[v] = i
    csize = struct.unpack_from('<I', raw, 24)[0]
    plain = zlib.decompress(bytes(tab[b] for b in raw[32:32 + csize]))
    hits = plain.count(SRC)
    assert hits == EXPECT_EX, 'ex 命中 %d，预期 %d，中止' % (hits, EXPECT_EX)
    new_plain = plain.replace(SRC, DST)
    new_enc = bytes(inv[b] for b in zlib.compress(new_plain, 9))
    head = bytearray(raw[:32])
    struct.pack_into('<I', head, 24, len(new_enc))
    struct.pack_into('<I', head, 28, len(new_plain))
    newf = bytes(head) + new_enc

    # 回解验证
    cs2 = struct.unpack_from('<I', newf, 24)[0]
    back = zlib.decompress(bytes(tab[b] for b in newf[32:32 + cs2]))
    assert back == new_plain, 'ex 回解不一致'
    diff = [k for k in range(len(plain)) if plain[k] != back[k]]
    # SRC/DST 末两字节相同(E4DA)，每处实际只差前 4 字节
    assert len(diff) == hits * 4, (len(diff), hits)
    if not __import__('os').path.exists(EX_BAK):
        open(EX_BAK, 'wb').write(raw)
    open(EX, 'wb').write(newf)
    print('EX: %d 处; diff %d B; size %d -> %d' % (hits, len(diff), len(raw), len(newf)))


def verify(ain_body):
    # MSG1 显示文本（反投影）
    slot = json.load(io.open(W + r'\simp_slot_map.json', encoding='utf-8'))
    cmap = json.load(io.open(W + r'\char_map_v3.json', encoding='utf-8'))
    code2char = {c: ch for ch, c in slot.items()}

    def disp_raw(b):
        t = dec(b).decode('cp932')
        out = []
        for c in t:
            try:
                cd = struct.unpack('>H', c.encode('cp932'))[0]
            except Exception:
                out.append(c); continue
            out.append(code2char.get(cd, cmap.get(c, c)))
        return ''.join(out)

    i = ain_body.find(b'MSG1')
    cnt = struct.unpack_from('<I', ain_body, i + 4)[0]
    p = i + 8
    old = new = 0
    for _ in range(cnt):
        ln = struct.unpack_from('<I', ain_body, p)[0]; p += 4
        if ln:
            d = disp_raw(ain_body[p:p + ln])
            old += d.count('基露蒂')
            new += d.count('琪尔蒂')
        p += ln
    ni = ain_body.rfind(b'NAME')
    seg = ain_body[ni + 4:]
    # NAME 是明文 NUL 分隔 CP932 字符串，不能过 MSG1 的 dec()
    def disp_plain(b):
        out = []
        j = 0
        while j < len(b):
            b0 = b[j]
            if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(b):
                code = (b0 << 8) | b[j + 1]
                try:
                    c = b[j:j + 2].decode('cp932')
                except Exception:
                    c = '?'
                out.append(code2char.get(code, cmap.get(c, c)))
                j += 2
            else:
                out.append(chr(b0)); j += 1
        return ''.join(out)

    name_disp = ''
    for b in seg.split(b'\x00'):
        if b:
            name_disp += disp_plain(b) + '\x00'
    old += name_disp.count('基露蒂')
    new += name_disp.count('琪尔蒂')

    ex_raw = open(EX, 'rb').read()
    tab = make_table()
    cs = struct.unpack_from('<I', ex_raw, 24)[0]
    plain = zlib.decompress(bytes(tab[b] for b in ex_raw[32:32 + cs]))
    # ex 显示文本
    out = []
    j = 0
    while j < len(plain):
        b0 = plain[j]
        if (0x81 <= b0 <= 0x9F or 0xE0 <= b0 <= 0xFC) and j + 1 < len(plain):
            code = (b0 << 8) | plain[j + 1]
            try:
                c = plain[j:j + 2].decode('cp932')
            except Exception:
                c = '?'
            out.append(code2char.get(code, cmap.get(c, c)))
            j += 2
        else:
            out.append(chr(b0)); j += 1
    exd = ''.join(out)
    old += exd.count('基露蒂')
    new += exd.count('琪尔蒂')
    print('VERIFY: 基露蒂 残留=%d, 琪尔蒂 出现=%d (预期 %d)' % (old, new, EXPECT_MSG + EXPECT_NAME + EXPECT_EX))
    assert old == 0
    assert new == EXPECT_MSG + EXPECT_NAME + EXPECT_EX


if __name__ == '__main__':
    body = patch_ain()
    patch_ex()
    verify(body)
    print('done')
