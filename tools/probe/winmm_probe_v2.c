/* winmm_probe_v2.c -> winmm.dll (x86 IAT hook 探针 v2)
 *
 * 相对 v1 的修复:
 *  1. v1 的 MyBitBlt/MyStretchBlt 函数签名与真函数不一致 (参数个数错)
 *     -> 调用即栈失衡, 游戏启动崩。这是 v1 放游戏目录即打不开的主因。
 *     v2 不再 hook blit, 只观测文本管线。
 *  2. v1 在 DllMain(loader lock 内) 直接 PatchIAT -> 不安全。
 *     v2 的 IAT patch 搬到 InitThread, 延迟 800ms 后执行。
 *  3. v1 只扫主模块 IAT。v2 扫全进程模块 (Toolhelp 快照, 抄 yuri 做法),
 *     并 3 秒后复扫一次, 覆盖延迟加载的模块。
 *  4. v1 的 MySelectObject 返回类型错写成 BOOL。v2 改回 HGDIOBJ。
 *  5. Rance9.exe 实际未导入 ExtTextOutA (已用 pefile 核实), v2 改 hook
 *     GetTextExtentPoint32A (已确认在导入表), 去掉 ExtTextOutA。
 *  6. 只做日志, 不替换任何绘制行为。所有 hook 入口判空 Real*, Logf 截断。
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <tlhelp32.h>

static HMODULE g_origWinmm = NULL;

static const char *LOG_PATH = "<HOME>\\rance9_probe\\rance9_probe.log";
static CRITICAL_SECTION g_logLock;
static int g_logReady = 0;

static void LogA(const char *msg) {
    if (!g_logReady) return;
    EnterCriticalSection(&g_logLock);
    HANDLE h = CreateFileA(LOG_PATH, FILE_APPEND_DATA, FILE_SHARE_READ, NULL,
                           OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD w;
        WriteFile(h, msg, (DWORD)strlen(msg), &w, NULL);
        WriteFile(h, "\r\n", 2, &w, NULL);
        CloseHandle(h);
    }
    LeaveCriticalSection(&g_logLock);
}

static void Logf(const char *fmt, ...) {
    char buf[1600];
    va_list ap;
    va_start(ap, fmt);
    _vsnprintf(buf, sizeof(buf) - 1, fmt, ap);
    buf[sizeof(buf) - 1] = 0;
    va_end(ap);
    LogA(buf);
}

/* ---- 真函数 ---- */
typedef HFONT (WINAPI *pfnCFA)(const LOGFONTA *);
static pfnCFA RealCFA = NULL;

typedef BOOL (WINAPI *pfnTextOutA_t)(HDC, int, int, LPCSTR, int);
static pfnTextOutA_t RealTextOutA = NULL;

typedef BOOL (WINAPI *pfnGTEP32A)(HDC, LPCSTR, int, LPSIZE);
static pfnGTEP32A RealGTEP32A = NULL;

typedef HGDIOBJ (WINAPI *pfnSelectObject)(HDC, HGDIOBJ);
static pfnSelectObject RealSelectObject = NULL;

static char *decode_cp(const unsigned char *s, int len, UINT cp,
                       char *out, int outcap) {
    WCHAR *wbuf;
    int wlen, olen;
    out[0] = 0;
    if (!s || len <= 0 || len > 1024 || outcap < 16) return out;
    wbuf = (WCHAR *)LocalAlloc(LPTR, (len + 1) * sizeof(WCHAR));
    if (!wbuf) return out;
    wlen = MultiByteToWideChar(cp, 0, (LPCCH)s, len, wbuf, len + 1);
    if (wlen > 0) {
        olen = WideCharToMultiByte(CP_UTF8, 0, wbuf, wlen, out, outcap - 1,
                                   NULL, NULL);
        if (olen > 0) out[olen] = 0;
        else out[0] = 0;
    }
    LocalFree(wbuf);
    return out;
}

/* ---- hook: 只记录, 原样透传 ---- */
static HFONT WINAPI MyCFA(const LOGFONTA *lplf) {
    char face[LF_FACESIZE + 1];
    HFONT r;
    if (!lplf) return RealCFA ? RealCFA(lplf) : NULL;
    memcpy(face, lplf->lfFaceName, LF_FACESIZE);
    face[LF_FACESIZE] = 0;
    r = RealCFA ? RealCFA(lplf) : NULL;
    Logf("[CFA] face=\"%s\" h=%d weight=%d charset=%d",
         face, (int)lplf->lfHeight, (int)lplf->lfWeight,
         (int)lplf->lfCharSet);
    return r;
}

static void LogText(const char *tag, const unsigned char *s, int c) {
    char utf932[384], utf936[384], hex[160];
    int hl = 0, i, n;
    if (!s || c <= 0 || c > 1024) {
        Logf("[%s] len=%d (skip)", tag, c);
        return;
    }
    decode_cp(s, c, 932, utf932, sizeof(utf932));
    decode_cp(s, c, 936, utf936, sizeof(utf936));
    n = c < 32 ? c : 32;
    for (i = 0; i < n; i++)
        hl += _snprintf(hex + hl, sizeof(hex) - hl, "%02X ", s[i]);
    Logf("[%s] len=%d hex=\"%s\" cp932=\"%s\" cp936=\"%s\"",
         tag, c, hex, utf932, utf936);
}

static BOOL WINAPI MyTextOutA(HDC hdc, int x, int y, LPCSTR lpString, int c) {
    LogText("TextOutA", (const unsigned char *)lpString, c);
    return RealTextOutA ? RealTextOutA(hdc, x, y, lpString, c) : FALSE;
}

static BOOL WINAPI MyGTEP32A(HDC hdc, LPCSTR lpString, int c, LPSIZE lpSize) {
    LogText("GetTextExtent", (const unsigned char *)lpString, c);
    return RealGTEP32A ? RealGTEP32A(hdc, lpString, c, lpSize) : FALSE;
}

static HGDIOBJ WINAPI MySelectObject(HDC hdc, HGDIOBJ hgdiobj) {
    return RealSelectObject ? RealSelectObject(hdc, hgdiobj) : NULL;
}

/* ---- IAT patch ---- */
static int PatchIATInModule(HMODULE hMod, const char *dllName,
                            const char *procName, void *newFunc) {
    IMAGE_DOS_HEADER *dos;
    IMAGE_NT_HEADERS *nt;
    DWORD impRva;
    IMAGE_IMPORT_DESCRIPTOR *imp;
    if (!hMod || !dllName || !procName || !newFunc) return 0;
    dos = (IMAGE_DOS_HEADER *)hMod;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return 0;
    nt = (IMAGE_NT_HEADERS *)((BYTE *)hMod + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return 0;
    impRva = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT]
             .VirtualAddress;
    if (!impRva) return 0;
    imp = (IMAGE_IMPORT_DESCRIPTOR *)((BYTE *)hMod + impRva);
    for (; imp->Name; imp++) {
        const char *name = (const char *)((BYTE *)hMod + imp->Name);
        IMAGE_THUNK_DATA *oft, *ft;
        if (_stricmp(name, dllName) != 0) continue;
        oft = imp->OriginalFirstThunk
              ? (IMAGE_THUNK_DATA *)((BYTE *)hMod + imp->OriginalFirstThunk)
              : NULL;
        ft = (IMAGE_THUNK_DATA *)((BYTE *)hMod + imp->FirstThunk);
        if (!oft) oft = ft;
        if (!ft) return 0;
        for (; oft->u1.AddressOfData; oft++, ft++) {
            IMAGE_IMPORT_BY_NAME *ibn;
            if (IMAGE_SNAP_BY_ORDINAL(oft->u1.Ordinal)) continue;
            ibn = (IMAGE_IMPORT_BY_NAME *)((BYTE *)hMod +
                                           oft->u1.AddressOfData);
            if (strcmp((char *)ibn->Name, procName) == 0) {
                DWORD old;
                if (VirtualProtect(&ft->u1.Function, sizeof(void *),
                                   PAGE_READWRITE, &old)) {
                    ft->u1.Function = (DWORD_PTR)newFunc;
                    VirtualProtect(&ft->u1.Function, sizeof(void *),
                                   old, &old);
                    return 1;
                }
                return 0;
            }
        }
    }
    return 0;
}

static void PatchAllModules(void) {
    HANDLE snap;
    MODULEENTRY32W me;
    int nCFA = 0, nTO = 0, nGT = 0, nSO = 0, nMod = 0;
    snap = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32,
                                    GetCurrentProcessId());
    if (snap == INVALID_HANDLE_VALUE) {
        LogA("[IAT] module snapshot failed");
        return;
    }
    memset(&me, 0, sizeof(me));
    me.dwSize = sizeof(me);
    if (Module32FirstW(snap, &me)) {
        do {
            nMod++;
            nCFA += PatchIATInModule(me.hModule, "GDI32.dll",
                                     "CreateFontIndirectA", (void *)MyCFA);
            nTO += PatchIATInModule(me.hModule, "GDI32.dll", "TextOutA",
                                    (void *)MyTextOutA);
            nGT += PatchIATInModule(me.hModule, "GDI32.dll",
                                    "GetTextExtentPoint32A",
                                    (void *)MyGTEP32A);
            nSO += PatchIATInModule(me.hModule, "GDI32.dll", "SelectObject",
                                    (void *)MySelectObject);
        } while (Module32NextW(snap, &me));
    }
    CloseHandle(snap);
    Logf("[IAT] modules=%d patched CFA=%d TextOutA=%d GetTextExtent=%d SelObj=%d",
         nMod, nCFA, nTO, nGT, nSO);
}

static DWORD WINAPI InitThread(LPVOID unused) {
    (void)unused;
    Sleep(800);
    LogA("[boot] delayed patch start");
    PatchAllModules();
    Sleep(3000);
    LogA("[boot] rescan patch start");
    PatchAllModules();
    LogA("[boot] probe ready");
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) {
        wchar_t path[MAX_PATH];
        wchar_t *slash;
        HMODULE gdi;
        HANDLE th;
        (void)reserved;
        DisableThreadLibraryCalls(hinst);
        InitializeCriticalSection(&g_logLock);
        g_logReady = 1;
        LogA("=== rance9_probe v2 attached ===");

        GetModuleFileNameW(hinst, path, MAX_PATH);
        path[MAX_PATH - 1] = 0;
        slash = wcsrchr(path, L'\\');
        if (slash) {
            wcscpy_s(slash + 1, MAX_PATH - (slash + 1 - path),
                     L"winmm_orig.dll");
            g_origWinmm = LoadLibraryW(path);
            Logf("[boot] winmm_orig loaded=%d", g_origWinmm ? 1 : 0);
        }

        gdi = LoadLibraryA("gdi32.dll");
        if (gdi) {
            RealCFA = (pfnCFA)GetProcAddress(gdi, "CreateFontIndirectA");
            RealTextOutA = (pfnTextOutA_t)GetProcAddress(gdi, "TextOutA");
            RealGTEP32A = (pfnGTEP32A)GetProcAddress(gdi,
                                                     "GetTextExtentPoint32A");
            RealSelectObject = (pfnSelectObject)GetProcAddress(gdi,
                                                               "SelectObject");
        }
        Logf("[boot] GDI resolv: CFA=%p TextOutA=%p GetTextExtent=%p SelObj=%p",
             RealCFA, RealTextOutA, RealGTEP32A, RealSelectObject);

        th = CreateThread(NULL, 0, InitThread, NULL, 0, NULL);
        if (th) CloseHandle(th);
        else LogA("[boot] init thread create fail");
    }
    return TRUE;
}
