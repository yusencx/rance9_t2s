/* rance9_diag.dll — minimal diagnostics: just log DllMain entry.
 * Renamed as winmm.dll, alongside winmm_orig.dll.
 */
#include <windows.h>

static const char* LOG = "<HOME>\\rance9_probe\\diag.log";

BOOL WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinst);
        HANDLE h = CreateFileA(LOG, FILE_APPEND_DATA, FILE_SHARE_READ, NULL,
                               OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (h != INVALID_HANDLE_VALUE) {
            DWORD w;
            const char* msg = "[diag] DLL_PROCESS_ATTACH\r\n";
            WriteFile(h, msg, (DWORD)strlen(msg), &w, NULL);
            CloseHandle(h);
        }
    }
    return TRUE;
}

/* forward winmm exports */
