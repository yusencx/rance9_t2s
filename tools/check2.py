# -*- coding: utf-8 -*-
import io
s = io.open(r'<PROJECT_ROOT>\work\dbg_nameconv2.txt', encoding='utf-8').read()
rep = io.open(r'<PROJECT_ROOT>\work\dbg_check2.txt', 'w', encoding='utf-8')
for key in ['攻撃最小', '攻撃最大', '装備最大', '最終段階', '大攻撃', '這場戰斗的出撃角色',
            '放弃此次出撃', '利克', '基爾蒂', '皮古', '希拉', '克里姆', '这场战斗的出击角色']:
    rep.write('%s : %d\n' % (key, s.count(key)))
rep.close()
print('ok', flush=True)
