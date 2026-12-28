import os
from pathlib import Path
import re


MSVC = [
    ("alloc_size_type", re.compile(r"\b[\w:<>, ]+?::_Alloc::size_type\b"), "unsigned int"),
    ("stdext_hash_map", re.compile(r"\bstdext::hash_map\b"), "std::unordered_map"),
    ("wide_stringize", re.compile(r'(?<=")L#(\w+)'), r" MODPORT_WIDEN(#\1)"),
    ("wide_stringize", re.compile(r"\bL#(\w+)"), r"MODPORT_WIDEN(#\1)"),
    ("typename_iter", re.compile(r"(?<![\w>])(std::(?:vector|list|map|set)<[^;()]*?\bT\b[^;()]*?>::(?:const_)?iterator)\b"), r"typename \1"),
]


TYPE = r"(?:unsigned\s+int|unsigned|int|long|short|char|bool|uint|[A-Z]\w*Types|size_t)"
FOR = re.compile(r"\bfor\s*\(\s*(%s)\s+(\w+)\s*=" % TYPE)


def mask(text):
    out, i, n = list(text), 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i); j = n if j < 0 else j
            for k in range(i, j): out[k] = " "
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2); j = n if j < 0 else j + 2
            for k in range(i, j):
                if text[k] != "\n": out[k] = " "
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == "\\" else 1
            for k in range(i + 1, min(j, n)): out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


def match(m, i, open_c, close_c):
    depth = 0
    for j in range(i, len(m)):
        if m[j] == open_c: depth += 1
        elif m[j] == close_c:
            depth -= 1
            if depth == 0: return j
    return len(m) - 1


def end_of_statement(m, i):
    while i < len(m) and m[i].isspace(): i += 1
    if i >= len(m): return i
    if m[i] == "{":
        return match(m, i, "{", "}")
    kw = re.match(r"(for|while|if|switch)\b", m[i:])
    if kw:
        p = m.index("(", i)
        e = end_of_statement(m, match(m, p, "(", ")") + 1)
        if kw.group(1) == "if":
            nxt = re.match(r"\s*else\b", m[e + 1:])
            if nxt:
                return end_of_statement(m, e + 1 + nxt.end())
        return e
    depth = 0
    for j in range(i, len(m)):
        if m[j] in "({[": depth += 1
        elif m[j] in ")}]": depth -= 1
        elif m[j] == ";" and depth == 0: return j
    return len(m) - 1


def enclosing_block_end(m, i):
    depth = 0
    for j in range(i - 1, -1, -1):
        if m[j] == "}": depth += 1
        elif m[j] == "{":
            if depth == 0:
                return match(m, j, "{", "}")
            depth -= 1
    return len(m) - 1


def for_scope(text):
    m = mask(text)
    hoists = []
    for f in FOR.finditer(m):
        typ, name = f.group(1), f.group(2)
        paren = m.index("(", f.start())
        loop_end = end_of_statement(m, match(m, paren, "(", ")") + 1)
        block_end = enclosing_block_end(m, f.start())
        later = re.search(r"\b%s\b" % re.escape(name), m[loop_end + 1:block_end])
        if not later:
            continue
        pos = loop_end + 1 + later.start()
        before = m[max(0, pos - 80):pos]
        if re.search(r"(%s|\bfor\s*\(\s*%s)\s*$" % (TYPE, TYPE), before):
            continue
        hoists.append((f.start(), typ, name, f, block_end))
    first = {}
    for h in hoists:
        first.setdefault((h[4], h[2]), h[0])
    for start, typ, name, f, block_end in reversed(hoists):
        line_start = text.rfind("\n", 0, start) + 1
        indent = re.match(r"[ \t]*", text[line_start:]).group(0)
        decl_span = (f.start(1), f.end(2))
        decl = f"{indent}{typ} {name};\n" if first[(block_end, name)] == start else ""
        text = text[:line_start] + decl + text[line_start:decl_span[0]] + name + text[decl_span[1]:]
    return text, [h[2] for h in hoists]


RX = [
    (re.compile(r"\bunsigned\s+long\s+int\b(?!\s*long)"), "std::uint32_t"),
    (re.compile(r"\bunsigned\s+long\b(?!\s+(long|double))"), "std::uint32_t"),
    (re.compile(r"\bsigned\s+long\b(?!\s+(long|double))"), "std::int32_t"),
    (re.compile(r"(?<!\blong\s)(?<!\blong)\blong\s+int\b"), "std::int32_t"),
    (re.compile(r"(?<![\w\s]long\s)(?<!\blong\s)\blong\b(?!\s+(long|double))"), "std::int32_t"),
]


def long32(text):
    total = 0
    for rx, rep in RX:
        m = mask(text)
        out, last, n = [], 0, 0
        for hit in rx.finditer(m):
            out.append(text[last:hit.start()]); out.append(rep); last = hit.end(); n += 1
        out.append(text[last:])
        text = "".join(out); total += n
    return text, total


RULES = [
    ("CvGameCoreDLL.h", r"#pragma warning\( disable: 4530 \).*?#define DllExport\s+__declspec\( dllexport \)[^\n]*\n",
     '#include "x2_win32_compat.h"\n#include <vector>\n#include <list>\n#include <map>\n#include <cassert>\n', re.S),
    ("CvGameCoreDLL.h", r"(# include <boost/python/[a-z_]+\.hpp>\n)+\s*namespace python = boost::python;",
     '#include "x2_boost_python.h"\nnamespace python = x2bp;', 0),
    ("CvGameCoreDLL.h", r"typedef unsigned long\s+dword;", "typedef std::uint32_t   dword;", 0),
    ("CvGameCoreDLL.h", r"typedef unsigned __int64 qword;", "typedef std::uint64_t   qword;", 0),
    ("CvGameCoreDLL.h", r"\bNiPoint3::operator", "operator", 0),
    ("CvDLLPythonIFaceBase.h", r"boost::python::object", "python::object", 0),
    ("*", r"^#\s*include\s*<boost/python[^>]*>[^\n]*\n", "", 0),
    ("*", r"^namespace python = boost::python;\n", "", 0),
    ("*", r"\bboost::python::", "python::", 0),
    ("*", r"\bswprintf\(", "x2_swprintf(", 0),
    ("*", r"\b_vsnwprintf\(", "x2_vsnwprintf(", 0),
    ("*", r"\b_vsnprintf\(", "x2_vsnprintf(", 0),
    ("CvString.h", r"x2_swprintf\(w, L\"%S\", s\);", "x2_widen_latin1(w, s, iLen + 1);", 0),
    ("CvString.h", r"sprintf\(s, \"%S\", w\);", "x2_narrow_latin1(s, w, iLen + 1);", 0),
    ("CvGameCoreDLL.cpp", r"^(BOOL APIENTRY DllMain\(.*?\n\}\n)", "#ifdef _WIN32\n\\1#endif\n", re.S),
    ("CvDLLWidgetData.cpp", r"\(\(GetKeyState\(VK_LSHIFT\) & 0x8000\) \|\| \(GetKeyState\(VK_RSHIFT\) & 0x8000\)\)",
     "(gDLL->shiftKey())", 0),
    ("CvInfos.cpp", r"\? (m_pasz\w+\[i\]) : NULL;", r"? \1.c_str() : NULL;", 0),
    ("CvDLLWidgetData.cpp", r"bMinimal \? (GC\.get\w+Info\(\w+\)\.getDescription\(\)) :", r"bMinimal ? CvWString(\1) :", 0),
    ("CvPlot.cpp", r"(pickDummyTag\(m_pFeatureSymbol, mouseX, mouseY\);\n\t\}\n\n\t)return NULL;", r"\1return CvString();", 0),
    ("CvXMLLoadUtility.cpp", r'(LoadGlobalClassInfo\(GC\.getEffectInfo\(\), "CIV4EffectInfos", "Misc", "Civ4EffectInfos/EffectInfos/EffectInfo", false), false\);',
     r"\1, NULL);", 0),
    ("CyUnit.cpp", r"(return m_pUnit \? new Cy\w+\([^;]*\)) : false;", r"\1 : NULL;", 0),
    ("CyUnit.cpp", r"return \(int\) m_pUnit \? ", "return m_pUnit ? ", 0),
    ("CyPlayer.cpp", r"return m_pPlayer \? m_pPlayer->disbandUnit\(bAnnounce\) : NULL;", "if (m_pPlayer) m_pPlayer->disbandUnit(bAnnounce);", 0),
    ("CyPlayer.cpp", r"return m_pPlayer \? (m_pPlayer->get\w+Name\([^;]*\)) : std::wstring\(\);", r"return m_pPlayer ? std::wstring(\1) : std::wstring();", 0),
    ("CvXMLLoadUtility.cpp", r"x2_vsnprintf\( buf, kBufSize-4, format, \(char\*\)\(&format\+1\) \);",
     "va_list args; va_start(args, format); x2_vsnprintf(buf, kBufSize-4, format, args); va_end(args);", 0),
    ("CyRandomInterface.cpp", r"^using namespace boost::python;", "using namespace python;", 0),
    ("FDataStreamBase.h", r"^\tvirtual void\s+(Read|Write)\([^)]*\blong\b[^)]*\)\s*=\s*0;\n", "", 0),
    ("FDataStreamBase.h", r"^(\tvirtual void\s+Write\(float value\) = 0;)",
     "\t\n"
     "\tvoid Write(size_t value) { assert(value <= 0xffffffffu); Write(static_cast<unsigned int>(value)); }\n\\1", 0),
    ("CvPlot.cpp", r'(\t+)iNukeDamage = \(GC\.getDefineINT\("NUKE_UNIT_DAMAGE_BASE"\) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getDefineINT\("NUKE_UNIT_DAMAGE_RAND_1"\), "Nuke Damage 1"\)) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getDefineINT\("NUKE_UNIT_DAMAGE_RAND_2"\), "Nuke Damage 2"\))\);',
     r'\1{\n\1\tconst int iRand2 = \3;\n\1\tconst int iRand1 = \2;\n\1\tiNukeDamage = (GC.getDefineINT("NUKE_UNIT_DAMAGE_BASE") + iRand1 + iRand2);\n\1}', 0),
    ("CvPlot.cpp", r'(\t+)iNukedPopulation = \(\(pLoopCity->getPopulation\(\) \* \(GC\.getDefineINT\("NUKE_POPULATION_DEATH_BASE"\) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getDefineINT\("NUKE_POPULATION_DEATH_RAND_1"\), "Population Nuked 1"\)) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getDefineINT\("NUKE_POPULATION_DEATH_RAND_2"\), "Population Nuked 2"\))\)\) / 100\);',
     r'\1{\n\1\tconst int iRand1 = \2;\n\1\tconst int iRand2 = \3;\n\1\tiNukedPopulation = ((pLoopCity->getPopulation() * (GC.getDefineINT("NUKE_POPULATION_DEATH_BASE") + iRand1 + iRand2)) / 100);\n\1}', 0),
    ("CvPlayer.cpp", r'(\t+)iGold = GC\.getGoodyInfo\(eGoody\)\.getGold\(\) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getGoodyInfo\(eGoody\)\.getGoldRand1\(\), "Goody Gold 1"\)) \+ (GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getGoodyInfo\(eGoody\)\.getGoldRand2\(\), "Goody Gold 2"\));',
     r'\1{\n\1\tconst int iRand2 = \3;\n\1\tconst int iRand1 = \2;\n\1\tiGold = GC.getGoodyInfo(eGoody).getGold() + iRand1 + iRand2;\n\1}', 0),
    ("CvPlayerAI.cpp", r'(\t+)AI_setAttackOddsChange\(GC\.getLeaderHeadInfo\(getPersonalityType\(\)\)\.getBaseAttackOddsChange\(\) \+\n\t+(GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getLeaderHeadInfo\(getPersonalityType\(\)\)\.getAttackOddsChangeRand\(\), "AI Attack Odds Change #1"\)) \+\n\t+(GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getLeaderHeadInfo\(getPersonalityType\(\)\)\.getAttackOddsChangeRand\(\), "AI Attack Odds Change #2"\))\);',
     r'\1{\n\1\tconst int iRand2 = \3;\n\1\tconst int iRand1 = \2;\n\1\tAI_setAttackOddsChange(GC.getLeaderHeadInfo(getPersonalityType()).getBaseAttackOddsChange() + iRand1 + iRand2);\n\1}', 0),
    ("CvMap.cpp", r'(\t+)pTestPlot = plotSorenINLINE\((GC\.getGameINLINE\(\)\.getSorenRandNum\(getGridWidthINLINE\(\), "Rand Plot Width"\)), (GC\.getGameINLINE\(\)\.getSorenRandNum\(getGridHeightINLINE\(\), "Rand Plot Height"\))\);',
     r'\1{\n\1\tconst int iRandY = \3;\n\1\tconst int iRandX = \2;\n\1\tpTestPlot = plotSorenINLINE(iRandX, iRandY);\n\1}', 0),
    ("CvUnit.cpp", r'(\t+)if \((GC\.getGameINLINE\(\)\.getSorenRandNum\(airBombCurrRate\(\), "Air Bomb - Offense"\)) >=\n\t+(GC\.getGameINLINE\(\)\.getSorenRandNum\(GC\.getImprovementInfo\(pPlot->getImprovementType\(\)\)\.getAirBombDefense\(\), "Air Bomb - Defense"\))\)',
     r'\1\n\1const int iDefenseRand = \3;\n\1const int iOffenseRand = \2;\n\1if (iOffenseRand >= iDefenseRand)', 0),
    ("CvGameCoreDLL.h", r'(#include "x2_win32_compat.h"[^\n]*\n)',
     r'\1#include "x2_x87.h"\n', 0),
    ("CvPlot.cpp", r'float theta = atan2\(\(float\) crossProduct, \(float\) dotProduct\);',
     r'const long double theta = x2x87::fpatan(crossProduct, dotProduct);', 0),
    ("CvGameCoreUtils.cpp", r'\(\(float\)getBinomialCoefficient\(([^;]+?)\)\) \* pow\((\(\(\(float\)i\w+Odds\) / GC\.getDefineINT\("COMBAT_DIE_SIDES"\)\)), ([^;]+?)\) \* pow\((\(1\.0f - \(\(\(float\)i\w+Odds\) / GC\.getDefineINT\("COMBAT_DIE_SIDES"\)\)\)), ([^;]+?)\);',
     r'x2x87::binomial_term(getBinomialCoefficient(\1), x2x87::pow_int(\2, \3), x2x87::pow_int(\4, \5));', 0),
    ("FFreeListTrashArray.h", r"(class FFreeListTrashArray : public FFreeListArrayBase<T>\n\{\n)public:",
     "\\1protected:\n"
     "\tusing FFreeListArrayBase<T>::m_iNumSlots;\n\tusing FFreeListArrayBase<T>::m_iLastIndex;\n"
     "\tusing FFreeListArrayBase<T>::m_iFreeListHead;\n\tusing FFreeListArrayBase<T>::m_iFreeListCount;\n"
     "public:\n\tusing FFreeListArrayBase<T>::getCount;\n\tusing FFreeListArrayBase<T>::getIndexAfterLast;\n", 0),
    ("*", r"##(\w+)##(?=[^\w#])", r"##\1", 0),
]


BINDING_REMOVALS = [
    ("CyInfoInterface3.cpp", "CvEventInfo", '.def("getNumUnits", &CvEventTriggerInfo::getNumUnits, "int ()")'),
]

FUNC_RULES = [
    ("CvUnit.cpp", "CvCity* CvUnit::getUpgradeCity(UnitTypes eUnit,", r"return false;", "return NULL;"),
]


def _func_rules(out, log):
    for f, head, rx, rep in FUNC_RULES:
        p = os.path.join(out, f); t = Path(p).read_text(encoding="latin-1")
        s = t.find(head)
        if s < 0:
            log(f"no match {f}: {head}"); continue
        e = t.find("\n}\n", s)
        body, n = re.subn(rx, rep, t[s:e])
        Path(p).write_text(t[:s] + body + t[e:], encoding="latin-1"); log(f"{f}: {head} {n}x {rx}")
    for f, cls, line in BINDING_REMOVALS:
        p = os.path.join(out, f); t = Path(p).read_text(encoding="latin-1")
        s = t.find(f"python::class_<{cls},")
        e = t.find(";", s) if s >= 0 else -1
        i = t.find(line, s, e) if s >= 0 else -1
        if i < 0:
            log(f"no match {f}: {cls} {line[:40]}"); continue
        Path(p).write_text(t[:i] + t[i + len(line):], encoding="latin-1")
        log(f"{f}: removed {cls} {line[:50]}")
    cy = sorted(x for x in os.listdir(out) if re.fullmatch(r"Cy\w+\.h", x))
    inc = "".join(f'#include "{h}"\n' for h in cy)
    for name in sorted(x for x in os.listdir(out) if re.fullmatch(r"Cy\w*Interface\w*\.cpp", x)):
        p = os.path.join(out, name); t = Path(p).read_text(encoding="latin-1")
        if inc in t: continue
        m = re.search(r'^#include "CvGameCoreDLL.h"\n', t, re.M)
        if m:
            t = t[:m.end()] + "\n" + inc + t[m.end():]
            Path(p).write_text(t, encoding="latin-1")


def _files(out, f):
    if f != "*":
        return [f]
    return sorted(x for x in os.listdir(out) if x.endswith((".cpp", ".h", ".inl")))


def apply(out, log=print):
    _func_rules(out, log)
    for f, rx, rep, flags in RULES:
        total = 0
        for name in _files(out, f):
            p = os.path.join(out, name)
            if not os.path.exists(p):
                log(f"skip {name}: missing"); continue
            t = Path(p).read_text(encoding="latin-1")
            t2, n = re.subn(rx, rep, t, flags=flags | re.M)
            if n:
                Path(p).write_text(t2, encoding="latin-1"); total += n
                if f != "*":
                    log(f"{name}: {n}x {rx[:50]}")
        if f == "*" and total:
            log(f"*: {total}x {rx[:50]}")
        if not total:
            log(f"no match {f}: {rx[:50]}")
