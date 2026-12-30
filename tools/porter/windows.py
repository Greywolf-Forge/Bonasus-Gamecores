from pathlib import Path
import re

from . import sdk


def platform_services(inputs):
    core = inputs["CvInitCore.cpp"]
    if b"dladdr(" in core:
        old = sdk.MODULE_PATH.encode()
        if core.count(old) != 1:
            raise ValueError("unexpected module path service")
        method = old[old.index(b"void CvInitCore::setPathNames()"):]
        method = method[:method.index(b" char path[")] + method[method.index(b" const auto split"):]
        method = (method.replace(b"strrchr(value,'/')", b"strrchr(value,'\\\\')")
                        .replace(b"split(path,", b"split(x5_module_path(true).c_str(),")
                        .replace(b"split(modulePath,", b"split(x5_module_path(false).c_str(),"))
        core = core.replace(old, b"std::string x5_module_path(bool);\n" + method)
        inputs["CvInitCore.cpp"] = core.replace(b"#include <dlfcn.h>\n", b"").replace(b"#include <unistd.h>\n", b"")
    game = inputs["CvGame.cpp"]
    if b"dlsym(RTLD_DEFAULT," in game:
        lookup = b'reinterpret_cast<Capture>(dlsym(RTLD_DEFAULT,"x5_game_capture_jpeg_v1"))'
        if game.count(lookup) != 1:
            raise ValueError("unexpected host callback")
        game = game.replace(b"#include <dlfcn.h>\n", b"")
        inputs["CvGame.cpp"] = game.replace(lookup, b"x5_host_capture()").replace(
            b" auto save=x5_host_capture();", b" extern Capture x5_host_capture();\n auto save=x5_host_capture();")
    plot = inputs["CvPlot.cpp"]
    if b"/proc/self/statm" in plot:
        old = sdk.memory_api(plot.decode("latin1")).encode()
        if plot.count(old) != 1:
            raise ValueError("unexpected platform paging service")
        inputs["CvPlot.cpp"] = plot.replace(old, b"""
struct PROCESS_MEMORY_COUNTERS { size_t WorkingSetSize; };
struct MEMORYSTATUSEX { size_t dwLength, ullTotalPhys, ullTotalVirtual, ullAvailVirtual; };
using DWORDLONG=unsigned long long;
void x5_memory_status(size_t&, size_t&, size_t&);
size_t x5_resident_size();
static bool GlobalMemoryStatusEx(MEMORYSTATUSEX* mem) {
 x5_memory_status(mem->ullTotalPhys,mem->ullTotalVirtual,mem->ullAvailVirtual);
 return true;
}
static void nativeCurrentMemory(PROCESS_MEMORY_COUNTERS* result) {
 result->WorkingSetSize=x5_resident_size();
}
""")
    inputs["x5_mod_services.cpp"] = Path(__file__).with_name("mod_services.cpp").read_bytes()


def materialize(inputs, provider):
    header = "x2_win32_compat.h"
    data = inputs[header]
    data = re.sub(rb"^#define (?:__forceinline|__cdecl|__stdcall|_?strn?icmp|_?wcsicmp|_snprintf|_strdup)(?: .*)?\n", b"", data, flags=re.M)
    data = re.sub(rb"^(?:typedef long long +__int64;|inline double _wtof.*)\n", b"", data, flags=re.M)
    inputs[header] = data.replace(b"#define _tcsicmp strcasecmp", b"#define _tcsicmp _stricmp")
    core = "CvGameCoreDLL.cpp"
    if b"X5_RETAIL_HOST" in inputs[core]:
        guarded, count = re.subn(rb"^#ifdef X5_RETAIL_HOST\n[^#]*?BOOL APIENTRY DllMain.*?"
                                 rb"^#endif // real Windows loader callback only$", b"",
                                 inputs[core], flags=re.S | re.M)
    else:
        guarded, count = re.subn(rb"#ifdef _WIN32\nBOOL APIENTRY DllMain.*?\n\}\n#endif", b"",
                                 inputs[core], flags=re.S)
        inputs[core] = guarded
    if count != 1 or b"BOOL APIENTRY DllMain" in guarded:
        raise ValueError("unexpected GameCore lifecycle")
    city = "CvCity.cpp"
    seed_draw = (rb"srand\((7297 \* (?:iSeedX \+ 2909  \* iSeedY|getX\(\) \+ 2909  \* getY\(\)))\);"
                 rb"\n\t+((?:return|int iSeed =) \()rand\(\)")
    data, draws = re.subn(seed_draw, rb"\2x5_city_random_v1(\1)", inputs[city])
    if draws != 1:
        raise ValueError("unexpected city CRT boundary")
    inputs[city] = b'extern "C" int x5_city_random_v1(unsigned);\n' + data
    inputs["x5_provider.cpp"] = provider
