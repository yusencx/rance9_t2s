# -*- coding: utf-8 -*-
"""ex_ctx.py —— 对 82 个未覆盖码位, 输出其在 Rance9.ex.dec 中的出现次数与上下文."""
import io, json

DEC = r'<PROJECT_ROOT>\work\Rance9.ex.dec'
REP = r'<PROJECT_ROOT>\work\dbg_ex_ctx.txt'
plain = open(DEC, 'rb').read()

MISS = """88B3 88C5 895C 8963 8968 89BF 89D2 8A67 8AA8 8AC1 8AD7 8BDB 8C43 8C79 8C9B 8CB1
8D71 8DD3 8DF7 8E41 8E47 8E82 8E8F 8ECC 8EDD 8EFB 8F76 8FBE 8FE6 8FE8 907D 90EA
918B 918D 9194 91DD 91F0 924F 92AC 92CD 92D0 92F7 9365 93BA 93BB 93C0 93D8 9459
9484 94A8 94C4 94CC 94CD 9541 956D 9671 96E1 96FC 9774 9797 97B3 9867 9868 98B2
98FA 9940 995B 99BE 9A41 9A53 9A99 9BA7 9BC1 9BDE 9CF0 9E41 9EC1 9FBF E067 E64B
E654 E741""".split()


def find_sent(pos):
    """以 NUL 为界取所在字符串, 并 CP932 解码."""
    a = plain.rfind(b'\x00', max(0, pos - 400), pos)
    b = plain.find(b'\x00', pos)
    if a < 0:
        a = 0
    if b < 0:
        b = len(plain)
    seg = plain[a + 1:b]
    try:
        return seg.decode('cp932', 'replace')
    except Exception:
        return ''


rep = io.open(REP, 'w', encoding='utf-8')
for code in MISS:
    b = bytes.fromhex(code)
    hits = []
    st = 0
    while True:
        i = plain.find(b, st)
        if i < 0:
            break
        hits.append(i)
        st = i + 1
        if len(hits) > 200:
            break
    ch = b.decode('cp932', 'replace')
    rep.write('\n=== 0x%s  %s   出现 %d 次 ===\n' % (code, ch, len(hits)))
    seen = set()
    for i in hits[:6]:
        s = find_sent(i)
        if s in seen:
            continue
        seen.add(s)
        rep.write('  @0x%06X  %s\n' % (i, s[:90]))
rep.close()
print('ok')
