#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

static wchar_t dir[32768], cmd[65536];

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR args, int show)
{
    wchar_t self[32768];
    GetModuleFileNameW(NULL, self, 32768);

    /* winget starts us through a link: follow it to find python\ and app\ */
    HANDLE h = CreateFileW(self, 0, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        if (!GetFinalPathNameByHandleW(h, dir, 32768, FILE_NAME_NORMALIZED))
            wcscpy(dir, self);
        CloseHandle(h);
    } else {
        wcscpy(dir, self);
    }
    wchar_t *start = wcsncmp(dir, L"\\\\?\\", 4) ? dir : dir + 4;
    wchar_t *slash = wcsrchr(start, L'\\');
    if (slash)
        *slash = 0;

    _snwprintf(cmd, 65535, L"\"%ls\\python\\pythonw.exe\" -X utf8 \"%ls\\app\\app.py\" %ls", start, start, args);

    STARTUPINFOW si = { .cb = sizeof si };
    PROCESS_INFORMATION pi;
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        MessageBoxW(NULL, L"Python is missing next to this program. Unzip the whole folder.", L"CoC Alarmes", MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
