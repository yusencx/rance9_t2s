# 接手说明（Handover）

> 目标读者：第一次接触这个项目、需要在已有成品上继续修字/修人名，或从零复现的人。
> 先读 `README.md` 和 `AGENTS.md`；本文件是“怎么跑起来、缺什么、从哪继续”的索引。

## 1. 当前状态（2026-12-10）

最终成品是三个文件（**不在本仓库**，因为体积/版权原因）：

| 文件 | 大小 | sha256 |
|---|---|---|
| `Rance9.ain` | 4,199,430 B | `9c1064f167e09ac9e5f0a2ecc92559ac0fbb5985b88185b38d5088d707692597` |
| `Rance9.ex` | 146,439 B | `395f756d967f223f282f74dd77bd5b06ae4f4076c98de7b2214a5d3f07e3ff68` |
| `Rance9Font.fnl` | 277,014,750 B | `25c94db220b79867d81e7c3713c06e11da87e736eb9985579dd38c814b47b0d1` |

2026-12-10 修正内容：

1. `鶏`（0x8C7B）→ 鸡、`歳`（0x8DCE）→ 岁：补画字库字形（§6d）。
2. 人名 `基露蒂` → `琪尔蒂`：MSG1 1756 处 + `NAME` 2 处 + `.ex` 15 处，共 1773 处等长替换。
3. 新增/用到的码位：`0x8C7B→鸡`、`0x8DCE→岁`、`0xEE4C→琪`。

2026-12-11 修正内容：

1. `巴` → `吧` 298 处（句末/标点前 + `没事巴你`）。
2. `黑/黒` → `嘿` 12 处（`耶黑黑`、`黑ーーー`、`黑休黑休`）。
3. 新增替位码 `0xEA7C = 嘿`，补画 76 面。

## 2. 环境

- Windows 10/11 x64（项目工具链是本机 Windows 路径风格）。
- Python 3.10+（开发机为 3.12）。
- `pip install -r requirements.txt`（OpenCC + Pillow）。
- 字体：`C:\Windows\Fonts\simhei.ttf`（SimHei）必须存在；少数脚本还会用 `simsun.ttc` / `msyh.ttc` / `HGRGE.TTC`。
- 游戏本体：日版 `Rance9.exe` + 2016 哈尼喵拼字汉化版，至少需要：
  - `Rance9.ain`（4,171,847 B 原版）
  - `Rance9.ex`（146,436 B 原版）
  - `Rance9Font.fnl`（186,700,750 B 原版）
  - `Rance9.exe`、`*.afa`、`DLL\DrawMovie3.dll`、`Data\`（运行验证用）

## 3. 路径脱敏与一键还原

仓库里的脚本原本写死了本机路径，上传前已替换为占位符：

- `<PROJECT_ROOT>`：本仓库/工程根目录
- `<GAME_DIR>`：游戏安装目录
- `<HOME>`：用户目录
- `<CODE_ROOT>`：其他参考项目所在目录
- `<TOOLS>`：本机工具目录

在自己的 clone 上执行一次（会改写 `.py`，建议先提交/备份）：

```bat
python tools\materialize_paths.py ^
  --project-root %USERPROFILE%\rance9_t2s ^
  --game-dir "%USERPROFILE%\Games\SEEACG Rance09_Chs" ^
  --in-place
```

然后检查环境：

```bat
python tools\check_env.py --project-root . --game-dir "%USERPROFILE%\Games\SEEACG Rance09_Chs"
```

## 4. 目录与核心脚本

| 路径 | 作用 |
|---|---|
| `AGENTS.md` | 权威技术笔记：ain/ex/fnl 格式、管线、踩坑 |
| `tools/fnl/fnl_index.py` | SJIS 码位 → fnl 字形索引（libsys4 公式） |
| `tools/fnl/mass_build_surgeon.py` | 从原版 fnl 全量重绘（统一 SimHei 字号/基线） |
| `tools/fnl/patch_ja_shinjitai.py` | 13 个日文新字体补画（2026-09-11） |
| `tools/fnl/patch_variants.py` | 97 个日文异体字补画（2026-09-11） |
| `tools/fnl/patch_ji_sui_qi.py` | 3 个漏网码位补画（2026-12-10） |
| `tools/fix_bahei.py` | 巴→吧 / 黑→嘿 语气词修复（2026-12-11） |
| `tools/fnl/patch_hei.py` | 补画 0xEA7C=嘿（2026-12-11） |
| `tools/reclose.py` | 从部署文本统计目标字符集 |
| `tools/slotmap_v2.py` | 无码字替位槽分配（三重校验） |
| `tools/surgeon_writeback.py` / `surgeon_pass2.py` | MSG1 等长写回 |
| `tools/export_from_ain.py` | 从部署 ain 反投影字符集 |
| `tools/dump_msg1.py` | 导出 MSG1 为 JSONL/文本（新增，便于接手） |
| `tools/finalcheck.py` / `tools/gap.py` | 字形覆盖/繁体残留检查 |
| `tools/r10check.py` | 人名 vs R10 中文资源串 |
| `tools/fix_r10_name.py` | 基露蒂→琪尔蒂 等长替换（ain/ex） |
| `tools/package.py` / `tools/releasechk.py` | 打包/发布终检 |
| `work/char_map_v3.json` | 假繁→简体显示映射 |
| `work/simp_slot_map.json` | 无码字→替位码 |
| `work/dict_expand2.json` | 人名/专名整词规则 |
| `work/used_chars.json` | 原版语料字符集 |
| `work/ex27_paint.json` | 只在 ex 出现的 11 个专有字补画表 |
| `work/name_conv.json` | NAME 段改名清单 |

## 5. 两条工作路径

### A. 只维护成品（推荐）

1. 从发布包取得 `Rance9.ain` / `Rance9.ex` / `Rance9Font.fnl`，按 §1 的 sha256 校验。
2. 把三个文件放到 `patch/fixed/`（或游戏目录；脚本默认读写 `patch/fixed`、`run`、`work`）。
3. 改字/改人名时，参考：
   - 字库：`tools/fnl/patch_ji_sui_qi.py`（append + 重指向 10B 记录）
   - 文本：`tools/fix_r10_name.py`（解密 MSG1 → 等长替换 → 重新加密；NAME 明文；ex 明文）
4. 打包与检查：
   ```bat
   python tools\package.py
   python tools\releasechk.py
   ```
5. 注意：`patch_*.py` 里有 `EXPECT_SHA` 输入校验。改前先备份；sha 不符会直接中止。
   `fix_bahei.py` / `patch_hei.py` 是 2026-12-11 的增量补丁，输入分别指向 2026-12-10 版
   `43344023…` / `318F6736…`；当前成品是 `9C1064F1…` / `25C94DB2…`，不要对当前成品重跑。

### B. 从零重建（需要额外数据）

完整复现需要以下**未上传**文件（都含游戏文本/派生数据）：

- `work/msg1_plain.txt`（13 MB，原版 MSG1 解码文本）
- `work/r10_strings.txt`（345 KB，R10 中文资源串，人名对齐依据）
- `work/proof_full_v5.jsonl`（6.2 MB，26,620 句 LLM 校对结果）
- `work/messages_decoded.json` / `work/mem_corpus.json` 等中间语料

没有 `proof_full_v5.jsonl` 时，只能走 `surgeon_pass2.py` 的确定性 t2s/规则路径，无法逐字复刻当时的 LLM 校对结果。

重建顺序见 `AGENTS.md` §1b：

1. `tools/reclose.py` → `work/text_chars.json` / `need_chars.json`
2. `tools/slotmap_v2.py` → `work/simp_slot_map.json`
3. `tools/fnl/mass_build_surgeon.py` → `patch/fixed/Rance9Font.fnl`
4. `tools/surgeon_writeback.py` + `tools/surgeon_pass2.py` → `run/Rance9.ain.surgeon2`
5. `work/name_writeback.py`（NAME 段）+ `work/ex_patch2.py`（ex）
6. 字库增量补丁（§6b/§6c/§6d）→ `tools/releasechk.py`

## 6. 验证与预期

```bat
python tools\check_env.py --project-root . --game-dir "%USERPROFILE%\Games\SEEACG Rance09_Chs"
python tools\dump_msg1.py patch\original\Rance9.ain --display --out work\msg1_plain.jsonl
python tools\releasechk.py
```

关键预期值：

- `Rance9.ain`：MSG1 条目 **180,053**；解压明文 **11,222,650 B**；`@8` = 明文长，`@12` = filelen-16。
- 成品显示层：`基露蒂` 残留 **0**，`琪尔蒂` **1773**（MSG1 1756 + NAME 2 + ex 15）；
  语气词 `吧` **1090**、`嘿` **12**（旧 `巴` 1730、`黑` 298）。
- `Rance9.ex`：明文 **1,879,408 B**；正文 15 处琪尔蒂。
- `Rance9Font.fnl`：头 filesize 自洽（277,014,750 B）；6 fonts / 76 faces；
  目标字形 IoU（face42）：鸡 0.884 / 岁 0.909 / 琪 0.904；嘿 76 面均优于原字。

## 7. 已知坑（浓缩）

1. **MSG1 是加密的**：`data[i] -= i; data[i] -= 0x60`，不是明文；不要直接改 `ain` 字节。
2. **替位码禁止落在 `A0–DF`**（单字节半角假名区），否则整句字节错位。
3. **所有文本替换必须等长**；改前记录原槽 `(offset,len)`，改后逐条校验。
4. **NAME 段是 AFA 资源名索引**：纯显示名可改；含假名/ASCII/路径的条目不要改（`行動終了` 事故）。
5. **字库只改 10B 记录的 `(data_pos, data_compsize)` + 头 filesize**；新 zlib 流一律 EOF 追加。
6. **`.ex` 是置换表 + zlib**，不是 LZSS；编码 = zlib → 逆置换，解码 = 置换 → zlib。
7. **gb_scan 的“换皮=是”不等于目标正确**：mass_build 可能把日文新字体重画成 `SimHei(原日文字)`；必须和 `SimHei(目标简体)` 比（§6d）。
8. **人名核对 0 命中不能当 OK**：旧 `r10check.py` 就是这样放过 `基露蒂` 的。
9. **OpenCC `t2s` 不转日文新字体**：`鶏/歳/闘/戻` 等需要显式补表；`闘/戻` 目前有意保留（只出现在日文语境）。
10. **`坏→坯` 是 OpenCC 误报**，不是繁体残留。
11. **原始文本的「黑」实际是日文新字体「黒」0x8D95**；「鸡巴」原始是「鶏巴」0x8C7B。
    做上下文替换必须按**显示文本**判断，否则会漏掉黑→嘿、或误改鸡巴（§6e）。

## 8. 缺失文件怎么补

| 缺失 | 说明 |
|---|---|
| 游戏本体 | 自行准备合法日版 + 2016 哈尼喵汉化；脚本需要原版三个文件做备份/比对 |
| 最终三个成品文件 | 体积大（fnl 264 MB），不在仓库；从作者发布包获取并校验 sha256 |
| `r10_strings.txt` | 从 Rance10 中文版资源串提取（人名对齐用）；没有它只能靠现有 `dict_expand2.json` |
| `proof_full_v5.jsonl` | 旧 LLM 校对产物；要完全复刻需重跑校对管线（本仓库不含 API 客户端/密钥） |
| `msg1_plain.txt` | 用 `tools/dump_msg1.py` 从原版 ain 重新导出 |

## 9. 接手检查清单

- [ ] `pip install -r requirements.txt`
- [ ] `C:\Windows\Fonts\simhei.ttf` 存在
- [ ] 原版 `Rance9.ain/.ex/Rance9Font.fnl` 已放到 `patch/original/`
- [ ] 运行 `tools/materialize_paths.py --in-place` 替换占位符
- [ ] 运行 `tools/check_env.py` 全绿
- [ ] 用 §1 的 sha256 校验成品文件
- [ ] 先跑 `tools/releasechk.py`，再改任何字节
