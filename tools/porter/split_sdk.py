from pathlib import Path
import re


INFO_FORWARDERS = {
    "CvInfos.h": '#pragma once\n#include "CvGameCoreDLL.h"\n#include "CvInfo_All.h"\n',
    "CvInfoWater.h": '#pragma once\n#include "CvInfos.h"\n',
}


def convert(active, reference, support, *, utility_slot, enum_casters, readonly, integer_flags, platform_source):
    files = {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(active.iterdir())
        if path.name != "_precompile.cpp"
    }
    files.update({name: (reference / name).read_text(encoding="utf-8") for name in sorted(support)})

    def fix(name, old, new):
        if old not in files[name]:
            raise ValueError(f"{name}: required SDK declaration is missing: {old[:80]}")
        files[name] = files[name].replace(old, new)

    def change(name, pattern, replacement):
        text, count = re.subn(pattern, replacement, files[name], flags=re.M | re.S)
        if not count:
            raise ValueError(f"{name}: unrecognized SDK layout: {pattern[:80]}")
        files[name] = text

    h = "CvGameCoreDLL.h"
    fix(
        h,
        "#include <Windows.h>",
        """#include "x2_win32_compat.h"
#include "x2_x87.h"
#include <numeric>
#include <limits>
#include <array>
#include <cfloat>
#include <memory>
#include <type_traits>
namespace boost {
class noncopyable {
protected:
 noncopyable() = default;
 ~noncopyable() = default;
 noncopyable(const noncopyable&) = delete;
 noncopyable& operator=(const noncopyable&) = delete;
};
}
#define BOOST_STATIC_ASSERT(...) static_assert(__VA_ARGS__)
""",
    )
    for inc in [
        "#include <MMSystem.h>",
        "#include <tchar.h>",
        "#include <hash_map>",
        "#define DllExport   __declspec( dllexport )",
    ]:
        fix(h, inc, "")
    fix(h, '#include "BoostPythonPCH.h"', '#include "x2_boost_python.h"\nnamespace python = x2bp;')
    fix("FDialogTemplate.h", "#include <windows.h>", '#include "x2_win32_compat.h"')
    fix("FAssert.cpp", "#include <tchar.h>", '#include "x2_win32_compat.h"')
    fix("CvMap.cpp", "#include <boost/algorithm/string.hpp>", "")
    change("CvMap.cpp", r"boost::algorithm::to_lower\((\w+)\);", r"for (auto& ch : \1) ch=std::towlower(ch);")
    change(
        "TSCProfiler.cpp",
        r"static __declspec\(naked\).*?\n\}",
        "static unsigned long long RDTSC() { return __builtin_ia32_rdtsc(); }",
    )
    u = "CvDLLUtilityIFaceBase.h"
    ref = (reference / u).read_text(encoding="utf-8")
    files[u] = '#include "text_arguments.hpp"\n' + files[u]
    fix(
        u,
        "virtual CvWString getText(CvWString szIDTag, ...) = 0;",
        re.search(r"virtual std::int32_t getTextTyped.*?\n    \}\n    template.*?\n    \}", ref, re.S)[0],
    )
    for decl in [
        "void x5PlotIndicatorSize(float onScreen, float offScreen)",
        "void x5EngineSetting(const char* name, const char* value)",
        "bool x5KeyDown(int inputType)",
    ]:
        utility_slot(files, decl)
    fix("LinkedList.h", "#pragma once", '#pragma once\n#include "queue_record_lifetime.hpp"')
    fix("LinkedList.h", "virtual ~CLLNode() {}", "virtual ~CLLNode() { x3queue::expire_node(&m_data); }")
    for name, methods in [
        ("CyCityInterface1.cpp", ["canContinueProduction", "getOrderFromQueue"]),
        ("CySelectionGroupInterface.cpp", ["getMissionFromQueue"]),
    ]:
        for meth in methods:
            (line,) = [
                v for v in (reference / name).read_text(encoding="utf-8").splitlines() if '.def("' + meth + '"' in v
            ]
            change(name, r'^[ \t]*\.def\("' + meth + r'",[^\n]+', line)
    for kind in ["OrderData", "MissionData"]:
        fix("CyStructsInterface1.cpp", "python::class_<" + kind + ">", "python::queue_record_class<" + kind + ">")
    g = "CvGlobals.h"
    change(g, r"bool isKeyDown\(int iVirtualKey\) const\n\t\{.*?\n\t\}", "bool isKeyDown(int iVirtualKey) const;")
    files["CvGlobals.cpp"] += """
bool CvGlobals::isKeyDown(int k) const {
 if(k==VK_MENU) return gDLL->altKey();
 if(k==VK_SHIFT) return gDLL->shiftKey();
 if(k==VK_CONTROL) return gDLL->ctrlKey();
 return k>='A' && k<='Z' && gDLL->x5KeyDown(k-'A'+13);
}
"""
    change(
        "CvGlobals.cpp",
        r"namespace\n\{\n\tstd::string GetCurrentDirectory.*?void CvGlobals::testInstallLocation\(\)\n\{.*?\n\}",
        'void CvGlobals::testInstallLocation() { if (gDLL && !gDLL->getExternalModName(true)) throw std::runtime_error("missing mod root"); }',
    )
    s = files["SelfMod.cpp"]
    files["SelfMod.cpp"] = (
        """#include "CvGameCoreDLL.h"
#include "SelfMod.h"
#include "CvGame.h"
#include "CvBugOptions.h"
Civ4BeyondSwordPatches smc::BtS_EXE;
void Civ4BeyondSwordPatches::patchPlotIndicatorSize() {
 int m_iScreenHeight=GC.getGame().getScreenHeight();
 if(m_iScreenHeight <= 0) return;
 struct {float onScreen,offScreen;} ffBaseSize{42,68};
"""
        + s[s.index("bool bAdjustToFoV") : s.index("if (ffBaseSize.equals(")]
        + """
 gDLL->x5PlotIndicatorSize(ffBaseSize.onScreen,ffBaseSize.offScreen);
 m_bPlotIndicatorSizePatched=true;
}
void Civ4BeyondSwordPatches::setHelpTextAreaSize(float width){
 m_fHelpTextAreaWidth=width;
 gDLL->x5EngineSetting("ToolTipWidth",std::to_string(int(width)).c_str());
}
"""
    )
    for name in ["CvEnumMacros.h", "CvEnums.h"]:
        files[name] = re.sub(r"(?m)^enum ([\w#]+)(?=\s*(?:\\\n)?\s*\{)", r"enum \1 : int", files[name])
    for name in list(files):
        if name in support:
            continue
        s = (
            files[name]
            .replace("unsigned __int64", "unsigned long long")
            .replace("std::unordered_map<", "stdext::hash_map<")
        )
        s = re.sub(r"\benum (RandPlotFlags|CallbackDefines)(?=\s*[\{;])", r"enum \1 : int", s)
        s = re.sub(
            r"x2_swprintf\((\w+), gDLL->getText\(",
            r"x2_swprintf(\1, gDLL->getTextPrintfLiteral(std::size(\1)-1, ",
            s,
        )
        files[name] = s
    k = "CyEnumsInterface.cpp"
    enums = set(re.findall(r"(?:python|x3bp)::enum_<(\w+)>", files[k]))
    files[k] = files[k].replace("python::enum_<", "x3bp::enum_<")
    header = "x3_sdk_int_enum_casters.hpp"
    files[header] = files[header].split("X3_SDK_INT_ENUM_TYPE(")[0]
    enum_casters(files, header, enums)
    readonly(files)
    fix("GameBryo.h", "NiPoint3::operator", "operator")
    fix(
        "CvGameCoreDLL.h",
        '#include "x2_boost_python.h"',
        '''#include "TypeChoice.h"
#include "IntegerTraits.h"
#include "CvDefines.h"
class CvXMLLoadUtility;
enum { VK_SHIFT=16,VK_CONTROL=17,VK_MENU=18 };
inline int MulDiv(int a,int b,int c) {
 if(!c) return -1;
 long long p=static_cast<long long>(a)*b;
 long long d=c;
 if(d<0) { d=-d; p=-p; }
 long long result=(p+(p<0?-d/2:d/2))/d;
 return result>INT_MAX || result<INT_MIN ? -1 : int(result);
}
#include "x2_boost_python.h"''',
    )
    fix(header, "X3_SDK_INT_ENUM_TYPE(RiverTypes)", "")
    change("IntegerTraits.h", r"template<>\nstruct integer_limits<std::u?int32_t>\n\{.*?\n\};", "")
    f = "FDataStreamBase.h"
    change(f, r"^\s*virtual void\s+WriteExternal\([^\n]*std::u?int32_t[^\n]+", "")
    change(f, r"\tvoid Write\(std::int32_t value\).*?(?=// <advc.enum> long long)", "")
    fix(f, "__int32", "int")
    change("CvInitCore.h", r"BOOST_STATIC_ASSERT\(sizeof\(CvInitCore\).*?;", "static_assert(sizeof(void*) == 8);")
    change(
        "IntegerConversion.h",
        r"return reinterpret_cast<ToType>\(f\);.*?static ToType _safe<true,false>\(FromType f\)\n\t\{",
        """if constexpr (bPOINTER) return reinterpret_cast<ToType>(f);
        else if constexpr (!bCHECK_LIMITS) return static_cast<ToType>(f);
        else {""",
    )
    fix("IntegerConversion.h", "static FromType safeUpper", "}\n\tstatic FromType safeUpper")
    fix(
        h,
        '#include "TypeChoice.h"\n#include "IntegerTraits.h"\n#include "CvDefines.h"',
        '#include "TypeChoice.h"\n#include "IntegerTraits.h"\n#include "BitUtil.h"\n#include "CvDefines.h"',
    )
    for name in list(files):
        if name not in support:
            files[name] = re.sub(
                r"BOOST_STATIC_ASSERT\(sizeof\((Cv\w+|FVariable)\) == (\d+)(\s*\+ sizeof\(Cv\w+\))?\);",
                r"static_assert(sizeof(void*) != 4 || sizeof(\1) == \2\3);",
                files[name],
            )
    fix("EnumMap.h", "static int const iSTATIC_BYTES =", "static constexpr int iSTATIC_BYTES =")
    fix("EnumTraits.h", "static_cast<enum_traits<E>::compact_t>", "static_cast<typename enum_traits<E>::compact_t>")
    fix("ScaledNum.h", "operator<(uint i)", "operator<(uint u)")
    fix(
        "ScaledNum.h",
        "m_i != scaleForComparison(i));\n\t}\n\tbool operator<=(uint",
        "m_i != scaleForComparison(u));\n\t}\n\tbool operator<=(uint",
    )
    rng = files["CvRandom.h"]
    cut = rng.rindex("template<class ItemType>\n")
    files["CvRandom.h"] = rng[:cut] + "#endif\n"
    fix(h, '#include "ScaledNum.h"', '#include "ScaledNum.h"\n' + rng[cut : rng.rindex("#endif")])
    for k, name, ret, mode, args in [
        ("ScaledNum.h", "_pow", "ScaledNum ", "bSigned", "ScaledNum rExp"),
        ("ScaledNum.h", "_abs", "ScaledNum ", "bSigned", ""),
        ("EnumMap.h", "changeValueUnsafe", "void ", "eOP", "E eKey, V vOperand"),
        ("EnumMap.h", "applyOp", "void ", "eOP", "CompactV& cvValue, CompactV cvOperand"),
        ("EnumMap.h", "isNeutralToDefaultVal", "bool ", "eOP", "CompactV cvOperand"),
        ("EnumMap.h", "_getCompact", "CompactV ", "bCHECK_SIZE", "CompactE ceKey"),
        ("EnumMap.h", "_fill", "void ", "bSTATIC", "CompactV cvValue"),
        ("EnumMap.h", "_memcpy", "static void ", "bSTATIC", "CompactV* pDest, CompactV const* pSource"),
        ("EnumMap.h", "subscript", "V& ", "bVALID", "E eKey"),
    ]:
        files[k] = member_specializations(files[k], name, ret, mode, args)
    e = "EnumMap.h"
    enum_map(files, fix, change)
    fix("LinkedListTraversal.h", ").head()), NULL)", ").head()), nullptr)")
    fix("AgentIterator.h", "!passFilters(*m_pNext)", "!this->passFilters(*m_pNext)")
    change(
        "AgentIterator.h",
        r"static T\* _getBarbarianAgent\(\);.*?\n\t\}\n(?=\};)",
        """static T* _getBarbarianAgent()
    {
        if constexpr(std::is_same_v<T,CvPlayerAI>)
            return (*m_pAgents->getAgentSeqCache<T>(CvAgents::ALL))[BARBARIAN_PLAYER];
        else return (*m_pAgents->getAgentSeqCache<T>(CvAgents::ALL))[BARBARIAN_TEAM];
    }
""",
    )
    c = "CvAgents.h"
    members = []

    def outside(match):
        s = match[1]
        members.append(
            "template<> inline "
            + re.sub(
                r"(\w+)<Cv(\w+)AI>\(",
                r"CvAgents::\1<Cv\2AI>(",
                s.replace("PlayerVector const", "CvAgents::PlayerVector const").replace(
                    "TeamVector const", "CvAgents::TeamVector const"
                ),
            )
        )
        return ""

    change(c, r"\ttemplate<>\n\t((?:Player|Team)Vector const\* .*?\n\t\})", outside)
    fix(c, "\n#endif", "\n" + "\n".join(members) + "\n#endif")
    fix(
        h,
        '/*"(" __FILE__ ")"*/ "@L"',
        '/*"(" __FILE__ ")"*/\n#undef CALL_LOC_STR\n#define CALL_LOC_STR __FILE__ "@L"',
    )
    fix(
        h,
        '#include "x2_x87.h"',
        """#include "x2_x87.h"
#define ARRAYSIZE(a) (sizeof(a)/sizeof((a)[0]))
#define ZeroMemory(p,n) std::memset(p,0,n)
#define TEXT(x) x""",
    )
    fix(
        "IntegerTraits.h",
        "template<>\nstruct integer_limits<int>",
        "template<> struct integer_limits<wchar_t> : integer_limits<unsigned short> {};\ntemplate<>\nstruct integer_limits<int>",
    )
    fix(
        f,
        "virtual void\t\t\tRewind()",
        """void writeCount(size_t count){ if (count>UINT_MAX) throw std::overflow_error("size exceeds stream"); Write(static_cast<unsigned int>(count)); }
 virtual void\t\t\tRewind()""",
    )
    fix(
        "CvPlot.h",
        "MAX_PLOT_NUM > MAX_SHORT || sizeof(CvPlot)",
        "sizeof(void*) == 8 || MAX_PLOT_NUM > MAX_SHORT || sizeof(CvPlot)",
    )
    fix("CvUnit.h", "sizeof(CombatDetails) == 41", "sizeof(CombatDetails) == (sizeof(void*) == 8 ? 42 : 41)")
    for name in ["CvPopupReturn.h", "CvInfo_Misc.h", "FAStarNode.h"]:
        files[name] = re.sub(
            r"BOOST_STATIC_ASSERT\(sizeof\((PopupReturn|CvEffectInfo|FAStarNode)\)",
            r"BOOST_STATIC_ASSERT(sizeof(void*) == 8 || sizeof(\1)",
            files[name],
        )
    fix("CvEventReporter.cpp", '#include "CvEventReporter.h"', '#include "CvEventReporter.h"\n#include "CvUnit.h"')
    fix("CvCity.cpp", "NO_PLAYER, eTeam) > 0 != NULL", "NO_PLAYER, eTeam) != NULL")
    fix(
        "CvGame.cpp",
        "\n\t\tint iCoastBonus = 0;\n\t\tint iOceanBonus = 0;",
        "\n\t\t{\n\t\tint iCoastBonus = 0;\n\t\tint iOceanBonus = 0;",
    )
    fix("CvGame.cpp", "\n\t\tnext_player: continue;", "\n\t\t}\n\t\tnext_player: continue;")
    fix(
        "CvUnitAI.cpp",
        "CvPlot* pTarget;\n\t\t\tint iValue = AI_nukeValue",
        "CvPlot const* pTarget;\n\t\t\tint iValue = AI_nukeValue",
    )
    fix(
        "CvDLLWidgetData.cpp",
        "GC.getInfo(eTech).getDescription() :",
        "CvWString(GC.getInfo(eTech).getDescription()) :",
    )
    change(
        "CvDLLWidgetData.cpp",
        r"(szBuffer.assign\(bMinimal \?\n\s*)(GC\.[^\n]+?\.getDescription\(\)) :",
        r"\1CvWString(\2) :",
    )
    fix("CvPlayer.cpp", "NULL : kMessage.getSound()", "nullptr : kMessage.getSound().c_str()")
    change("CvInfo_Unit.cpp", r"(m_pasz\w+\[i\]) : NULL;", r"\1.c_str() : nullptr;")
    fix("CvString.cpp", 'x2_swprintf(w, L"%S", s);', 'x2_widen_latin1(w, s, strlen(s) + 1);')
    fix("CvString.cpp", 'sprintf(s, "%S", w);', 'x2_narrow_latin1(s, w, wcslen(w) + 1);')
    fix(
        "CvString.h",
        "\tchar& operator[](int i)",
        "\tchar& operator[](uint i) {return std::string::operator[](i);}\n\tchar& operator[](int i)",
    )
    fix("CvXMLLoadUtility.cpp", 'EffectInfo", false, false);', 'EffectInfo", false, nullptr);')
    fix(
        "CvXMLLoadUtilitySet.cpp",
        "template CvXMLLoadUtility::XMLTagPair",
        "template class CvXMLLoadUtility::XMLTagPair",
    )
    for a1, a2 in [
        ("XMLTagPairIterator<InfoMap::", "XMLTagPairIterator<typename InfoMap::"),
        ("XMLTagPairRateIterator<EncodableMap::", "XMLTagPairRateIterator<typename EncodableMap::"),
        ("EncodableMap::enc_map_t innerMap", "typename EncodableMap::enc_map_t innerMap"),
        ("innerMap.nextNonDefaultPair<int>", "innerMap.template nextNonDefaultPair<int>"),
        ("typename kMap::ValueType", "typename InfoMap::ValueType"),
    ]:
        fix("CvXMLLoadUtility.h", a1, a2)
    fix("WarUtilityAspect.h", "mutable UWAIReport&", "UWAIReport&")
    fix("RFChapterScore.cpp", "std::max(0, ::round(", "std::max(0., ::round(")
    fix("RiseFall.cpp", "std::max(::round(civs / 1.51),", "std::max(int(::round(civs / 1.51)),")
    change("RiseFall.cpp", r'("TXT_KEY_RF_POPUP_SCORE\w*",\s*)i \+ 1,', r"\1uint(i + 1),")
    fix("AdvCiv4lerts.cpp", "NULL, pCity->getX(), pCity->getY()));", "0, pCity->getX(), pCity->getY()));")
    for name in ["InvasionGraph.cpp", "WarUtilityAspect.cpp", "ArithmeticUtils.h"]:
        files[name] = re.sub(
            r"(\b(?:kDefender\.m_cityLosses|ourConquestsFromThem\(\)|m_winningPresent|arProgressRatings|kSamples)\.size\(\))",
            r"uint(\1)",
            files[name],
        )
    for name, s in list(files.items()):
        if name in support:
            continue
        if "python::enum_<" in s or "x3bp::enum_<" in s:
            s = s.replace('#include "CvGameCoreDLL.h"', '#include "CvGameCoreDLL.h"\n#include "gc_enums.hpp"')
            if "python::enum_<int>" in s:
                s = re.sub(r'(\.value\("\w+",\s*)CvPlayer::(\w+)\)', r"\1\2)", s)
                s = integer_flags(s)
                s = re.sub(r"(static_cast<X5Flags_PollutionTypes>\()(POLLUTION_\w+)", r"\1CvPlayer::\2", s)
        s = re.sub(r"(python::class_<\w+), boost::noncopyable", r"\1", s)
        files[name] = platform_source(Path(name), s)
    a = "AgentIterator.h"
    where = "class AgentIterator : ExplicitAgentIterator<AgentType, eSTATUS, eRELATION, AgentAIType>\n{"
    fix(
        a,
        where,
        where
        + "\n"
        + "\n".join(
            "using ExplicitAgentIterator<AgentType, eSTATUS, eRELATION, AgentAIType>::" + item + ";"
            for item in ["eCACHE_SUPER", "eCACHE_SUBSETEQ", "m_pAgents", "m_eTeam"]
        ),
    )
    for base in ["RandAgentIteratorBase", "FwdAgentIteratorBase"]:
        where = "friend class " + base + ";"
        fix(
            a,
            where,
            where
            + "\n"
            + "\n".join(
                "using " + base + "::" + item + ";"
                for item in ["m_pNext", "m_pCache", "m_iPos", "m_iCacheSize", "generateNext"]
            ),
        )
    fix(e, "using ListEnumMapBase::endKey;", "public: using ListEnumMapBase::endKey;\nprotected:")
    fix("CvDeal.h", "CvDeal::getSecondPlayer()", "getSecondPlayer()")
    fix(
        "CvPlot.cpp",
        "pickDummyTag(m_pFeatureSymbol, mouseX, mouseY);\n\treturn NULL;",
        "pickDummyTag(m_pFeatureSymbol, mouseX, mouseY);\n\treturn CvString();",
    )
    change(
        "CvUnitAI.cpp",
        r"CvPlot\* pBestTarget = NULL;(?=[\s\S]{1,7000}?int iValue = AI_nukeValue)",
        "CvPlot const* pBestTarget = NULL;",
    )
    fix("StartingPositionIteration.cpp", "std::min(3u, (size_t)", "std::min(3u, (uint)")
    fix(
        "StartingPositionIteration.h",
        "class CitySiteEvaluator;",
        "class CitySiteEvaluator;\nclass NormalizationTarget;",
    )
    fix(
        "StartingPositionIteration.h",
        "friend void StartingPositionIteration::SpaceEvaluator::computeSpaceValue(PlayerTypes);",
        "friend class SpaceEvaluator;",
    )
    fix("TeamPathFinder.h", " = minimumStepCost(1);", " = this->minimumStepCost(1);")
    fix("TrueStarts.cpp", "rAvgFitness / m_truPlayers.size()", "rAvgFitness / uint(m_truPlayers.size())")
    fix(
        "TrueStarts.cpp",
        "rPrecipitation /= arPrecipitationFactors.size()",
        "rPrecipitation /= uint(arPrecipitationFactors.size())",
    )
    fix("RiseFall.cpp", "eligible.size() - index);", "uint(eligible.size() - index));")
    fix("AgentIterator.h", "m_pAgents->get", "m_pAgents->template get")
    change("AgentIterator.h", r"using (\w+AgentIteratorBase)::generateNext;", r"protected: using \1::generateNext;")
    change("AgentIterator.h", r"(?m)^(\s*)generateNext\(\);", r"\1this->generateNext();")
    fix("CvAgents.cpp", "for (std::vector<AgentType*>::iterator", "for (typename std::vector<AgentType*>::iterator")
    fix("KmodPathFinder.h", "OpenList::iterator", "typename OpenList::iterator")
    fix("TeamPathFinder.h", "return m_pEndNode->", "return this->m_pEndNode->")
    fix(
        "TeamPathFinder.cpp",
        "CvTeam const* pWarTarget = NULL, int iMaxPath = -1",
        "CvTeam const* pWarTarget, int iMaxPath",
    )
    fix("TeamPathFinder.cpp", "\tresetNodes();", "\tthis->resetNodes();")
    fix("TeamPathFinder.cpp", "\tm_stepMetric =", "\tthis->m_stepMetric =")
    fix("WarUtilityAspect.h", '#include "UWAI.h"', '#include "CvGamePlay.h"\n#include "UWAI.h"')
    fix("compat_python_registry.cpp", '#include "x2_boost_python.h"', '#include "CvGameCoreDLL.h"')
    files.update(INFO_FORWARDERS)
    fix(
        "FDataStreamBase.h",
        "#define FDATASTREAMBASE_H",
        "#define FDATASTREAMBASE_H\n#define X5_STREAM_WRITE WriteExternal",
    )
    fix("CvAgents.cpp", "std::vector<AgentType*>::iterator pos", "typename std::vector<AgentType*>::iterator pos")
    change("FAStarNode.h", r"\tFAStarNode\(\);\npublic:\n\t/\*(FAStarNode\(\).*?\n\t\})\*/", r"public:\n\t\1")
    fix("CvRandom.h", "int* shuffleExternal(", "inline int* shuffleExternal(")
    files["CvGameTextMgr.cpp"] += """\ntemplate bool CvGameTextMgr::setCommerceChangeHelp(CvWStringBuffer&,
    CvWString const&, CvWString const&, CvWString const&,
    int*, bool, bool, bool);\n"""
    files["CvXMLLoadUtilitySet.cpp"] += """\ntemplate void CvXMLLoadUtility::LoadGlobalClassInfo<CvEffectInfo>(
    std::vector<CvEffectInfo*>&, char const*, char const*, char const*,
    bool, CvCacheObject* (CvDLLUtilityIFaceBase::*)(TCHAR const*));\n"""
    fix(
        "CvDLLEntity.h",
        "void setEntity(CvEntity* pEntity);",
        "void setEntity(CvEntity* pEntity);\n CvEntity* getEntity() const { return m_pEntity; }",
    )
    fix(
        "CvDLLEntity.h",
        "CvUnitEntity* getEntity() {",
        "CvUnitEntity* getUnitEntity() { return getEntity(); }\n CvUnitEntity* getEntity() {",
    )
    fix(
        "CvInitCore.h",
        "DllExport void setVictories(",
        "int getNumVictories() const { return m_iNumVictories; }\n DllExport void setVictories(",
    )
    fix(
        "CvInfo_Asset.h",
        "const FeatureArtPiece &getFeatureArtPiece(int index) const",
        "int getNumArtPieces() const { return int(m_aFeatureArtPieces.size()); }\n const FeatureArtPiece &getFeatureArtPiece(int index) const",
    )
    fix(
        "CvPopupReturn.h",
        "DllExport PopupReturn& operator=",
        "PopupReturn() = default;\n DllExport PopupReturn& operator=",
    )
    fix("CvStructs.h", "CvString m_szIcon;", "CvString m_strIcon;")
    fix("CvPlayer.cpp", ".m_szIcon", ".m_strIcon")
    files[h] += "\nconstexpr EntityEventTypes ENTITY_EVENT_NONE = NO_ENTITYEVENT;\n"
    fix(
        "CvReplayInfo.h",
        "static int minimapPixels(int iMinimapSize);",
        "#define X5_REPLAY_MINIMAP_SIDE 1\n\tstatic int minimapPixels(int iMinimapSize);",
    )
    fix(
        "CvDLLEngineIFaceBase.h",
        "virtual void TriggerEffectExternal(",
        "#define X5_ENGINE_TRIGGER TriggerEffectExternal\n\tvirtual void TriggerEffectExternal(",
    )
    change(
        e,
        r"=\n\t\(EnumMapBase<Derived,E,V,CV,iDEFAULT>::bBIT_BLOCKS && vDEFAULT != 0 \?.*?\(typename EnumMapBase<Derived,E,V,CV,iDEFAULT>::CompactV\)vDEFAULT\);",
        """= []() -> CompactV {
    if constexpr (bBIT_BLOCKS) return vDEFAULT ? std::numeric_limits<BitBlock>::max() : 0u;
    else return static_cast<CompactV>(vDEFAULT);
}();""",
    )
    fix(
        e,
        "FAssert(sizeof(*this) == sizeof(ui));\n\t\treinterpret_cast<EncodeT*>(values())[0] = ui;",
        "static_assert(sizeof(*this) >= sizeof(ui));\n\t\tstd::memcpy(values(), &ui, sizeof(ui));",
    )
    fix(
        e,
        "return reinterpret_cast<EncodeT const*>(values())[0];",
        "EncodeT value;\n\t\tstd::memcpy(&value, values(), sizeof(value));\n\t\treturn value;",
    )
    fix(
        e,
        "template<class Derived, typename E, class V, class CV, int iDEFAULT>\nclass EnumMapBase :",
        """template<class T, class I, class = void> struct x5_encoded_value : std::false_type {};
template<class T, class I> struct x5_encoded_value<T, I, std::void_t<typename T::enc_t>> : std::is_same<typename T::enc_t,I> {};
template<class Derived, typename E, class V, class CV, int iDEFAULT>
class EnumMapBase :""",
    )
    for name in files:
        if name in support:
            continue
        files[name] = re.sub(r"(\.|->)Write\((\w+\.size\(\))\);", r"\1writeCount(\2);", files[name])
        files[name] = re.sub(r"\bsize_t(?=\s+(\w+);\s*\w+->Read\(&\1\);)", "std::uint32_t", files[name])
        files[name] = re.sub(r"\b((?:read|write)\w*<)size_t\b", r"\1std::uint32_t", files[name])
    fix("AIStrengthMemoryMap.cpp", "pStream->Write(uiSize);", "pStream->writeCount(uiSize);")
    change(
        "FDataStreamBase.h",
        r"(unsigned )?int\* iiPair = reinterpret_cast<(?:unsigned )?int\*>\(&lValue\);",
        r"\1int iiPair[2]; std::memcpy(iiPair, &lValue, sizeof(iiPair));",
    )
    change(
        "FDataStreamBase.h",
        r"\*lValue = reinterpret_cast<(?:__int64|unsigned long long)\*>\(iiPair\)\[0\];",
        r"std::memcpy(lValue, iiPair, sizeof(iiPair));",
    )
    change(
        "CvArtFileMgr.cpp",
        r"(CvArtFileMgr& CvArtFileMgr::GetInstance\(\)\n\{\n\s*static CvArtFileMgr g_ArtFileMgr;\n)((?:\tART_INFO_INST\(\w+\);\n)+)",
        r"\2\n\1",
    )
    leader_defaults(files, change)
    external_bindings(files, fix)
    bind_font_ordinals(files)
    fix(
        "CvInitCore.cpp",
        "if (GC.IsGraphicsInitialized())\n\t{\n\t\tfor (int i = 0; i < MAX_CIV_PLAYERS; i++)",
        "if (GC.IsGraphicsInitialized() && CvPlayer::areStaticsInitialized())\n\t{\n\t\tfor (int i = 0; i < MAX_CIV_PLAYERS; i++)",
    )

    return files


def bind_font_ordinals(files):
    getters = set()
    for path, text in files.items():
        if path.startswith("CvInfo") and path.endswith(".h"):
            getters.update(re.findall(r"\bwchar(?:_t)?\s+(\w+)\(\) const\b", text))
    binding = re.compile(r'(\.def\("(\w+)",\s*)&(Cv\w+Info)::\2(,\s*"int \(\)"\))')

    def as_ordinal(match):
        prefix, name, owner, suffix = match.groups()
        if name not in getters:
            return match[0]
        return f"{prefix}[](const {owner}& info) -> int {{ return info.{name}(); }}{suffix}"

    for path in files:
        if path.startswith("CyInfo") and path.endswith(".cpp"):
            files[path] = binding.sub(as_ordinal, files[path])


def enum_map(files, fix, change):
    e = "EnumMap.h"
    change(e, r"\ttemplate<>\n\tvoid processValueChange<CompactV>", "\tvoid processValueChange")
    for name, types, cond in [
        ("_compact", "BitBlock,bool", "return fValue ? integer_limits<BitBlock>::max : 0;"),
        ("_uncompactValue", "bool,BitBlock", "static_assert(!sizeof(ToType));"),
        ("uncompactValue", "bool,BitBlock", "return BitUtil::GetBit(fValue, eKey % BITSIZE(BitBlock));"),
        ("assignVal", "BitBlock,bool", "BitUtil::SetBit(to, eKey % BITSIZE(BitBlock), fValue);"),
    ]:
        a, b2 = types.split(",")
        start = files[e].index(
            "\ttemplate<class ToType, class FromType>\n\tstatic "
            + ("void" if name == "assignVal" else "ToType")
            + " "
            + name
            + "("
        )
        br = files[e].index("{", start)
        close = files[e].index("\n\t}", br)
        end = files[e].index("\n\t}", close + 3) + 3
        files[e] = (
            files[e][:br]
            + "{if constexpr(std::is_same_v<ToType,"
            + a
            + "> && std::is_same_v<FromType,"
            + b2
            + ">) { "
            + cond
            + " } else "
            + files[e][br : close + 3]
            + "\n\t}"
            + files[e][end:]
        )
    files[e] = re.sub(r"derived\(\)\.(\w+)<", r"derived().template \1<", files[e])
    for cls in [
        "ListEnumMap",
        "OfflineListEnumSet",
        "ArrayEnumMap",
        "EnumMap2D",
        "IntegerEncodableMap",
        "LegacyArrayEnumMap",
    ]:
        line = re.search("class " + cls + r" : public ([^\n]+)\n\{", files[e])
        base = line[1]
        uses = files[e][line.end() : files[e].index("\n};", line.end())]
        prefix = "\nprotected:\n"
        for item in "CompactE CompactV Operation BitBlock bBIT_BLOCKS bARITHMETIC vDEFAULT cvDEFAULT OP_ADD OP_DIV OP_MULT OP_ASSIGN OP_TOGGLE OP_UNKNOWN ceEndKey compactKey compactValue uncompactKey uncompactValue endKey cvDummy vDummy derived assignVal safeCast writeVal isNeutralToDefaultVal".split():
            if re.search(r"\b" + item + r"\b", uses):
                prefix += (
                    "using "
                    + ("typename " if item[0].isupper() and not item.startswith("OP_") else "")
                    + base
                    + "::"
                    + item
                    + ";\n"
                )
        prefix += "\npublic:\n"
        for item in "getLength isArithmeticValues isStaticMemory defaultValue getUnsafe setUnsafe".split():
            if re.search(r"\b" + item + r"\b", uses) and not (cls == "ArrayEnumMap" and item == "isStaticMemory"):
                prefix += "using " + base + "::" + item + ";\n"
        prefix += "private:\n"
        fix(e, line[0], line[0] + prefix)
    fix(e, "fill<V,CompactV>(cvValue);", "std::fill_n(m_aValues, m_iSize, cvValue);")
    fix(e, "m_aKeys[eKey] = compactValue(eKey);", "m_aKeys[eKey] = compactKey(eKey);")
    fix(e, "m_iSize = safeCast<short>", "m_iSize = this->template safeCast<short>")
    change(e, r"(?m)^(\s*)growArrayAt<", r"\1this->template growArrayAt<")
    fix(
        e,
        "using IntegerEncodableMapBase::OP_UNKNOWN;",
        "using IntegerEncodableMapBase::OP_UNKNOWN;\nusing IntegerEncodableMapBase::values;",
    )
    fix(e, "return lookupUnsafe<", "return this->template lookupUnsafe<")
    fix(e, "pStream->write(", "pStream->Write(")
    fix(e, "pInner->writeLazyArray<", "pInnerMap->writeLazyArray<")
    fix(e, "is_same_type<ValueType,InnerMap*>", "is_same_type<ValueType,InnerEnumMap*>")
    fix(e, "innerMap.readLazyArray<SizeType,", "innerMap.readLazyArray<InnerSizeType,")
    fix(
        e,
        "is_same_type<ValueType,InnerEncodableMap::enc_t>",
        "is_same_type<ValueType,typename InnerEncodableMap::enc_t>",
    )
    change(e, r"(\.|->)(readArray|writeArray|readLazyArray|writeLazyArray|nextNonDefaultPair)<", r"\1template \2<")
    fix(
        e,
        "class Enum2IntEncMap : public OuterEnumMap\n{",
        "class Enum2IntEncMap : public OuterEnumMap\n{\npublic: using OuterEnumMap::getLength;\nprivate:",
    )
    fix("EnumTraits.h", "typedef int compact_t;", "typedef T compact_t;")
    fix(e, "int /* (Don't want to make EnumMapBase::CompactV public) */", "typename OuterEnumMap::ValueType")
    fix(e, "if (isNeutralToDefaultVal<", "if (this->template isNeutralToDefaultVal<")
    fix(e, "ArrayEnumMapBase::lookup<", "ArrayEnumMapBase::template lookup<")
    fix(
        e,
        "sizeof(V) == sizeof(ValueType)",
        "(sizeof(V) == sizeof(ValueType) || x5_encoded_value<ValueType,V>::value)",
    )


def member_specializations(s, method, param, mode, args):
    marker = "\ttemplate<>\n\t" + param + method + "<"
    i = s.index(marker)
    start = s.rindex("\ttemplate<", 0, i)
    end = i
    cases = []
    while s.startswith(marker, end):
        nxt = s.index(">", end + len(marker))
        val = s[end + len(marker) : nxt]
        par = s[nxt + 2 : s.index(")", nxt)]
        br = s.index("{", nxt)
        fin = s.index("\n\t}", br) + 3
        body = s[br:fin]
        for a, x in zip(par.split(","), args.split(",")):
            if len(a.split()) > 1 and x.strip():
                body = re.sub(r"\b" + a.split()[-1] + r"\b", x.split()[-1], body)
        cases.append(("if constexpr (" + mode + " == " + val + ") " if mode else "") + body)
        end = fin + 1
    original = s[start:i]
    decl = (
        original[: original.index(method)] + method + "(" + args + ")" + (" const" if ") const" in original else "")
    )
    if mode:
        rest = original[original.index("{") :] if "{" in original else ""
        if "return false;" in rest:
            cases.append(rest)
        else:
            cases.append("{static_assert(" + mode + " != " + mode + ");}")
        impl = decl + " {\n" + " else ".join(cases) + "\n}\n"
    else:
        impl = decl + cases[0] + "\n"
    return s[:start] + impl + s[end:]


def leader_defaults(files, change):
    name = "CvInfo_Civilization.cpp"
    decl = files["CvInfo_Civilization.h"]
    fields = decl[
        decl.index("int m_iWonderConstructRand;") : decl.index(
            "static CvXMLLoadUtility* m_pXML;", decl.index("int m_iWonderConstructRand;")
        )
    ]
    fields = re.sub(r"/\*.*?\*/|//[^\n]*", "", fields, flags=re.S)
    values = []
    for row in fields.split(";"):
        row = row.strip()
        if not row:
            continue
        m = re.fullmatch(r"(int|CivicTypes|ReligionTypes|CvString|bool\*|int\*)\s+(m_\w+)", row)
        if not m:
            raise ValueError("unknown XML default member " + row)
        if m[1].endswith("*"):
            if "allocCopy(" + m[2] + ", kOther." + m[2] + "," not in files[name]:
                raise ValueError(row)
        else:
            values.append("    " + m[2] + " = kOther." + m[2] + ";")
    change(
        name,
        r"(CvLeaderHeadInfo::CvLeaderHeadInfo\(CvLeaderHeadInfo const& kOther\))\n\{.*?sizeof\(CvLeaderHeadInfo\) - sizeof\(CvInfoBase\)\);",
        r"\1 : CvLeaderHeadInfo()" + "\n{\n" + "\n".join(values),
    )


def external_bindings(files, fix):
    fix(
        "CvGlobals.h",
        "friend class CvXMLLoadUtility;",
        "friend class CvXMLLoadUtility;\n friend struct X5SdkTables;",
    )
    fix(
        "CvPlayerAI.h",
        "class CvPlayerAI : public CvPlayer\n{",
        "class CvPlayerAI : public CvPlayer\n{\n friend struct X5SdkTables;",
    )
    exports = """#include "x2_win32_compat.h"
#undef DllExport
#define DllExport __attribute__((used,visibility("default")))
#include "CvGameCoreDLL.h"
#include "CvInfos.h"
#include "CvGamePlay.h"
#include "CvGameAI.h"
#include "CvPlayerAI.h"
#include "CvTeamAI.h"
#include "CvPlot.h"
#include "CvMap.h"
#include "CvUnitAI.h"
#include "CvCityAI.h"
#include "CvSelectionGroupAI.h"
#include "CvDeal.h"
#include "CvPopupInfo.h"
#include "CvPopupReturn.h"
#include "CvGameTextMgr.h"
#include "CvReplayInfo.h"
#include "CvDLLWidgetData.h"
#include "CvArtFileMgr.h"
#include "CvXMLLoadUtility.h"

#include "CvDiploParameters.h"
#include "CvMapGenerator.h"
#include "CvArea.h"
using Rows = CLinkList<TradeData>;
struct X5SdkTables {
#define X5_TABLE(Name,Arg) static auto& get##Name(CvGlobals* gc) { return gc->m_pa##Name##Info; }
 DO_FOR_EACH_INFO_TYPE(X5_TABLE)
 X5_TABLE(World, WORLD)
#undef X5_TABLE
 static bool counter(const CvPlayerAI* ai, PlayerTypes p, const Rows* a, const Rows* b, Rows* c, Rows* d, Rows* e, Rows* f) {
    return ai->AI_counterPropose(p,*a,*b,*c,*d,*e,*f);
 }
};
"""
    mapping = {}

    def attach(key, params, expr):
        nonlocal exports
        value = "x5" + key
        if key in mapping:
            raise ValueError(key)
        mapping[key] = value
        exports += 'extern "C" decltype(auto) ' + value + "(" + params + ") { return " + expr + "; }\n"

    def method(cls, name, args="", types="v", call=None, const=True):
        key = "_ZN" + ("K" if const else "") + str(len(cls)) + cls + str(len(name)) + name + "E" + types
        params = ("const " if const else "") + cls + "* s" + (", " + args if args else "")
        attach(key, params, call if call else "s->" + name + "()")

    def gc(name, expr):
        method("CvGlobals", name, call=expr, const=False)

    tables = files["CvEnumMacros.h"].split("#define DO_FOR_EACH_INFO_TYPE(")[0]
    for what in sorted({"World", *re.findall(r"^\s*DO\((\w+),", tables, re.M)}):
        gc("get" + what + "Info", "X5SdkTables::get" + what + "(s)")
        gc("getNum" + what + "Infos", "int(X5SdkTables::get" + what + "(s).size())")
    for field in "MAX_TEAMS MAX_PLAYERS MAX_CIV_TEAMS BARBARIAN_TEAM NUM_CITY_PLOTS BARBARIAN_PLAYER".split():
        gc("get" + field, "int(" + field + ")")
    gc("getNumMainMenus", "s->getNumMainMenuInfos()")
    gc("getMainMenus", "X5SdkTables::getMainMenu(s)")
    gc("getNumFlavorTypes", "s->getNumFlavorTypes()")
    gc("getMap", "s->getMapExternal()")
    gc("getGame", "s->getGameExternal()")
    method("CvGlobals", "getNUM_COMMERCE_TYPES", call="int(NUM_COMMERCE_TYPES)")
    method("CvGlobals", "getNumMissionInfos", call="int(NUM_MISSION_TYPES)")
    method("CvGlobals", "getDefineINT", "char const* key", "PKc", "s->getDefineINT(key)")
    method(
        "CvGlobals", "setDefineFLOAT", "char const* name, float val", "PKcf", "s->setDefineFLOAT(name,val)", False
    )
    for cls, methods, const in [
        (
            "CvMap",
            "getNumAreas getLandPlots getOwnedPlots getTopLatitude getWidthCoords getHeightCoords getBottomLatitude isWrap isWrapX isWrapY",
            False,
        ),
        ("CvGame", "getMapRand getSorenRand getAIAutoPlay getNumGameTurnActive", False),
        (
            "CvGame",
            "getMaxLand getMaxTech getVictory getMaxTurns getNumCities getStartTurn getStartYear getMaxWonders getHandicapType getMaxPopulation getEstimateEndTurn getElapsedGameTurns getWinner",
            True,
        ),
        ("CvPlot", "getNumUnits getPlotType area", True),
        ("CvArea", "isWater", True),
        ("CvCity", "getPopulation isOccupation area", True),
        ("CvTeam", "getNumCities getID isAlive", True),
        (
            "CvPlayer",
            "getPlayerColor getStartingPlot getStateReligion getTotalPopulation getAdvancedStartPoints getGold",
            True,
        ),
        ("CvSelectionGroup", "getLengthMissionQueue getID getOwner", True),
        ("CvUnit", "getGroupID getUnitInfo isPromotionReady movesLeft", True),
    ]:
        for key in methods.split():
            method(cls, key, const=const)
    method("CvMap", "getArea", "int id", "i", "s->getArea(id)", False)
    method("CvMap", "numPlots", call="s->numPlotsExternal()")
    method("CvMap", "plotByIndex", "int id", "i", "s->plotByIndexExternal(id)")
    method("CvPlot", "getArea", call="s->getAreaIdForGreatWall()")
    method("CvPlot", "isCity", "bool imp, TeamTypes t", "b9TeamTypes", "s->isCityExternal(imp,t)")
    method("CvPlot", "nextUnitNode", "CLLNode<IDInfo>* node", "P7CLLNodeI6IDInfoE", "s->nextUnitNode(node)")
    method("CvGame", "isEventActive", "EventTriggerTypes e", "17EventTriggerTypes", "s->isEventActive(e)")
    for k in ["nextDeal", "firstDeal"]:
        method("CvGame", k, "int* i, bool rev", "Pib", "s->" + k + "(i,rev)", False)
    method("CvPlayer", "getUnit", "int id", "i", "s->getUnit(id)")
    for k in ["isHasMet", "isAtWar"]:
        method("CvTeam", k, "TeamTypes e", "9TeamTypes", "s->" + k + "(e)")
    method("CvTeam", "getProjectCount", "ProjectTypes e", "12ProjectTypes", "s->getProjectCount(e)")
    for k in ["getFeatureTech", "getFeatureTime", "isFeatureRemove", "getFeatureProduction"]:
        method("CvBuildInfo", k, "int id", "i", "s->" + k + "(FeatureTypes(id))")
    method("CvActionInfo", "getOriginalIndex", call="s->getSubID()")
    method("CvRandom", "get", "unsigned short n, const char* msg", "tPKc", "s->getExternal(n,msg)", False)
    method("CvSelectionGroup", "headUnitNode", call="const_cast<CvSelectionGroup*>(s)->headUnitNode()")
    method(
        "CvSelectionGroup",
        "nextUnitNode",
        "CLLNode<IDInfo>* node",
        "P7CLLNodeI6IDInfoE",
        "const_cast<CvSelectionGroup*>(s)->nextUnitNode(node)",
    )
    method(
        "CvSelectionGroup",
        "generatePath",
        "const CvPlot* src, const CvPlot* dst, int flags, bool reuse, int* turns",
        "PK6CvPlotS2_ibPi",
        "src && dst && s->generatePath(*src,*dst,MovementFlags(flags),reuse,turns)",
    )
    method(
        "CvUnit",
        "canMoveInto",
        "const CvPlot* plot, bool attack, bool war, bool load",
        "PK6CvPlotbbb",
        "plot && s->canMoveInto(*plot,attack,war,load)",
    )
    method(
        "CvUnit",
        "canJoinGroup",
        "const CvPlot* plot, CvSelectionGroup* group",
        "PK6CvPlotP16CvSelectionGroup",
        "s->canJoinGroup(plot,group)",
    )
    for side in ("First", "Second"):
        method("CvDeal", "get" + side + "Trades", call="&s->get" + side + "List()")
    for k in ["AI_maxGoldTrade", "AI_isWillingToTalk", "AI_maxGoldPerTurnTrade"]:
        method("CvPlayerAI", k, "PlayerTypes p", "11PlayerTypes", "s->" + k + "(p)")
    method(
        "CvPlayerAI", "AI_getAttitude", "PlayerTypes p, bool force", "11PlayerTypesb", "s->AI_getAttitude(p,force)"
    )
    method(
        "CvPlayerAI",
        "AI_considerOffer",
        "PlayerTypes p, const Rows* a, const Rows* b, int n",
        "11PlayerTypesPK9CLinkListI9TradeDataES5_i",
        "const_cast<CvPlayerAI*>(s)->AI_considerOffer(p,*a,*b,n)",
    )
    method(
        "CvPlayerAI",
        "AI_counterPropose",
        "PlayerTypes p, const Rows* a, const Rows* b, Rows* c, Rows* d, Rows* e, Rows* f",
        "11PlayerTypesPK9CLinkListI9TradeDataES5_PS3_S6_S6_S6_",
        "X5SdkTables::counter(s,p,a,b,c,d,e,f)",
    )
    attach("_Z12shuffleArrayPiiR8CvRandom", "int* v, int n, CvRandom& r", "r.shuffle(v,n)")
    attach("_Z7getCity6IDInfo", "IDInfo id", "getCityExternal(id)")
    attach("_Z7getUnit6IDInfo", "IDInfo id", "getUnitExternal(id)")
    attach("_ZN14CvMapGeneratorD0Ev", "CvMapGenerator*", "CvMapGenerator::FreeInstance()")

    files["x5_external.cpp"] = exports
    files["x5_sdk_bindings.inc"] = "".join('{"' + k + '", "' + v + '"},\n' for k, v in sorted(mapping.items()))
    files["CvGameCoreDLL.h"] = files["CvGameCoreDLL.h"].replace(
        '#include "x2_x87.h"', '#include "x2_x87.h"\n#define X5_EXTERNAL_MESSAGE 1\n#define X5_ROSTER_READY 1'
    )
    ops = ['#include "CvPopupReturn.h"', '#include "CvCityAI.h"', '#include "CvDLLEntity.h"']
    for cls, methodname in [
        ("CvInitCore", "setMapRandSeed"),
        ("CvInitCore", "setSyncRandSeed"),
        ("CvDLLEntity", "setEntity"),
        ("CyCity", "getCity"),
        ("CvWStringBuffer", "ensureCapacity"),
    ]:
        name = "CvString" if cls == "CvWStringBuffer" else cls
        (decl,) = re.findall(
            "^[\\w*]+ " + cls + "::" + methodname + r"\([^)]*\)[^\n]*\n\{.*?^\}", files[name + ".cpp"], re.M | re.S
        )
        ops.append(decl)
    popup = files["CvPopupReturn.cpp"]
    ops += [
        popup[popup.index("#define CvPopup_SetAtGrow") : popup.index("PopupReturn::PopupReturn")],
        popup[popup.index("void PopupReturn::setSelectedRadioButton") :],
    ]
    files["x5_adapter_methods.inc"] = "\n".join(ops) + "\n"
