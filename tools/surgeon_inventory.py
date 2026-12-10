# -*- coding: utf-8 -*-
"""外科手术盘点: proof_full_v5每句final文本 -> 是否等长可写回 -> 缺码字清单.
final规则: status以fixed开头用llm, 否则t2s.
等长规则: ASCII计1B, 非ASCII计2B(假设每个都能找到2B替罪羊), 与src的cp932字节长比.
输出 work/dbg_surgeon_inv.txt"""
import io, json

proof = r'<PROJECT_ROOT>\work\proof_full_v5.jsonl'
rep = io.open(r'<PROJECT_ROOT>\work\dbg_surgeon_inv.txt', 'w', encoding='utf-8')
total = 0
use_llm = 0
mismatch = 0
need_scape = set()
all_final_chars = set()
from collections import Counter
st_hist = Counter()
mismatch_samples = []
for ln in io.open(proof, encoding='utf-8'):
    ln = ln.strip()
    if not ln:
        continue
    try:
        batch = json.loads(ln)
    except Exception:
        continue
    for r in batch.get('rows', []):
        total += 1
        st = r.get('status', '')
        st_hist[st] += 1
        src, t2s, llm = r.get('src', ''), r.get('t2s', ''), r.get('llm', '')
        final = llm if st.startswith('fixed') else t2s
        if st.startswith('fixed'):
            use_llm += 1
        try:
            src_len = len(src.encode('cp932'))
        except Exception:
            src_len = -1
        # final字节长: ascii 1B, 其余 2B
        fb_len = sum(1 if ord(c) < 128 else 2 for c in final)
        if fb_len != src_len:
            mismatch += 1
            if len(mismatch_samples) < 15:
                mismatch_samples.append((r.get('id'), src, final))
        for c in final:
            all_final_chars.add(c)
            if ord(c) >= 128:
                try:
                    c.encode('cp932')
                except Exception:
                    need_scape.add(c)
rep.write('total_rows=%d use_llm=%d status=%s\n' % (total, use_llm, dict(st_hist)))
rep.write('len_mismatch=%d (LLM改了字数, 需fallback)\n' % mismatch)
for i, s, f in mismatch_samples:
    rep.write('  MISMATCH %s src=%s\n           fin=%s\n' % (i, s, f))
rep.write('need_scapegoat_chars=%d\n' % len(need_scape))
rep.write('scape_chars=%s\n' % ''.join(sorted(need_scape)))
# simp_slot_map覆盖度
try:
    sm = json.load(io.open(r'<PROJECT_ROOT>\work\simp_slot_map.json', encoding='utf-8'))
    missing = sorted(c for c in need_scape if c not in sm)
    rep.write('slotmap_covers=%d/%d missing=%s\n' % (
        len(need_scape) - len(missing), len(need_scape), ''.join(missing)))
    # slotmap码段分布
    codes = sorted(sm.values())
    rep.write('slotmap_code_range=%04X-%04X n=%d\n' % (codes[0], codes[-1], len(codes)))
except Exception as e:
    rep.write('slotmap_err=%s\n' % e)
rep.close()
print('total=%d mismatch=%d scape=%d' % (total, mismatch, len(need_scape)), flush=True)
