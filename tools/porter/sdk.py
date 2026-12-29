import hashlib
from pathlib import Path, PureWindowsPath
import re
import subprocess
import xml.etree.ElementTree as ET

from . import adapt, settings


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(actual, expected, what):
    if actual != expected:
        raise ValueError(f"{what}: expected {expected}, got {actual}")


def input_files(source, port):
    require(adapt.source_digest(source, (".cpp", ".h", ".inl")), port["sdk"], "mod SDK")
    names = {p.name for p in source.iterdir() if p.suffix in (".cpp", ".h", ".inl")}
    if "vcproj" in port:
        project = source / "CvGameCoreDLL.vcproj"
        require(digest(project), port["vcproj"], "Visual C++ project")
        root = ET.parse(project).getroot()
        if root.tag != "VisualStudioProject" or root.get("Name") != "CvGameCoreDLL" or "makefile" in port:
            raise ValueError("unrecognized GameCore project")
        units = set()
        for item in root.iter("File"):
            path = PureWindowsPath(item.get("RelativePath", ""))
            if path.suffix.lower() != ".cpp":
                continue
            if (len(path.parts) != 1 or path.name in units or path.name not in names or
                    any("ExcludedFromBuild" in c.attrib for c in item.iter("FileConfiguration"))):
                raise ValueError(f"unrecognized GameCore translation unit: {path}")
            units.add(path.name)
        units.discard("_precompile.cpp")
        if not units:
            raise ValueError("empty GameCore project")
        return {f for f in names if not f.endswith(".cpp")} | units
    if "makefile" not in port:
        return names
    makefile = source / "Makefile"
    require(digest(makefile), port["makefile"], "release project")
    objects, = re.findall(r"^Final_Release_OBJS = (.+)$", makefile.read_text(encoding="latin1"), re.M)
    units = {Path(obj).stem + ".cpp" for obj in objects.split() if len(Path(obj).parts) == 2}
    units.discard("_precompile.cpp")
    if not units or not units <= names:
        raise ValueError("unrecognized Final_Release translation units")
    return {f for f in names if not f.endswith(".cpp")} | units


def resolve(match):
    mod, base, native = match.groups()
    if mod.split() == base.split():
        return native
    enum = re.search(r"^enum (\w+)\b", base)
    if enum and enum[0] in mod and native == base.replace(enum[0], enum[0] + " : int"):
        return mod.replace(enum[0], enum[0] + " : int")
    for old, new in (('? "+" : ""', '? L"+" : L""'), ("python::enum_<", "x3bp::enum_<")):
        if old in base and old in mod and base.replace(old, new) == native:
            return mod.replace(old, new)
    if adapt.wide_format_literals(base) == native != base:
        return adapt.wide_format_literals(mod)
    if not mod and "CyCity::getOrderFromQueue" in base and "borrow_queue_record(" in native:
        return mod
    raise ValueError("unrecognized overlapping mod and native SDK changes")


def moved_text_calls(mod, base, native):
    calls = re.compile(r'^([ \t]*)(x2_swprintf\((\w+), gDLL->getText\([^;\n]+\)\.GetCString\(\)\);)$', re.M)

    def convert(match):
        indent, statement, buf = match.groups()
        limit = f"(sizeof({buf})/sizeof({buf}[0])-1)"
        return indent + statement.replace("gDLL->getText(", f"gDLL->getTextPrintfLiteral({limit}, ", 1)

    if not calls.search(base) or calls.sub(convert, base) != native:
        return None
    if sorted(m[2] for m in calls.finditer(base)) != sorted(m[2] for m in calls.finditer(mod)):
        return None
    return calls.sub(convert, mod)


def merge(mod, base, native, resolver=resolve):
    if not mod.exists() or (base.exists() and native.exists() and mod.read_bytes() == base.read_bytes()):
        return native.read_text(encoding="utf-8")
    if not base.exists() or not native.exists() or base.read_bytes() == native.read_bytes():
        return mod.read_text(encoding="utf-8")
    delta = subprocess.run(["git", "merge-file", "-p", "--diff3", "-L", "mod", "-L", "base",
                            "-L", "linux", mod, base, native], stdout=subprocess.PIPE, encoding="utf-8")
    if delta.returncode == 0:
        return delta.stdout
    if not 0 < delta.returncode < 127:
        delta.check_returncode()
    try:
        text, changes = re.subn(r"^<<<<<<< mod\n(.*?)^\|{7} base\n(.*?)^=======\n(.*?)^>>>>>>> linux\n",
                                resolver, delta.stdout, flags=re.M | re.S)
        require(changes, delta.returncode, "merge conflict count")
        return text
    except ValueError as exc:
        if resolver is not resolve:
            raise ValueError(f"{mod.name}: {exc}") from exc
        moved = moved_text_calls(mod.read_text(encoding="utf-8"), base.read_text(encoding="utf-8"), native.read_text(encoding="utf-8"))
        if moved is not None:
            return moved
        raise ValueError(f"{mod.name}: {exc}") from exc


MEMORY_API = """#include <unistd.h>
#include <stdexcept>
#include <cstdio>
struct PROCESS_MEMORY_COUNTERS { size_t WorkingSetSize; };
struct MEMORYSTATUSEX { size_t dwLength; size_t ullTotalPhys; };
using DWORDLONG=unsigned long long;
static size_t nativePagesToBytes(size_t count){
 long bytes=sysconf(_SC_PAGESIZE);
 if(bytes<=0||count>SIZE_MAX/size_t(bytes)) throw std::runtime_error("invalid physical page size");
 return count*size_t(bytes);
}
static void GlobalMemoryStatusEx(MEMORYSTATUSEX* mem) {
 long pages=sysconf(_SC_PHYS_PAGES);
 if(pages<1)throw std::runtime_error("cannot read physical memory");
 mem->ullTotalPhys=nativePagesToBytes(size_t(pages));
}
static void nativeCurrentMemory(PROCESS_MEMORY_COUNTERS* result) {
 FILE* stats=fopen("/proc/self/statm","re");
 if(!stats)throw std::runtime_error("cannot open process resident page counts");
 size_t total,rss;
 int items=fscanf(stats,"%zu %zu",&total,&rss);
 fclose(stats);
 if(items!=2)throw std::runtime_error("invalid process memory record");
 result->WorkingSetSize=nativePagesToBytes(rss);
}
"""

VIRTUAL_MEMORY = (
    ("struct MEMORYSTATUSEX { size_t dwLength; size_t ullTotalPhys; };",
     "struct MEMORYSTATUSEX { size_t dwLength; size_t ullTotalPhys; size_t ullTotalVirtual; size_t ullAvailVirtual; };"),
    ("static void GlobalMemoryStatusEx(MEMORYSTATUSEX* mem) {",
     "static size_t nativeMappedMemory();\nstatic bool GlobalMemoryStatusEx(MEMORYSTATUSEX* mem) {"),
    (" mem->ullTotalPhys=nativePagesToBytes(size_t(pages));\n}\n",
     " mem->ullTotalPhys=nativePagesToBytes(size_t(pages));\n mem->ullTotalVirtual=size_t(1)<<47;\n"
     " mem->ullAvailVirtual=mem->ullTotalVirtual-nativeMappedMemory();\n return true;\n}\n"),
)
MAPPED_MEMORY = """static size_t nativeMappedMemory() {
 FILE* stats=fopen("/proc/self/statm","re");
 if(!stats)throw std::runtime_error("cannot open process mapped page counts");
 size_t total;
 int items=fscanf(stats,"%zu",&total);
 fclose(stats);
 if(items!=1)throw std::runtime_error("invalid process memory record");
 return nativePagesToBytes(total);
}
"""


def memory_api(source):
    if "ullTotalVirtual" not in source:
        return MEMORY_API
    api = MEMORY_API
    for old, new in VIRTUAL_MEMORY:
        require(api.count(old), 1, "native memory shim")
        api = api.replace(old, new)
    return api + MAPPED_MEMORY


MODULE_PATH = """namespace {
char modulePath[PATH_MAX+1]{};
const bool haveModulePath=[](){
 Dl_info module{};
 return dladdr(modulePath,&module) && module.dli_fname && realpath(module.dli_fname,modulePath);
}();
}
void CvInitCore::setPathNames()
{
 if (bPathsSet) return;
 char path[PATH_MAX+1];
 ssize_t n=readlink("/proc/self/exe",path,sizeof(path));
 if(n<=0 || size_t(n)>=sizeof(path) || !haveModulePath)
   throw std::runtime_error("Cannot determine the native process and module locations");
 path[n]=0;
 const auto split=[](const char* value,CvString& dir,CvString& base){
   const char* slash=strrchr(value,'/');
   if(!slash || !slash[1]) throw std::runtime_error("No directory or basename in module path");
   dir.assign(value, slash==value ? 1 : slash-value);
   base=slash+1;
 };
 split(path,exePath,exeName);
 split(modulePath,dllPath,dllName);
 bPathsSet=true;
}
"""


def platform_source(path, text):
    def varargs(match):
        call, parameter = match.groups()
        return f"va_list x5args; va_start(x5args, {parameter}); {call}x5args); va_end(x5args);"

    text = re.sub(r"(x2_vsnprintf\([^;\n]+?,\s*)\(char\*\)\s*\(&([a-zA-Z_]\w*)\s*\+\s*1\s*\)\s*\);",
                  varargs, text)
    if '#include "ximage.h"' in text:
        start = text.index('#include "ximage.h"')
        end = text.index("// BUG - MapFinder - end", start)
        signature = re.search(r"bool CvGame::takeJPEGScreenShot\(std::string (\w+)\) const", text[start:end])
        if not signature:
            raise ValueError("unrecognized optional JPEG capture interface")
        text = text[:start] + "#include <dlfcn.h>\n" + signature[0] + """
{
 using Capture=int(*)(const char*,size_t);
 auto save=reinterpret_cast<Capture>(dlsym(RTLD_DEFAULT,"x5_game_capture_jpeg_v1"));
 if(!save) { std::fputs("No host viewport JPEG callback available\\n", stderr); return false; }
 return save(""" + signature[1] + ".data(), " + signature[1] + ".size())==1;\n}\n" + text[end:]

    text = re.sub(r"([+*/-]?=\s*)(min|max)(\()", r"\1std::\2\3", text)
    text = re.sub(r"(\.insert\(\s*)pair\s*<", r"\1std::pair<", text)
    text = re.sub(r"(?m)^([ \t]*)return m_pGame \? m_pGame->isGreatPersonBorn\(CvWString\((\w+)\)\)",
                  r"\1CvWString personName(\2);\n\1return m_pGame ? m_pGame->isGreatPersonBorn(personName)", text)
    if "#include <psapi.h>\n\n#ifdef MEMORY_TRACKING" in text:
        text = text.replace("#include <psapi.h>\n\n#ifdef MEMORY_TRACKING",
                            "#ifdef MEMORY_TRACKING\n#include <psapi.h>")
    elif "#include <psapi.h>" in text:
        text = text.replace("#include <psapi.h>", "#include <Psapi.h>")
    if "#include <Psapi.h>" in text:
        text = text.replace("#include <Psapi.h>", memory_api(text))
        text = re.sub(r"GetProcessMemoryInfo\(\s*GetCurrentProcess\(\),\s*&(\w+),\s*sizeof\(\1\)\);",
                      r"nativeCurrentMemory(&\1);", text)
        text = text.replace("%d used vs %d target", "%zu used vs %u target")
    text = re.sub(r"using namespace std;\s*typedef list<", "typedef std::list<", text)
    text = re.sub(r"(?m)^(\s*)if\s*\(\s*isCityNameValid\(CvWString\((\w+)\),",
                  r"\1CvWString candidateName(\2);\1if (isCityNameValid(candidateName,", text)
    if path.suffix in {".cpp", ".h", ".inl"}:
        text = re.sub(r"(?<![:\w])(?:std::)?hash_map(?=\s*<)", "stdext::hash_map", text)
    if "extern HANDLE dllModule;" in text and "void CvInitCore::setPathNames()" in text:
        start = text.index("extern HANDLE dllModule;")
        end = text.index("// BUG - EXE/DLL Paths - end", start)
        text = text[:start] + MODULE_PATH + text[end:]
        text = text.replace("#include <shlobj.h>",
                            "#include <dlfcn.h>\n#include <unistd.h>\n#include <limits.h>\n#include <stdexcept>")
    return adapt.adapt_source(path.name, text)


def utility_slot(files, declaration):
    header = "CvDLLUtilityIFaceBase.h"
    last = "\n};\n\n#endif"
    require(files[header].count(last), 1, "end of SDK utility interface")
    files[header] = files[header].replace(last, "\n\tvirtual " + declaration + " = 0;" + last)


def bind_keyboard(files):
    header = files["CvGlobals.h"]
    if "GetKeyState(" not in header:
        return
    modifiers = {"VK_SHIFT": "shiftKey", "VK_CONTROL": "ctrlKey", "VK_MENU": "altKey"}
    accessors = []
    keys = set()

    def translate(match):
        name, key = match.groups()
        if key in modifiers:
            query = modifiers[key] + "()"
        else:
            token = "KB_" + ("SPACE" if key == "VK_SPACE" else key[1])
            if not re.search(r"\b" + token + r"\b", files["FInputDevice.h"]):
                raise ValueError(f"unknown SDK input code {token}")
            keys.add(token)
            query = f"x5KeyDown(FInputDevice::{token})"
        accessors.append(f"bool CvGlobals::{name}() {{ return gDLL->{query}; }}")
        return f"bool {name}();"

    header = re.sub(
        r"inline bool (\w+)\(\) \{ return \(GetKeyState\((VK_SHIFT|VK_CONTROL|VK_MENU|VK_SPACE|'[A-Z]')\)"
        r" & 0x8000\); \}", translate, header)
    if "GetKeyState(" in header:
        raise ValueError("unrecognized SDK keyboard query")
    files["CvGlobals.h"] = header
    if keys:
        utility_slot(files, "bool x5KeyDown(int inputType)")
        accessors.insert(0, '#include "FInputDevice.h"')
        for token in sorted(keys):
            ordinal = 57 if token == "KB_SPACE" else 13 + ord(token[-1]) - ord("A")
            accessors.append(f'static_assert(FInputDevice::{token} == {ordinal}, "SDK held key ordinal");')
    files["CvGlobals.cpp"] += "\n" + "\n".join(accessors) + "\n"


def bind_mouse(files):
    query = re.compile(r"\(GetAsyncKeyState\(VK_([LR])BUTTON\) & 0x8000\)")
    names = [name for name, text in files.items() if name.endswith(".cpp") and query.search(text)]
    if not names:
        return
    utility_slot(files, "bool x5MouseButtonHeld(int button)")
    for name in names:
        files[name] = query.sub(lambda m: f"gDLL->x5MouseButtonHeld({1 + 'LR'.index(m[1])})", files[name])


def bind_indicator_size(files):
    if "SelfMod.cpp" not in files:
        return
    impl = files["SelfMod.cpp"]
    target = "CvGameInterface.cpp"
    call = "smc::BtS_EXE.patchPlotIndicatorSize();"
    require(files[target].count(call), 1, "plot indicator resize producer")
    start = "PlotIndicatorSize ffBaseSize(48, 96);"
    end = "if (ffBaseSize.equals("
    require(impl.count(start), 1, "plot indicator defaults")
    require(impl.count(end), 1, "plot indicator formula")
    formula = impl.split(start)[1].split(end)[0]
    utility_slot(files, "void x5PlotIndicatorSize(float onScreen, float offScreen)")
    files["SelfMod.h"] = "#pragma once\nvoid x5UpdatePlotIndicatorSize(int height);\n"
    files["SelfMod.cpp"] = """#include "CvGameCoreDLL.h"
#include "SelfMod.h"
#include <algorithm>
#include <cmath>
void x5UpdatePlotIndicatorSize(int m_iScreenHeight) {
    struct { float onScreen, offScreen; } ffBaseSize{48,96};
""" + formula + """
    gDLL->x5PlotIndicatorSize(ffBaseSize.onScreen, ffBaseSize.offScreen);
}
"""
    files[target] = files[target].replace(call, "x5UpdatePlotIndicatorSize(m_iScreenHeight);")


def bind_popup_choices(files):
    buttons = files["CvDLLButtonPopup.cpp"]
    if "pShadowUnits" not in buttons:
        return

    def once(text, old, new):
        require(text.count(old), 1, "popup choice ownership: " + old)
        return text.replace(old, new)

    buttons, count = re.subn(
        r"(?m)^(?:\t// [^\n]*\n)*\tIDInfo\* pShadowUnits = new IDInfo\[aShadowUnits\.size\(\)\];\n"
        r"\tfor \(iUnit = 0; iUnit < \(int\)aShadowUnits\.size\(\); iUnit\+\+\)\n"
        r"\t\{\n\t\tpShadowUnits\[iUnit\] = aShadowUnits\[iUnit\];\n\t\}\n"
        r"\tinfo.setData2\(\(int\)pShadowUnits\);\n\tinfo.setData3\(0\);",
        "\tinfo.unitChoices().swap(aShadowUnits);", buttons)
    require(count, 1, "popup choice array producer")
    buttons = once(buttons, "IDInfo* pShadowUnits = (IDInfo*)info.getData2();",
                   "const auto& choices = info.unitChoices();")
    buttons = once(buttons, "pShadowUnits[iUnit]", "choices.at(iUnit)")
    buttons = once(buttons, "SAFE_DELETE(pShadowUnits);", "")
    require(buttons.count("pShadowUnits"), 0, "unhandled popup pointer use")
    files["CvDLLButtonPopup.cpp"] = buttons
    files["CvPopupInfo.h"] = once(files["CvPopupInfo.h"], "bool m_bPendingDelete;\n};",
        "bool m_bPendingDelete;\n\tstd::vector<IDInfo> m_unitChoices;\npublic:\n"
        "\tstd::vector<IDInfo>& unitChoices() { return m_unitChoices; }\n};")
    impl = once(files["CvPopupInfo.cpp"], "setData1(other.getData1());",
                "m_unitChoices = other.m_unitChoices;\n\tsetData1(other.getData1());")
    files["CvPopupInfo.cpp"] = once(impl, "stream.Read(&m_iData1);",
                                    "m_unitChoices.clear();\n\tstream.Read(&m_iData1);")


def instantiate_xml_loaders(files):
    unit = "CvXMLLoadUtilitySet.cpp"
    signature, = re.findall(r"^template <class T>\n(void CvXMLLoadUtility::LoadGlobalClassInfo\([^\n]*\))$",
                            files[unit], re.M)
    calls = set()
    for name, text in files.items():
        if name != unit and name.endswith(".cpp"):
            calls.update(re.findall(r"(?m)^\s*LoadGlobalClassInfo\(GC\.get(\w+Info)\(\),", text))
    if not calls:
        raise ValueError("no external XML loader instantiations")
    for info in sorted(calls):
        body = re.sub(r"\bT\b", "Cv" + info, signature)
        files[unit] += "\ntemplate " + body + ";\n"


_CPP_TOKEN = re.compile(
    r'''//[^\n]*|/\*[\s\S]*?\*/|(?:u8|[LuU])?"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\w+|->|::|\S''')
_TEXT_CALL = re.compile(r"(?:[fF]ormat|getText\w*|logBBAI|(?:x2_)?s?n?w?printf\w*)")


def text_arguments(tokens):
    stack = []
    for i, t in enumerate(tokens):
        if t in ("(", "[", "{"):
            stack.append([i])
        elif t == "," and stack:
            stack[-1].append(i)
        elif t in (")", "]", "}") and stack:
            parts = stack.pop()
            start = parts[0]
            if t == ")" and start and _TEXT_CALL.fullmatch(tokens[start-1]):
                yield start, [(a+1, b) for a, b in zip(parts, parts[1:] + [i])]


def borrow_format_arguments(source):
    if "CvWStringBuffer" not in source and "%s%s" not in source:
        return source
    spans = [m for m in _CPP_TOKEN.finditer(source) if not m[0].startswith(("//", "/*"))]
    tokens = [m[0] for m in spans]
    candidates = set()
    for i, t in enumerate(tokens):
        if t == "CvWStringBuffer":
            j = i + 1
            while j < len(tokens) and tokens[j] in ("const", "&"):
                j += 1
            if j < len(tokens) and tokens[j].isidentifier():
                candidates.add(tokens[j])
    edits = {}
    for start, args in text_arguments(tokens):
        for a, b in args[1:]:
            if b == a + 1 and tokens[a] in candidates:
                edits[a] = f"CvWStringBuffer::textArgument({tokens[a]})"
        if len(args) == 2 and tokens[start-1] == "Format":
            (a, b), (c, d) = args
            if (tokens[a:b] == ['L"%s%s"'] and tokens[c:c+4] == ["gDLL", "->", "getText", "("]
                    and tokens[d-5:d] == [")", ".", "c_str", "(", ")"]):
                edits[a] = 'L"%s"'
    for i in sorted(edits, reverse=True):
        source = source[:spans[i].start()] + edits[i] + source[spans[i].end():]
    return source


def bind_format_buffers(files):
    header = files["CvString.h"]
    ctor = "\tCvWStringBuffer()\n"
    require(header.count(ctor), 1, "owning wide buffer constructor")
    files["CvString.h"] = header.replace(ctor, """
    CvWStringBuffer(const CvWStringBuffer&) = delete;
    CvWStringBuffer& operator=(const CvWStringBuffer&) = delete;

    static const wchar* textArgument(const CvWStringBuffer& value) {
        return value.m_pBuffer ? value.m_pBuffer : L"";
    }
    static const wchar* textArgument(CvWStringBuffer& value) {
        return textArgument(static_cast<const CvWStringBuffer&>(value));
    }
    template<class T> static T& textArgument(T& value) { return value; }

""" + ctor)
    for name in files:
        if name.endswith((".cpp", ".h", ".inl")):
            files[name] = borrow_format_arguments(files[name])


def bind_enum_types(source, types):
    if re.search(r"(?m)^[ \t]*enum[ \t]+DllExport\b", source) and '#include "x2_win32_compat.h"' not in source:
        source = '#include "x2_win32_compat.h"\n#line 1\n' + source
    for name in sorted(types):
        declaration = r"^[ \t]*enum[ \t]+(?:DllExport[ \t]+)?" + re.escape(name) + r"\b(?!\s*:)"
        source = re.sub(declaration, r"\g<0> : int", source, flags=re.M)
    return source


def bind_enum_casters(files, header, enums):
    known = set(re.findall(r"X3_SDK_INT_ENUM_TYPE\((\w+)\)", files[header]))
    files["CvEnums.h"] = bind_enum_types(files["CvEnums.h"], enums - known)
    for name in sorted(enums - known):
        files[header] += "X3_SDK_INT_ENUM_TYPE(" + name + ")\n"


def bind_readonly(files):
    if not any(".def_readonly(" in v for k, v in files.items() if k.endswith(".cpp")):
        return
    shim = "x2_boost_python.h"
    anchor = "\tclass_& def_readwrite(const char* name, M member) { m_class.def_readwrite(name, member); return *this; }"
    require(files[shim].count(anchor), 1, "Python member binding")
    readonly = ("\ttemplate <class M>\n"
                "\tclass_& def_readonly(const char* name, M member) { m_class.def_readonly(name, member); return *this; }")
    files[shim] = files[shim].replace(anchor, anchor + "\n" + readonly)


def bind_sdk(files, base, reference, port, retail):
    bind_format_buffers(files)
    bind_keyboard(files)
    bind_mouse(files)
    if not settings.bind(files, utility_slot, retail):
        bind_indicator_size(files)
    bind_popup_choices(files)
    if port.get("instantiate_xml"):
        instantiate_xml_loaders(files)
    header = "x3_sdk_int_enum_casters.hpp"
    bindings = "CyEnumsInterface.cpp"
    enums = set(re.findall(r"(?:python|x3bp)::enum_<(\w+)>", files[bindings]))
    if "int" in enums:
        files[bindings] = adapt.integer_flag_sets(files[bindings])
        enums.remove("int")
    for name in files:
        if name.startswith("CyInfoInterface") and name.endswith(".cpp"):
            files[name] = adapt.info_receivers(files[name], files["CvInfos.cpp"])
        if name.endswith(".cpp") and "BOOST_PYTHON_MEMBER_FUNCTION_OVERLOADS" in files[name]:
            files[name] = adapt.default_overloads(files[name], files)
    bind_readonly(files)
    bind_enum_casters(files, header, enums)
    files[bindings] = files[bindings].replace("python::enum_<", "x3bp::enum_<")
    city = "CyCityInterface1.cpp"

    def getter(root):
        line, = [s for s in (root / city).read_text(encoding="utf-8").splitlines() if '.def("getOrderFromQueue",' in s]
        return line

    for name, text in files.items():
        if '.def("getOrderFromQueue", &CyCity::getOrderFromQueue' in text:
            original = getter(base)
            require(text.count(original), 1, name + " order queue binding")
            files[name] = text.replace(original, getter(reference))
