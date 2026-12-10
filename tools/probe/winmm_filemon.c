/* winmm file-monitor probe v3: log font-file opens + fnl reads.
 * Only hooks CreateFileA/W (open path) — no text hooks, minimal risk.
 * Forwards: full 192-export winmm def (same as v2).
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <tlhelp32.h>

static const char *LOG_PATH = "<HOME>\\rance9_probe\\filemon.log";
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
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    _vsnprintf(buf, sizeof(buf) - 1, fmt, ap);
    buf[sizeof(buf) - 1] = 0;
    va_end(ap);
    LogA(buf);
}

typedef HANDLE (WINAPI *pfnCFA)(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
static pfnCFA RealCreateFileA = NULL;
typedef HANDLE (WINAPI *pfnCFW)(LPCWSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
static pfnCFW RealCreateFileW = NULL;

static int InterestingA(const char *p) {
    if (!p) return 0;
    return (strstr(p, ".fnl") || strstr(p, ".FNL") || strstr(p, "Font") ||
            strstr(p, ".ttf") || strstr(p, ".ttc") || strstr(p, ".otf") ||
            strstr(p, ".ain") || strstr(p, ".AIN")) ? 1 : 0;
}
static int InterestingW(const wchar_t *p) {
    if (!p) return 0;
    return (wcsstr(p, L".fnl") || wcsstr(p, L".FNL") || wcsstr(p, L"Font") ||
            wcsstr(p, L".ttf") || wcsstr(p, L".ttc") || wcsstr(p, L".otf") ||
            wcsstr(p, L".ain") || wcsstr(p, L".AIN")) ? 1 : 0;
}

static HANDLE WINAPI MyCreateFileA(LPCSTR fn, DWORD da, DWORD sm,
        LPSECURITY_ATTRIBUTES sa, DWORD cd, DWORD fa, HANDLE tf) {
    HANDLE r = RealCreateFileA ? RealCreateFileA(fn, da, sm, sa, cd, fa, tf)
                               : INVALID_HANDLE_VALUE;
    if (InterestingA(fn)) Logf("[openA] %s -> %p", fn ? fn : "(null)", r);
    return r;
}
static HANDLE WINAPI MyCreateFileW(LPCWSTR fn, DWORD da, DWORD sm,
        LPSECURITY_ATTRIBUTES sa, DWORD cd, DWORD fa, HANDLE tf) {
    HANDLE r = RealCreateFileW ? RealCreateFileW(fn, da, sm, sa, cd, fa, tf)
                               : INVALID_HANDLE_VALUE;
    if (InterestingW(fn)) {
        char mb[600];
        WideCharToMultiByte(CP_UTF8, 0, fn, -1, mb, sizeof(mb) - 1, NULL, NULL);
        mb[sizeof(mb) - 1] = 0;
        Logf("[openW] %s -> %p", mb, r);
    }
    return r;
}

static int PatchIATInModule(HMODULE hMod, const char *dll, const char *proc, void *fn) {
    IMAGE_DOS_HEADER *dos;
    IMAGE_NT_HEADERS *nt;
    DWORD impRva;
    IMAGE_IMPORT_DESCRIPTOR *imp;
    if (!hMod) return 0;
    dos = (IMAGE_DOS_HEADER *)hMod;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return 0;
    nt = (IMAGE_NT_HEADERS *)((BYTE *)hMod + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return 0;
    impRva = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;
    if (!impRva) return 0;
    imp = (IMAGE_IMPORT_DESCRIPTOR *)((BYTE *)hMod + impRva);
    for (; imp->Name; imp++) {
        const char *name = (const char *)((BYTE *)hMod + imp->Name);
        IMAGE_THUNK_DATA *oft, *ft;
        if (_stricmp(name, dll) != 0) continue;
        oft = imp->OriginalFirstThunk
              ? (IMAGE_THUNK_DATA *)((BYTE *)hMod + imp->OriginalFirstThunk) : NULL;
        ft = (IMAGE_THUNK_DATA *)((BYTE *)hMod + imp->FirstThunk);
        if (!oft) oft = ft;
        if (!ft) return 0;
        for (; oft->u1.AddressOfData; oft++, ft++) {
            IMAGE_IMPORT_BY_NAME *ibn;
            if (IMAGE_SNAP_BY_ORDINAL(oft->u1.Ordinal)) continue;
            ibn = (IMAGE_IMPORT_BY_NAME *)((BYTE *)hMod + oft->u1.AddressOfData);
            if (strcmp((char *)ibn->Name, proc) == 0) {
                DWORD old;
                if (VirtualProtect(&ft->u1.Function, sizeof(void *), PAGE_READWRITE, &old)) {
                    ft->u1.Function = (DWORD_PTR)fn;
                    VirtualProtect(&ft->u1.Function, sizeof(void *), old, &old);
                    return 1;
                }
                return 0;
            }
        }
    }
    return 0;
}

static DWORD WINAPI InitThread(LPVOID u) {
    HANDLE snap;
    MODULEENTRY32W me;
    int nA = 0, nW = 0, nMod = 0;
    (void)u;
    Sleep(800);
    snap = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32,
                                    GetCurrentProcessId());
    if (snap == INVALID_HANDLE_VALUE) { LogA("[IAT] snap fail"); return 0; }
    memset(&me, 0, sizeof(me));
    me.dwSize = sizeof(me);
    if (Module32FirstW(snap, &me)) {
        do {
            nMod++;
            nA += PatchIATInModule(me.hModule, "KERNEL32.dll", "CreateFileA", (void *)MyCreateFileA);
            nW += PatchIATInModule(me.hModule, "KERNEL32.dll", "CreateFileW", (void *)MyCreateFileW);
        } while (Module32NextW(snap, &me));
    }
    CloseHandle(snap);
    Logf("[IAT] modules=%d CFA=%d CFW=%d", nMod, nA, nW);
    LogA("[boot] filemon ready");
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID r2) {
    if (reason == DLL_PROCESS_ATTACH) {
        wchar_t path[MAX_PATH], *slash;
        HMODULE k;
        HANDLE th;
        (void)r2;
        DisableThreadLibraryCalls(hinst);
        InitializeCriticalSection(&g_logLock);
        g_logReady = 1;
        LogA("=== filemon v3 attached ===");
        GetModuleFileNameW(hinst, path, MAX_PATH);
        path[MAX_PATH - 1] = 0;
        slash = wcsrchr(path, L'\\');
        if (slash) {
            wcscpy_s(slash + 1, MAX_PATH - (slash + 1 - path), L"winmm_orig.dll");
            Logf("[boot] orig=%d", LoadLibraryW(path) ? 1 : 0);
        }
        k = LoadLibraryA("kernel32.dll");
        if (k) {
            RealCreateFileA = (pfnCFA)GetProcAddress(k, "CreateFileA");
            RealCreateFileW = (pfnCFW)GetProcAddress(k, "CreateFileW");
        }
        Logf("[boot] resolv A=%p W=%p", RealCreateFileA, RealCreateFileW);
        th = CreateThread(NULL, 0, InitThread, NULL, 0, NULL);
        if (th) CloseHandle(th);
    }
    return TRUE;
}
