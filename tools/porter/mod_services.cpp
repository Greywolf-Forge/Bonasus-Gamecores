#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#include <system_error>
#include <string>
#include <vector>

namespace {
[[noreturn]] void fail(const char *action) {
    throw std::system_error(GetLastError(), std::system_category(), action);
}
}

std::string x5_module_path(bool process) {
    static const char anchor{};
    HMODULE module = nullptr;
    if (!process && !GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
          GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, &anchor, &module)) fail("GetModuleHandleEx");
    std::vector<wchar_t> path(256);
    for (;;) {
        DWORD n = GetModuleFileNameW(module, path.data(), path.size());
        if (!n) fail("GetModuleFileNameW");
        if (n < path.size()) {
            int length = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path.data(), n,
                                             nullptr, 0, nullptr, nullptr);
            if (!length) fail("module path length");
            std::string result(length, '\0');
            if (!WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path.data(), n,
                                     result.data(), length, nullptr, nullptr)) fail("module path");
            return result;
        }
        path.resize(path.size()*2);
    }
}

using Capture = int(*)(const char*, size_t);
Capture x5_host_capture() {
    return reinterpret_cast<Capture>(GetProcAddress(GetModuleHandleW(nullptr), "x5_game_capture_jpeg_v1"));
}

void x5_memory_status(size_t &physical, size_t &total, size_t &free) {
    MEMORYSTATUSEX m{};
    m.dwLength = sizeof(m);
    if (!GlobalMemoryStatusEx(&m)) fail("GlobalMemoryStatusEx");
    physical = m.ullTotalPhys;
    total = m.ullTotalVirtual;
    free = m.ullAvailVirtual;
}

size_t x5_resident_size() {
    PROCESS_MEMORY_COUNTERS counters{};
    if (!GetProcessMemoryInfo(GetCurrentProcess(), &counters, sizeof(counters))) fail("GetProcessMemoryInfo");
    return counters.WorkingSetSize;
}
