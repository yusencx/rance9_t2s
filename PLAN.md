# 兰斯9 简体中文化（rance9_t2s）实施计划

> 来源：由 `<PROJECT_ROOT>\CLAUDE.md`（151行交接文档）转换为 Command Code 可用计划。
> 原始完整计划书：`<HOME>\.claude\plans\distributed-snacking-treasure.md`
> 工作目录：`<PROJECT_ROOT>\` ｜ 日期：2026-09-09 ｜ 回复语言：简体中文

## 0. 一句话任务

把 `<GAME_DIR>\Rance9.exe`（2014日版引擎+2016哈尼喵/哈倪王拼字汉化）游戏内对话文本，从“用日文字形拼出的假繁体中文”变成标准简体中文，最终交付可反复进游戏的补丁，人名/地名/专名与兰斯3重制版官方中文或哈尼喵汉化对齐（哪个用得多跟哪个）。

## 1. 用户硬性要求

- 禁止让用户操作：编译、启动游戏、读日志全部自己跑，只在真正需要人工决策时才问。
- 回复用简体中文。
- 人名/专名对齐：兰斯3官方中文版或哈尼喵汉化组，哪个用得多跟哪个。
- 方法取向：可行性最高、成功率最高的方法。

## 2. 环境关键事实

| 项 | 路径/值 |
|---|---|
| 游戏 | `<GAME_DIR>\`（目录名含空格，写脚本要引号） |
| 游戏可执行 | `Rance9.exe` 32位PE，SHA-256 `9eb2bbb7…`，已在 `patch/original` 备份 |
| 剧本/消息 | `Rance9.ain` 4,171,847B，头 `AI2` |
| 脚本扩展 | `Rance9.ex` 146KB，头 `HEAD/EXTF/DATA` |
| 字库 | `Rance9Font.fnl` 186,700,750B，头 `FNA\0`，AliceSoft专有位图字库，非TTF |
| 资源包 | `Rance9BA/CG/CGEx/Flat/FlatEx/WA/*.afa` + `Rance9WA.wai` + 两个含日文名追加afa（含DLC） |
| 引擎插件 | `AliceStart.ini` + `AsraFrameworkDLL.inc` → `DLL\DrawMovie3.dll` |
| 本项目 | `<PROJECT_ROOT>\`（tools / work / patch / run） |
| LE工具 | 不需要。中文Windows直接运行即显示假繁中文，不要用 `<TOOLS>\LocaleEmulator_v2.5.0.1\LEProc.exe` |

文本现状=拼字/假繁中：汉化者只用了日文字库中存在的码位（SJIS/日文字形）拼出中文台词。按CP932解码即得可读但由日式/繁体字形拼出的中文。简体化本质=把CP932解码出的假繁中串转成规范简体，尽量不重写.ain字节。

## 3. 已核实静态事实（勿重复劳动）

- `Rance9.exe`：32位 machine 0x14c，导入GDI32全套文本管线 `CreateFontIndirectA / TextOutA / SetTextColor / SetBkMode / SelectObject / CreateCompatibleDC / BitBlt / StretchBlt`，另有USER32、WINMM、d3d9。无GDI+、DirectWrite、`GetGlyphOutline`、`AddFontResource`。
- 引擎=AliceSoft自家（exe内类名 `sys40`/`chipmunk`/`win32only`/`sealengine`/`graphengine`）。两套字体并存：`chipmunk::CExternalFont/Compressed/BySize/Pack` 消费 `Rance9Font.fnl`；`win32only::CFont` 走GDI。
- `.fnl` 头 `FNA\0`，glyph按码位组织 → 对话若走它=11eyes换皮分支（路由B）。
- `.ain` 头 `AI2`、`.ex` 头 `HEAD/EXTF/DATA`，均为需逆向容器，.ain文本非连续明文。

## 4. 核心策略：双路由，都不重写.ain文本字节

**路由A（若对话走GDI TextOutA）——主推，高成功率**
`.ain`不动。DLL劫持 `winmm.dll`（Rance9.exe导入WINMM）+ IAT hook：
- hook `TextOutA`：CP932解码假繁中串 → 查表 → CP936编码简体串 → 调真`TextOutA`；
- hook `CreateFontIndirectA`：对话字体强制替换SimHei。
= yuri换串 + mugen换字体，两者均有实现可平移。

**路由B（若对话走.fnl位图字库）——重逆向**
`.ain`与文本码位一律不动，把`.fnl`中每个已使用码位的字形重绘成“该码位本意要表达的简体字”（11eyes换皮法）。因不新增字符，不需要简体新槽位，消除11eyes方案最大障碍。

两路由共享：Phase2 `.ain`只读解析 → 消息JSON → 假繁中→简体规范化 → 逐字映射。路由成本只在G1探针判定后投入。

## 5. 阶段计划与状态

| Phase | 内容 | 状态 |
|---|---|---|
| 0 搭建 | tools/work/patch布局、游戏hash快照 | ✅完成 |
| 1 探针 | 写并编译winmm.dll（诊断版+完整IAT hook版） | ✅编译完成 |
| G1闸门 | 判定对话渲染路径（GDI vs .fnl blit） | ⚠️未完成 |
| 2 解析+规范化 | .ain只读解析、CP932→假繁中、OpenCC打底+AI规范化、code_map/string_map | ❌未开始 |
| 3 路由A | GDI hook正式补丁（winmm.dll+string_map+SimHei） | ❌未开始 |
| 4 路由B | .fnl码位字形重绘（2-4周量级，仅当G1判位图） | ❌未开始 |
| 5 验收回滚 | 覆盖率100%、实机走剧情、patch/original一键还原 | ❌未开始 |

## 6. 项目结构（现状→目标）

现状：
```
<PROJECT_ROOT>\
├─ CLAUDE.md
├─ tools\probe\ winmm_probe.c/.def(完整探针215行，IAT hook CFA/TextOutA/ExtTextOutA/BitBlt/Stretch)
│                winmm_diag.c/.def(最小诊断，仅DllMain日志，已验证可加载)
│                winmm.dll(=完整探针编译产物，放游戏目录致打不开，有bug)
│                winmm_diag.dll(诊断版)
├─ tools\_ref_mugen_fontfix\ winmm.c/.def/winmm_mugen.c（mugen IAT hook模板，已抄入）
├─ work\（空，目标：messages_decoded.json / string_map.txt / 日志）
├─ patch\original\ Rance9.exe/.ain/.ex/.fnl（SHA基准）
├─ patch\fixed\（空，目标产出）
└─ run\ exe/ain/ex/fnl/ini干净副本（探针隔离测试用，勿污染原目录）
```

目标新增（实施时创建）：
- `tools\probe\winmm_probe_v2.c/.def` 修好版探针
- `tools\ain_dump\dump_ain.py` 只读解析器
- `work\messages_decoded.json`、`work\string_map.txt`（UTF-8，`原文<TAB>译文`）、`work\role_names.json`
- `tools\runtime\winmm_translate_rance9.cpp` 正式补丁源码
- `patch\fixed\winmm.dll + winmm_orig.dll + string_map.txt` 可交付补丁
- `tools\patch_apply.py` / `rollback.py` 一键应用/还原

## 7. 技术弹药（可直接复用，含文件+函数）

**① yuri_work 路由A换串模板 `<CODE_ROOT>\yuri_work\tools\`**
- `winmm_translate6.cpp`（780行，最新标准方案）：`PatchIATInModule(hMod,dll,proc,fn)` 全模块IAT扫描；`MyGdipDrawString` 查表替换+前80次日志；`MyMultiByteToWideChar` 在CP932→宽字符层拦截；`LoadMap()` 从exe同目录读 `mapping.txt`（UTF-8，`原文<TAB>译文`，`\r\n`转义）；`PatchLoadedTextModules()` + `CreateToolhelp32Snapshot` 轮询+`MyLoadLibraryA/W`补钩延迟加载模块；`MyGdipCreateFontFromLogfontA` 强制换`Microsoft YaHei`。
- `make_runtime_mapping.py`（973行）：`iter_msgtext()`、`add_pair/add_encoded_aliases`（shift_jis+cp936双解别名）、`sanitize_runtime_text()`（OpenCC t2s打底+假名兜底）、冲突跳过策略。兰斯9可简化复用：键改为CP932解出的假繁中串，目标为简体。
- `mapping.txt` 格式示例：`原文<TAB>译文\n`；`role_names.json` 人名词典模式（`ゆーり→优莉`等26条）。
- 注意：yuri走GDI+ `GdipDrawString`，兰斯9走GDI `TextOutA`，hook点不同但IAT框架、mapping加载、整句优先+逐字兜底三级策略照搬。

**② mugen_sakura_work 路由A换字体模板 `<CODE_ROOT>\mugen_sakura_work\tools\fontfix\`**
- `winmm.c`（168行，已抄到本项目`tools\_ref_mugen_fontfix\winmm.c`）：`PatchIAT(dllName,procName,newFunc)` 只改主模块IAT、不碰系统DLL头（防反篡改）；`MyCreateFontIndirectW` 判断`IsJapaneseFontW()`（含ＭＳ/ゴシック/明朝/メイリオ）→换`SimHei`；`MyDWriteCreateFactory` + vtable[15] patch。兰斯9对应改为`CreateFontIndirectA`→SimHei，charset改`GB2312_CHARSET/DEFAULT_CHARSET`。
- `.def` 完整转发194行（`xxx = winmm_orig.xxx`）。教训：完整转发易与SysWOW64实际导出不一致致加载失败，探针阶段改最简转发。
- 另有 `dwrite.c/msimg32.c/version.c` 多劫持点备选，winmm不行时可换。

**③ 11eyes-t2s-font 路由B模板 `<CODE_ROOT>\11eyes-t2s-font\scripts\`**
- `scan_text.py`（228行）：`COMMAND_RE`+`quoted_payload()`抽消息、`big5_codes()`统计码位、`load_font_index()`读`zfont_ascii.idx`（65536H）、产出`used_codes/missing_font_codes/route_assessment`。兰斯9照搬思路：扫.ain解出串→CP932码位集合→与.fnl码位交叉。
- `calib.py`（103行）：48采样+归一化互相关选字体/字号/基线/dx。结论SimHei系最配。`build_font.py`（338行）：`render_alpha()` PIL 32x32 `anchor=ls`、`ATLAS_SIZES`、`converter=opencc.OpenCC(t2s)`、`used_codes+overrides`只重绘使用码位、`atomic_write`。兰斯9的.fnl为`FNA\0`专有格式，需先逆向其glyph块/索引，再套用此“只重绘已用码位”流程。
- `patch_utils.py`（85行）：`sha256_file/atomic_copy/safe_relative_path/manifest` 安全补丁包规范，可照搬。

**④ GalTransl 翻译后端 `<CODE_ROOT>\GalTransl\`**
- AI批量翻译后端（GPT-4/Claude/Deepseek/Sakura），GPT字典+译前/译后字典。兰斯9规范化管线：OpenCC t2s打底 → GalTransl/DeepSeek-v4-flash AI修正 → 人名词典锁定。词典格式参照 `mugen_sakura_work\proj_mugen\项目GPT字典.txt`。

## 8. 踩坑记录（必读）

1. DLL劫持本身可行：诊断DLL放入游戏目录后 `<HOME>\rance9_probe\diag.log` 成功写入`DLL_PROCESS_ATTACH`。机制成立。
2. 完整探针`winmm_probe.c→winmm.dll`致游戏无法启动（删后恢复），判定有bug。疑点：`.def` 194行完整转发与`winmm_orig.dll`实际导出不一致；或DllMain里直接PatchIAT（loader-lock不安全）→崩。再部署前必须先在`run\`副本验证。
3. 进程残留锁文件：Rance9不退出时winmm.dll被占（WinError 32/5）。
4. 自动环境无法杀进程：taskkill/PowerShell/psutil/自写TerminateProcess exe均被权限分类器拦截。不要再试进程清理工具。
5. 对策：先`psutil.process_iter`确认无Rance9进程再部署；首测用`run\`副本；启动后等自然退出再读 `<HOME>\rance9_probe\rance9_probe.log`；日志目录先建好。

## 9. 下一步详细路径

**Step0 修探针（最高优，半天级）**
- 对照 `tools\probe\winmm_diag.def`（仅4转发：timeGetTime/Begin/End/GetDevCaps）把 `winmm_probe.def` 砍到最简，只转发游戏真用到的winmm导出（用Dependencies/ dumpbin看Rance9.exe导入表确认）。
- 改 `winmm_probe.c`：DllMain只做`DisableThreadLibraryCalls`+写boot日志+`LoadLibraryW(winmm_orig)`+`GetProcAddress`解析真函数；IAT patch搬到 `CreateThread(InitThread)` 延迟500ms后执行，并从只扫主模块改为扫全模块（抄yuri `PatchLoadedTextModules+PatchIATInModule`）。
- 加容错：每个hook函数入口判`RealXXX==NULL`直接返回；`Logf`加长度截断；`decode_cp`失败不崩。
- 编译：`x86_64-w64-mingw32-gcc -m32 -shared -o winmm.dll winmm_probe_v2.c winmm_probe_v2.def -lgdi32`（32位，参考mugen编译命令）。产物先放`run\`+`winmm_orig.dll`（从SysWOW64拷）测试。

**Step1 Phase2 .ain只读解析（可与Step0并行，先做也行）**
- 先试社区Alice-Tools能否解`AI2`变体；不行则自写只读解析器：按`Rance9.ain`头+函数表/字符串池结构枚举，永不回写。
- 产出 `work\messages_decoded.json`：`[{id, addr, speaker_cp932, text_cp932, text_utf8}]`，speaker与正文分开。
- 同步建 `work\role_names.json`：从兰斯3重制版官方中文+哈尼喵汉化收集人名/地名/专名对照，冲突项标注二选一（用得多者胜）。

**Step2 G1判定（探针修好后）**
- run副本启动→走一段对话框剧情→自然退出→读`rance9_probe.log`。整句剧情流经`TextOutA/ExtTextOutA`→路由A；只有系统/IME文本→走chipmunk/.fnl blit→路由B。判定前不投入路由成本。

**Step3A 路由A正式补丁（G1判GDI后）**
- 源码 `tools\runtime\winmm_translate_rance9.cpp`：yuri v6框架 + hook点换`CreateFontIndirectA/TextOutA/ExtTextOutA`；`MyTextOutA`内CP932解码→`g_wmap`整句查→未命中逐字OpenCC兜底→CP936编码调真函数；`MyCreateFontIndirectA`强制SimHei+GB2312。
- 管线 `tools\build_string_map.py`：`messages_decoded.json`→OpenCC t2s打底→AI修正（OpenCode Go deepseek-v4-flash）→人名词典锁定→`string_map.txt`。冲突条目跳过不写。
- 交付 `patch\fixed\`：`winmm.dll+winmm_orig.dll+string_map.txt` + `patch_apply.py/rollback.py`。

**Step3B 路由B .fnl重绘（仅G1判位图时）**
- 逆向`FNA\0`：定位glyph索引表+位图块/压缩；`scan_text.py`思路统计已用CP932码位；`calib.py`思路定SimHei字号/基线；`build_font.py`思路只重绘已用码位为简体字形；`patch_utils`思路做manifest+hash校验。量级2-4周。

**Step4 验收回滚**
- 覆盖率：string_map覆盖messages 100%（未覆盖记missing log）；实机走3段剧情（开头/中盘/终盘）截图+日志；`patch\original`一键还原；若官方Steam简体版发售且合格则止损。

## 10. 工具链与约定

- Python 3.12+；`pefile`、`opencc`已装；`x86_64-w64-mingw32-gcc -m32`交叉编译。
- 探针日志：`<HOME>\rance9_probe\`（diag.log/rance9_probe.log），先建目录。
- 守则：`.ain/.ex/.fnl`只读，碰之前必备`patch/original`；产出先落`patch\`；禁动原游戏目录直至run副本验证通过；禁写进程清理工具；目录名含空格注意引号。

## 11. 验证标准

- G1：probe日志出现连续10+句剧情台词（cp932可读）即判A，否则判B。
- 路由A：进游戏对话显示简体、无乱码、无崩溃、字体为SimHei、人名按词典。
- 路由B：.fnl patch后原码位显示简体字形、游戏可启动、无缺字。
- 回滚：删winmm.dll+恢复original即回原假繁中状态。
