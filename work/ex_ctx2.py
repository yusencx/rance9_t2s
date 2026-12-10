# -*- coding: utf-8 -*-
"""ex_ctx2.py —— 查 0xE8B9/0xE5B3/0xE6C1 在 ex 中的真实上下文."""
import io

DEC = r'<PROJECT_ROOT>\work\Rance9.ex.dec'
plain = open(DEC, 'rb').read()
REP = r'<PROJECT_ROOT>\work\dbg_ex_ctx2.txt'
rep = io.open(REP, 'w', encoding='utf-8')

for code in ('E8B9', 'E5B3', 'E6C1', 'E3A9', 'E0D1', 'E687'):
    b = bytes.fromhex(code)
    rep.write('\n=== 0x%s (CP932=%r) ===\n' % (code, b.decode('cp932', 'replace')))
    st = 0
    k = 0
    while k < 8:
        i = plain.find(b, st)
        if i < 0:
            break
        a = plain.rfind(b'\x00', max(0, i - 300), i)
        z = plain.find(b'\x00', i)
        seg = plain[a + 1:z if z > 0 else len(plain)]
        rep.write('  @0x%06X  %s\n' % (i, seg.decode('cp932', 'replace')[:110]))
        st = i + 1
        k += 1
rep.close()
print('ok')
