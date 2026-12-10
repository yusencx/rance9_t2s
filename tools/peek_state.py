# -*- coding: utf-8 -*-
import io, json
st = json.load(io.open(r'<PROJECT_ROOT>\work\build_state.json', encoding='utf-8'))
rep = io.open(r'<PROJECT_ROOT>\work\dbg_state.txt', 'w', encoding='utf-8')
rep.write('done_n=%d\n' % len(st.get('done', [])))
rep.write('first10=%s\n' % st.get('done', [])[:10])
rep.close()
print('done_n=', len(st.get('done', [])), flush=True)
