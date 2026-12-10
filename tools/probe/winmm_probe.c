/* rance9_probe.dll  / 导出为 winmm.dll (x86 IAT hook 探针)
 * ——探针阶段：只记录，不替换任何绘制行为。
 *   * DLL 劫持：游戏 Rance9.exe 导入 WINMM.dll，在 DllMain 加载 winmm_orig.dll。
 *   * IAT hook GDI32.dll{CreateFontIndirectA,TextOutA,ExtTextOutA,SetTextColor,SelectObject}
 *     + BitBlt/StretchBlt ——观察对话文字是否走 GDI TextOutA。
 *   * Log 到 work/rance9_probe.log ：字体面名/高度/尺寸，TextOutA hex + CP932/CP936 双解。
 *   * 成功率最大的唯一目的：日志能否拼出剧情台词 → 判定 GDI 路由 vs .fnl blit。
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

static HMODULE g_origWinmm = NULL;

/* ---- logging ---- */
static const char* LOG_PATH = "<HOME>\\rance9_probe\\rance9_probe.log";
static CRITICAL_SECTION g_logLock;
static void LogA(const char* msg) {
    EnterCriticalSection(&g_logLock);
    HANDLE h = CreateFileA(LOG_PATH, FILE_APPEND_DATA, FILE_SHARE_READ, NULL,
                           OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD w;
        WriteFile(h, msg, (DWORD)strlen(msg), &w, NULL);
        CloseHandle(h);
    }
    LeaveCriticalSection(&g_logLock);
}
static void Logf(const char* fmt, ...) {
    char buf[2048];
    va_list ap; va_start(ap, fmt);
    _vsnprintf(buf, sizeof(buf)-1, fmt, ap);
    buf[sizeof(buf)-1] = 0;
    va_end(ap);
    LogA(buf);
}

/* ---- real funcs ---- */
typedef HFONT (WINAPI *pfnCFA)(const LOGFONTA*);
static pfnCFA RealCFA = NULL;
/* winnt.h in mingw may #define TextOutA -> TextOut, so do NOT use that token as a
 * type. Declare the exact stdcall prototype manually and fetch with GetProcAddress("TextOutA").
 * Signature: BOOL TextOutA(HDC hdc,int x,int y,LPCSTR lpString,int c);  (c = byte count) */
typedef BOOL (WINAPI *pfnTextOutA_t)(HDC,int,int,LPCSTR,int);
static pfnTextOutA_t RealTextOutA = NULL;
typedef BOOL (WINAPI *pfnExtTextOutA_t)(HDC,int,int,UINT,const RECT*,LPCSTR,WORD,const INT*);
static pfnExtTextOutA_t RealExtTextOutA = NULL;
typedef COLORREF (WINAPI *pfnSetTextColor)(HDC,COLORREF);
static pfnSetTextColor RealSetTextColor = NULL;
typedef HGDIOBJ (WINAPI *pfnSelectObject)(HDC,HGDIOBJ);
static pfnSelectObject RealSelectObject = NULL;
typedef BOOL (WINAPI *pfnBitBlt)(HDC,int,int,int,int,HDC,int,int,int,int,DWORD);
static pfnBitBlt RealBitBlt = NULL;
typedef BOOL (WINAPI *pfnStretchBlt)(HDC,int,int,int,int,HDC,int,int,int,int,DWORD);
static pfnStretchBlt RealStretchBlt = NULL;

/* current font metrics cached for text logging */
static LOGFONTA g_curFont;
static int g_curFontSize = 0;
static HFONT g_curFontObj = NULL;

static char* decode_cp(const unsigned char* s, int len, UINT cp, char* out, int outcap) {
    int wlen;
    WCHAR* wbuf = (WCHAR*)LocalAlloc(LPTR, (len + 1) * sizeof(WCHAR));
    if (!wbuf) return NULL;
    wlen = MultiByteToWideChar(cp, 0, (LPCCH)s, len, wbuf, (len + 1));
    if (wlen > 0) {
        int olen = WideCharToMultiByte(CP_UTF8, 0, wbuf, wlen, out, outcap, NULL, NULL);
        out[olen] = 0;
    } else {
        out[0] = 0;
    }
    LocalFree(wbuf);
    return out;
}

/* ---- my hooks ---- */
static HFONT WINAPI MyCFA(const LOGFONTA* lplf) {
    HFONT r = RealCFA ? RealCFA(lplf) : NULL;
    Logf("[CFA] face=\"%s\" h=%d weight=%d charset=%d quality=%d",
        lplf->lfFaceName, lplf->lfHeight, lplf->lfWeight,
        lplf->lfCharSet, lplf->lfQuality);
    return r;
}

static BOOL WINAPI MySelectObject(HDC hdc, HGDIOBJ hgdiobj) {
    g_curFontObj = (HFONT)hgdiobj;
    HGDIOBJ r = RealSelectObject ? RealSelectObject(hdc, hgdiobj) : NULL;
    return (BOOL)r;
}

static COLORREF WINAPI MySetTextColor(HDC hdc, COLORREF cr) {
    COLORREF r = RealSetTextColor ? RealSetTextColor(hdc, cr) : cr;
    return r;
}

static BOOL WINAPI MyTextOutA(HDC hdc, int x, int y, LPCSTR lpString, int c) {
    char utf932[512] = {0};
    char utf936[512] = {0};
    const unsigned char* s = (const unsigned char*)lpString;
    decode_cp(s, c, 932, utf932, sizeof(utf932)-1);
    decode_cp(s, c, 936, utf936, sizeof(utf936)-1);

    /* hex dump head + decoded strings */
    char hex[256] = {0}; int hl = 0;
    for (int i = 0; i < c && i < 32; i++)
        hl += _snprintf(hex+hl, sizeof(hex)-hl, "%02X ", s[i]);

    Logf("[TextOutA] x=%d y=%d len=%d hexhead=\"%s\" cp932=\"%s\" cp936=\"%s\"",
        x, y, c, hex, utf932, utf936);
    return RealTextOutA ? RealTextOutA(hdc, x, y, lpString, c) : FALSE;
}

static BOOL WINAPI MyExtTextOutA(HDC hdc, int x, int y, UINT opts, const RECT* lpRECT,
                                  LPCSTR lpString, WORD c, const INT* lpDx) {
    char utf932[512]={0}, utf936[512]={0};
    const unsigned char* s = (const unsigned char*)lpString;
    decode_cp(s, (int)c, 932, utf932, sizeof(utf932)-1);
    decode_cp(s, (int)c, 936, utf936, sizeof(utf936)-1);
    char hex[256]={0}; int hl=0;
    for (int i=0;i<c&&i<32;i++) hl += _snprintf(hex+hl,sizeof(hex)-hl,"%02X ",s[i]);
    Logf("[ExtTextOutA] x=%d y=%d len=%d opts=%u hexhead=\"%s\" cp932=\"%s\" cp936=\"%s\"",
        x,y,c,opts,hex,utf932,utf936);
    return RealExtTextOutA ? RealExtTextOutA(hdc,x,y,opts,lpRECT,lpString,c,lpDx) : FALSE;
}

static BOOL WINAPI MyBitBlt(HDC hdc,int x,int y,int cx,int cy,HDC hdcDst,int x1,int y1,int cx1,int cy1,DWORD rop) {
    Logf("[BitBlt] dst=%p src=%p x=%d y=%d cx=%d cy=%d rop=%08X",
        hdc,hdcDst,x,y,cx,cy,rop);
    return RealBitBlt ? RealBitBlt(hdc,x,y,cx,cy,hdcDst,x1,y1,cx1,cy1,rop) : FALSE;
}

static BOOL WINAPI MyStretchBlt(HDC hdc,int x,int y,int cx,int cy,HDC hdcDst,int x1,int y1,int cx1,int cy1,DWORD rop) {
    Logf("[StretchBlt] dst=%p src=%p x=%d y=%d %dx%d <- %d,%d %dx%d rop=%08X",
        hdc,hdcDst,x,y,cx,cy,x1,y1,cx1,cy1,rop);
    return RealStretchBlt ? RealStretchBlt(hdc,x,y,cx,cy,hdcDst,x1,y1,cx1,cy1,rop) : FALSE;
}

/* ---- IAT patch ---- */
static void PatchIAT(const char* dllName, const char* procName, void* newFunc) {
    HMODULE hMod = GetModuleHandleA(NULL);
    if (!hMod) return;
    IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)hMod;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return;
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)((BYTE*)hMod + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return;
    DWORD impRva = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;
    if (!impRva) return;
    IMAGE_IMPORT_DESCRIPTOR* imp = (IMAGE_IMPORT_DESCRIPTOR*)((BYTE*)hMod + impRva);
    for (; imp->Name; imp++) {
        const char* name = (const char*)((BYTE*)hMod + imp->Name);
        if (_stricmp(name, dllName) != 0) continue;
        IMAGE_THUNK_DATA* oft = (IMAGE_THUNK_DATA*)((BYTE*)hMod + imp->OriginalFirstThunk);
        IMAGE_THUNK_DATA* ft  = (IMAGE_THUNK_DATA*)((BYTE*)hMod + imp->FirstThunk);
        if (!oft) oft = ft;
        for (; oft->u1.AddressOfData; oft++, ft++) {
            if (IMAGE_SNAP_BY_ORDINAL(oft->u1.Ordinal)) continue;
            IMAGE_IMPORT_BY_NAME* ibn = (IMAGE_IMPORT_BY_NAME*)((BYTE*)hMod + oft->u1.AddressOfData);
            if (strcmp((char*)ibn->Name, procName) == 0) {
                DWORD old;
                if (VirtualProtect(&ft->u1.Function, sizeof(void*), PAGE_READWRITE, &old)) {
                    ft->u1.Function = (DWORD_PTR)newFunc;
                    VirtualProtect(&ft->u1.Function, sizeof(void*), old, &old);
                }
                Logf("[IAT] patched %s!%s -> %p", dllName, procName, newFunc);
                return;
            }
        }
    }
    Logf("[IAT] NOT FOUND %s!%s", dllName, procName);
}

BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinst);
        InitializeCriticalSection(&g_logLock);
        LogA("=== rance9_probe attached ===");

        /* load original winmm */
        wchar_t path[MAX_PATH];
        GetModuleFileNameW(hinst, path, MAX_PATH);
        wchar_t* slash = wcsrchr(path, L'\\');
        if (slash) {
            wcscpy_s(slash + 1, MAX_PATH - (slash + 1 - path), L"winmm_orig.dll");
            g_origWinmm = LoadLibraryW(path);
            Logf("[boot] winmm_orig loaded=%d", g_origWinmm ? 1 : 0);
        }

        /* resolve real funcs from system dlls (heads untouched) */
        HMODULE gdi = LoadLibraryA("gdi32.dll");
        if (gdi) {
            RealCFA            = (pfnCFA)GetProcAddress(gdi, "CreateFontIndirectA");
            RealTextOutA       = (pfnTextOutA_t)GetProcAddress(gdi, "TextOutA");
            RealExtTextOutA    = (pfnExtTextOutA_t)GetProcAddress(gdi, "ExtTextOutA");
            RealSetTextColor   = (pfnSetTextColor)GetProcAddress(gdi, "SetTextColor");
            RealSelectObject   = (pfnSelectObject)GetProcAddress(gdi, "SelectObject");
            RealBitBlt         = (pfnBitBlt)GetProcAddress(gdi, "BitBlt");
            RealStretchBlt     = (pfnStretchBlt)GetProcAddress(gdi, "StretchBlt");
        }
        Logf("[boot] GDI resolv: CFA=%p TextOutA=%p ExtTextOut=%p BitBlt=%p Stretch=%p",
            RealCFA, RealTextOutA, RealExtTextOutA, RealBitBlt, RealStretchBlt);

        /* IAT hook (NOT inline) — safe from anti-tamper */
        PatchIAT("GDI32.dll", "CreateFontIndirectA", (void*)MyCFA);
        PatchIAT("GDI32.dll", "TextOutA",            (void*)MyTextOutA);
        PatchIAT("GDI32.dll", "ExtTextOutA",         (void*)MyExtTextOutA);
        PatchIAT("GDI32.dll", "SetTextColor",        (void*)MySetTextColor);
        PatchIAT("GDI32.dll", "SelectObject",        (void*)MySelectObject);
        PatchIAT("GDI32.dll", "BitBlt",              (void*)MyBitBlt);
        PatchIAT("GDI32.dll", "StretchBlt",          (void*)MyStretchBlt);
    }
    return TRUE;
}

/* forward winmm exports so the hijack doesn't break winmm usage */
