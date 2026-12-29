import re
import struct

UNIT = "SelfMod.cpp"
HEADER = "SelfMod.h"
SETTING = "void x5EngineSetting(const char* name, const char* value)"
OPEN = "FILE* x5OpenGameFile(const char* path, const char* mode)"
WINDOW = "bool x5WindowSize(int& width, int& height)"
PERSONAL = "X5:Personal\\\\\\\\"

PRELUDE = r"""

using INT32 = int;
enum { MAX_PATH = 4096 };
template<class T, int N> constexpr int ARRAYSIZE(T const (&)[N]) { return N; }

static void x5Setting(char const* szName, char const* szFormat, ...)
{
	static std::map<std::string, std::string> aSent;
	char szValue[1024];
	va_list args;
	va_start(args, szFormat);
	int const iLength = vsnprintf(szValue, sizeof(szValue), szFormat, args);
	va_end(args);
	if (iLength < 0 || iLength >= (int)sizeof(szValue))
		throw std::length_error(szName);
	std::pair<std::map<std::string, std::string>::iterator, bool> kSent =
			aSent.insert(std::make_pair(std::string(szName), std::string(szValue)));
	if (!kSent.second)
	{
		if (kSent.first->second == szValue)
			return;
		kSent.first->second = szValue;
	}
	gDLL->x5EngineSetting(szName, szValue);
}
"""

GUARD = "\n{\n\tif (memoryPatchesDisabled())\n\t\treturn;\n\t%s\n}\n"

RECEIVERS = {
    "Civ4BeyondSwordMods::setPlotHelpWidth":
        GUARD % 'x5Setting("PlotHelpWidth", "%d", std::max(1, std::min(iCharUnits, 127)));',
    "Civ4BeyondSwordMods::setToolTipWidth":
        GUARD % 'x5Setting("ToolTipWidth", "%d", std::max(120, std::min(iPixels, 2000)));',
    "Civ4BeyondSwordMods::setEventMessageWidth":
        GUARD % 'x5Setting("EventMessageWidth", "%d", std::max(1, std::min(iCharUnits, 127)));',
    "Civ4BeyondSwordMods::setPopupXMargin":
        GUARD % 'x5Setting("PopupRightMargin", "%d", iMarginPx);',
    "Civ4BeyondSwordMods::setPopupHeaderFont":
        GUARD % 'x5Setting("PopupHeaderFont", "%c", iAsciiDigit);',
    "Civ4BeyondSwordMods::setPopupContentReserve":
        GUARD % 'x5Setting("PopupContentReserve", "%d", iPx);',
    "Civ4BeyondSwordMods::setPopupHeaderWrap":
        GUARD % 'x5Setting("PopupHeaderWrap", "%d", iWidthPx);',
    "Civ4BeyondSwordMods::setSetupScreenSize":
        GUARD % ('x5Setting("SetupScreenSize", "%d %d", iWidth, iHeight);\n'
                 '\tx5Setting("WorldPickerScale", "%d %d", (int)g_iWorldPickerNumX, (int)g_iWorldPickerNumY);'),
    "Civ4BeyondSwordMods::patchWorldPickerSize": "\n{\n}\n",
    "Civ4BeyondSwordMods::setPlotIndicatorBounds":
        GUARD % ('x5Setting("PlotIndicatorBounds", "%d %d %d %d %d %d", std::max(0, iTop), std::max(1, iBottom),\n'
                 '\t\t\tiLeftZoneRight, std::max(0, iLeftZoneHeight), iRightZoneLeft, std::max(0, iRightZoneHeight));'),
    "Civ4BeyondSwordMods::patchWASDScroll":
        "\n{\n\tif (wasdWindowSubclassDisabled())\n\t\treturn;\n\tm_bWASDScrollPatched = true;\n"
        '\tx5Setting("CameraScrollKeys", "%s", g_bWASDScrollEnabled ? "WASD" : "");\n}\n',
    "Civ4BeyondSwordMods::setUIFlagKey": "\n{\n\trefreshPlotHelp();\n}\n",
    "Civ4BeyondSwordMods::patchWallOutline":
        GUARD % ('if (m_bWallOutlinePatched)\n\t\treturn;\n\tm_bWallOutlinePatched = true;\n'
                 '\tx5Setting("WallOutline", "%g", GC.getDefineFLOAT("WALL_SMOOTH_TOLERANCE"));'),
    "smc::getExeVersion": "\n{\n\treturn 1;\n}\n",
    "smc::wallNoteBuildingArt": "\n{\n}\n",
    "smc::wallUpdateGateWonders": "\n{\n}\n",
    "getFrontEndScreenSize": "\n{\n\treturn gDLL->x5WindowSize(iWidth, iHeight);\n}\n",
    "smc::clearTextureCaches": "\n{\n}\n",
    "smc::beginLoadPacing": "\n{\n}\n",
    "smc::endLoadPacing": "\n{\n}\n",
    "smc::updateTurnLogPlacement":
        GUARD % ('char path[MAX_PATH * 2];\n\tif (getWindowPlacementIniPath(path, sizeof(path)))\n'
                 '\t\tgDLL->x5EngineSetting("KeepTurnLogPlacement", path);'),
}

PATCHES = {
    "PlotIndicatorSizePatch": None,
    "MessageBulletPatch": 'm_bInstalled = true;\n\t\tx5Setting("MessageBullet", "%d", 0x95);',
    "FlagArtKeyPatch": 'x5Setting("FlagArtKeys", "%s|%s|%s", g_flagArtAncient, g_flagArtMedieval, g_flagArtModern);',
    "FlagStackCountPatch": 'x5FlagStackCount();',
    "BridgeRouteTypePatch": 'std::string sKeys;\n\t\tfor (int i = 0; i < (int)ARRAYSIZE(g_bridgeArtKeys); i++)\n'
                            '\t\t\tsKeys += (i > 0 ? "|" : "") + std::string(g_bridgeArtKeys[i]);\n'
                            '\t\tx5Setting("BridgeArtKeys", "%s", sKeys.c_str());',
}

EDITS = {
    "getRealismSettingsPath": (
        r"(?s)\n\{.*\n\}\n?$",
        "\n{\n\tint const iLength = snprintf(szPath, iCap, \"" + PERSONAL +
        "%s\\\\\\\\Settings\\\\\\\\%s\", getPythonModName().c_str(), szFile);\n"
        "\treturn iLength > 0 && iLength < iCap;\n}\n"),
    "Civ4BeyondSwordMods::refreshPlotHelp": (
        r"(g_bWASDScrollEnabled = [^\n]+\n)",
        r"""\1	if (m_bWASDScrollPatched)
		x5Setting("CameraScrollKeys", "%s", g_bWASDScrollEnabled ? "WASD" : "");
"""),
    "Civ4BeyondSwordMods::setWarFlagKey": (
        r"\n\}\n?$",
        '\n\tFlagArtKeyPatch patch;\n\tpatch.apply();\n}\n'),
    "Civ4BeyondSwordMods::patchDiploScreenSize": (
        r"(?s)\n\t/\*\tStock geometry\..*?\*/\s*(if \([^{};]*?&&\s*)"
        r"g_aDiploSites\.empty\(\)(\)\s*\{\s*return;\s*\}).*$",
        '\n\tstatic bool bX5Applied = false;\n\t' r'\1!bX5Applied\2'
        '\n\tx5Setting("DiplomacyScreenScale", "%.9g %.9g %d", fX, fY, (int)iIconPx);'
        '\n\tbX5Applied = true;\n}\n'),
}
EXTRA_EDITS = {
    "Civ4BeyondSwordMods::refreshPlotHelp": (
        r"(g_iFlagCountOptionsGen\+\+;[^\n]*\n)", r"\1			x5FlagStackCount();" + "\n"),
}


def once(pattern, replacement, text, what):
    changed, count = re.subn(pattern, replacement, text, count=2)
    if count != 1:
        raise ValueError(f"engine patch unit: {what}: {count} matches")
    return changed


def skip(text, at):
    if text.startswith("//", at):
        end = text.find("\n", at)
        return len(text) if end < 0 else end
    if text.startswith("/*", at):
        return text.index("*/", at) + 2
    if text[at] in "\"'":
        end = at + 1
        while text[end] != text[at]:
            end += 2 if text[end] == "\\" else 1
        return end + 1
    return at + 1


def blank(text):
    out, at = [], 0
    while at < len(text):
        end = skip(text, at)
        piece = text[at:end]
        out.append(piece if end == at + 1 and piece not in "\"'" else re.sub(r"[^\n]", " ", piece))
        at = end
    return "".join(out)


def close(code, at):
    depth = 0
    for i in range(at, len(code)):
        depth += (code[i] == "{") - (code[i] == "}")
        if depth == 0:
            return i
    raise ValueError("engine patch unit: unbalanced braces")


class Item:
    def __init__(self, text, code, anonymous):
        self.text, self.code, self.anonymous = text, code, anonymous
        head = code.split("{", 1)[0]
        self.kind, self.names = "variable", []
        found = re.match(r"\s*(?:static\s+)?(class|struct|enum|typedef)\b", head)
        if found:
            self.kind = found[1]
            if self.kind == "typedef":
                name = re.search(r"\*\s*(\w+)\s*\)|(\w+)\s*;", code)
                self.names = [name[1] or name[2]]
            else:
                name = re.search(r"\b(?:class|struct|enum)\s+(\w+)", head)
                self.names = [name[1]] if name else []
                if self.kind == "enum":
                    self.names += re.findall(r"\w+", re.sub(r"=[^,}]*", "", code[code.index("{"):]))
            return
        call = re.search(r"([\w:~]+)\s*\(", head.split("=", 1)[0])
        if call and "{" in code:
            self.kind, self.names = "function", [call[1]]
            return
        name = re.search(r"([\w:]+)\s*(?:\[[^=]*\]\s*)?(?:=|;)", code)
        self.names = [name[1]] if name else []


def items(text, code, anonymous=False):
    at = 0
    while at < len(code):
        if code[at].isspace() or code[at] in ";}":
            at += 1
            continue
        if code[at] == "#":
            end = at
            while True:
                end = code.find("\n", end)
                end = len(code) if end < 0 else end
                if text[end - 1:end] != "\\":
                    break
                end += 1
            yield Item(text[at:end] + "\n", "", anonymous), "directive"
            at = end
            continue
        brace, semi = code.find("{", at), code.find(";", at)
        head = code[at:brace] if brace >= 0 else ""
        if brace >= 0 and (semi < 0 or brace < semi) and re.fullmatch(r"\s*namespace\s*", head):
            end = close(code, brace)
            yield from items(text[brace + 1:end], code[brace + 1:end], True)
            at = end + 1
            continue
        if semi < 0:
            raise ValueError("engine patch unit: unterminated definition")
        if brace < 0 or semi < brace:
            end = semi + 1
        else:
            end = close(code, brace) + 1
            if re.match(r"\s*(?:static\s+)?(?:class|struct|enum|union|typedef)\b", head) or "=" in head.split("(")[0]:
                end = code.index(";", end) + 1
        yield Item(text[at:end] + "\n", code[at:end], anonymous), "definition"
        at = end


def patch_class(name, item):
    construct = re.search(r"\b" + name + r"\(([^)]*)\)", item.text)
    arguments = [a.strip() for a in construct[1].split(",") if a.strip()] if construct else []
    fields, formats, values = [], [], []
    for argument in arguments:
        kind, parameter = re.fullmatch(r"(.+?)(\w+)", argument).groups()
        kind = kind.strip()
        field = "m_x5_" + parameter
        if kind in ("int", "float"):
            formats.append("%d" if kind == "int" else "%g")
            values.append(field)
        elif re.sub(r"\s", "", kind) in ("charconst*", "constchar*"):
            formats.append("%s")
            values.append(f'({field} ? {field} : "")')
        else:
            raise ValueError(f"engine patch unit: {name} constructor takes {kind}")
        fields.append((kind, field, parameter))
    if name in PATCHES:
        body = PATCHES[name]
    else:
        setting = name.removesuffix("Patch")
        body = 'x5Setting("%s", "%s"%s);' % (setting, " ".join(formats) or "1", "".join(", " + v for v in values))
    lines = [f"class {name}", "{", "public:"]
    if fields:
        lines.append(f"\t{name}({', '.join(arguments)}) : " + ", ".join(f"{f}({p})" for _, f, p in fields) + " {}")
    lines += ["\tvoid apply()", "\t{", "\t\t" + body, "\t}"]
    lines += [f"\t{kind} {field};" for kind, field, _ in fields]
    if "m_bInstalled" in body:
        lines.append("\tbool m_bInstalled;")
    return "\n".join(lines + ["};", ""])


def indicator(item):
    start, end = "PlotIndicatorSize ffBaseSize(", "if (ffBaseSize.equals("
    if item.text.count(start) != 1 or item.text.count(end) != 1:
        raise ValueError("engine patch unit: plot indicator formula")
    formula = item.text[item.text.index(start):item.text.index(end)]
    size = re.search(r"(?s)\bstruct PlotIndicatorSize\b.*?\n\t*\};", item.text)
    return "\n".join([
        "class PlotIndicatorSizePatch", "{", "public:",
        "\tPlotIndicatorSizePatch(int iScreenHeight) : m_iScreenHeight(iScreenHeight) {}",
        size[0] if size else "", "\tvoid apply()", "\t{", "\t\t" + formula,
        "\t\tgDLL->x5PlotIndicatorSize(ffBaseSize.onScreen, ffBaseSize.offScreen);",
        "\t}", "\tint m_iScreenHeight;", "};", ""])


CULTURE_OUTPUT = r"""
		if (g_borderEnabled && !g_bColorTableBuilt && GC.getNumPlayerColorInfos() > 0)
		{
			buildColorTable();
			std::string palette;
			for (auto const& entry : g_secByPrimary)
			{
				auto const& v = entry.second.c;
				char row[80];
				int n = snprintf(row, sizeof(row), "%u %.9g %.9g %.9g\n",
						unsigned(entry.first), v[0], v[1], v[2]);
				if (n < 0 || n >= (int)sizeof(row))
					throw std::length_error("CultureBorderPalette");
				palette.append(row, n);
			}
			gDLL->x5EngineSetting("CultureBorderPalette", palette.c_str());
		}
		x5Setting("CultureBorderPattern", "%d %d %.9g %.9g %.9g %.9g %.9g",
				int(g_borderEnabled), g_borderStyle, g_borderDotFreq, g_borderDotFrac,
				g_borderThreshold, g_borderTransition, g_borderBlend);
"""


def terrain_marker(item):
    code = item.code
    marker = re.search(r"\bBYTE\s+kMarker\s*\[\s*8\s*\]\s*=\s*\{([^}]+)\}", code)
    if not marker or not re.search(
            r"\bmemcmp\s*\(\s*\(const BYTE\*\)\s*lr\.pBits\s*\+\s*iColorOfs\s*,\s*kMarker\s*,\s*8\s*\)", code):
        raise ValueError("engine patch unit: unsupported terrain detail marker")
    value = bytes(int(x.strip(), 0) for x in marker[1].rstrip(" \t\n,").split(","))
    if len(value) != 8:
        raise ValueError("engine patch unit: short terrain detail marker")
    return value.hex()


def preview_extent(rows, owner):
    selector = "IsModelPreviewRT"
    width, height = "kModelPreviewRTWidth", "kModelPreviewRTHeight"
    if not {selector, width, height}.intersection(owner):
        return ()
    if not all(len(owner.get(key, ())) == 1 for key in (selector, width, height)):
        raise ValueError("engine patch unit: incomplete preview target")
    code = rows[owner[selector][0]][0].code
    if not re.search(r"return\s+desc\[6\]\s*==\s*kModelPreviewRTWidth\s*&&\s*"
                     r"desc\[7\]\s*==\s*kModelPreviewRTHeight\s*;", code):
        raise ValueError("engine patch unit: unsupported preview target selection")
    extent = []
    for key in (width, height):
        value = re.search(r"\b" + key + r"\s*=\s*(\d+)\s*;", rows[owner[key][0]][0].code)
        if not value or not 1 <= int(value[1]) <= 65535:
            raise ValueError("engine patch unit: invalid preview target " + key)
        extent.append(int(value[1]))
    return tuple(extent)


def render_tuning(item, marker=None, preview=()):
    code = item.code
    start, = re.finditer(r"(?m)^[ \t]*#define\s+INI_DEF\(", code)
    pos = start.start()
    while True:
        end = code.index("\n", pos)
        if item.text[end - 1] != "\\":
            break
        pos = end + 1
    stop, = re.finditer(r"#undef\s+INI_DEF\b", code)
    parts = [item.text[:end + 1]]
    cursor = end + 1

    def option_block(first, last):
        nonlocal cursor
        starts, ends = list(re.finditer(first, code)), list(re.finditer(last, code))
        if len(starts) != 1 or len(ends) != 1:
            raise ValueError(f"engine patch unit: cannot delimit option {first} .. {last}")
        begin, finish = starts[0], ends[0]
        if not cursor <= begin.start() < finish.end() <= stop.start():
            raise ValueError("engine patch unit: unexpected render option order")
        cursor = finish.end()
        return "\t\t" + item.text[begin.start():cursor] + "\n"

    if marker is not None:
        sampling = option_block(r"\bCvString\s+sDef\s*=", r"\bg_bTerrainSharpen\s*=\s*getBugOptionBOOL\([^;]+;")
        for key in ("Default", "UIFlag"):
            sampling = once(r"\bmemcpy\(\s*&g_dwLodBias" + key + r"\s*,\s*&f" + key +
                            r"\s*,\s*sizeof\(DWORD\)\s*\);", "", sampling, "LOD bias " + key)
        sampling = once(r"g_dwMaxAniso\s*=\s*\(dwReq\s*>\s*g_dwAnisoCap\)\s*\?\s*g_dwAnisoCap\s*:\s*dwReq;",
                        "", sampling, "texture anisotropy")
        sampling = re.sub(r"(?m)^[ \t]+\n", "", sampling)
        signature = " ".join((marker, *map(str, preview)))
        parts += [sampling, '\t\tx5Setting("TextureSampling", "%.9g %.9g %u %d ' + signature +
                  '", fDefault, fUIFlag, unsigned(dwReq), int(g_bTerrainSharpen));\n']
    if re.search(r"\b(?:kFrameCaps|g_iFrameCap)\b", code):
        parts += [option_block(r"\bstatic\s+const\s+int\s+kFrameCaps\s*\[",
                               r"\bg_iFrameCap\s*=\s*kFrameCaps\s*\[\s*\w+\s*\]\s*;"),
                  '\t\tx5Setting("FrameCap", "%d", g_iFrameCap);\n']
    if re.search(r"\bg_borderEnabled\b", code):
        for name in ("Enabled", "Style", "DotFreq", "DotFrac", "Threshold", "Transition", "Blend"):
            if not re.search(r"\bg_border" + name + r"\s*=(?!=)", code[cursor:stop.start()]):
                raise ValueError("engine patch unit: missing border option " + name)
        parts += [option_block(r"\bbool\s+bEnDef\s*=", r"\bg_borderBlend\s*=[^;]+;"), CULTURE_OUTPUT]
    return "".join(parts) + "\t\t#undef INI_DEF\n\t}\n"

def front_end_bar(item):
    table, = re.findall(r"\bstatic\s+int\s+const\s+aBarH\[(\d+)\]\s*=\s*\{([\d,\s]+)\}\s*;", item.code)
    count, values = int(table[0]), [int(x) for x in table[1].split(",")]
    if (len(values) != count or not all(22 < h <= 32767 for h in values)
            or not re.search(r"\baBarH\[iFont\]", item.code)):
        raise ValueError("unrecognized front-end font heights")
    heights = ", ".join(map(str, values))
    return ("\n{\n\tstatic int const heights[] = {" + heights + "};\n"
            "\tif (iFont >= 0 && iFont < (int)ARRAYSIZE(heights))\n"
            '\t\tx5Setting("FrontEndBottomBarHeight", "%d", heights[iFont]);\n}\n')


def link_time(image):
    header, = struct.unpack_from("<I", image, 0x3C)
    if image[header:header + 4] != b"PE\0\0":
        raise ValueError("engine patch unit: retail DLL header")
    return struct.unpack_from("<I", image, header + 8)[0]


def bind(files, utility_slot, retail):
    if UNIT not in files or "class SmcCave" not in files[UNIT]:
        return False
    text = files[UNIT].replace("\r\n", "\n")
    code = blank(text)
    rows = list(items(text, code))
    owner = {}
    for index, (item, kind) in enumerate(rows):
        for name in item.names if kind == "definition" else ():
            owner.setdefault(name, []).append(index)
    receivers = dict(RECEIVERS)
    if "setFrontEndBottomBarHeight" in owner:
        bar, = owner["setFrontEndBottomBarHeight"]
        receivers["setFrontEndBottomBarHeight"] = front_end_bar(rows[bar][0])
    marker, preview = None, ()
    samples = {"g_dwLodBiasDefault", "g_dwLodBiasUIFlag", "g_bTerrainSharpen", "g_dwMaxAniso"}
    uses_sampling = not samples.isdisjoint(owner)
    if uses_sampling or {"g_borderEnabled", "g_iFrameCap", "loadRenderTuning"} & owner.keys():
        required = ["loadRenderTuning", "d3d9RenderHooksDisabled"]
        if "g_borderEnabled" in owner:
            required += ["buildColorTable", "g_bColorTableBuilt", "g_secByPrimary"]
        if uses_sampling:
            required += ["isTerrainDetailTex", *sorted(samples)]
        for name in required:
            if name not in owner:
                raise ValueError(f"engine patch unit: missing render control {name}")
        tuning, = owner["loadRenderTuning"]
        for name in ("g_borderEnabled", "g_iFrameCap"):
            if name in owner and not re.search(r"\b" + name + r"\s*=(?!=)", rows[tuning][0].code):
                raise ValueError(f"engine patch unit: missing render option {name}")
        if uses_sampling:
            definition, = owner["isTerrainDetailTex"]
            marker = terrain_marker(rows[definition][0])
            preview = preview_extent(rows, owner)
        receivers["Civ4BeyondSwordMods::setUIFlagKey"] = (
            "\n{\n\trefreshPlotHelp();\n\tif (!d3d9RenderHooksDisabled())\n\t\tloadRenderTuning();\n}\n")
    receivers["smc::getDLLLinkTime"] = "\n{\n\treturn %d;\n}\n" % link_time(retail)
    for name in [*receivers, *EDITS, "smcLog"]:
        if name not in owner:
            raise ValueError(f"engine patch unit: {name} is missing")

    patches = {n for item, kind in rows if item.kind == "class" and re.search(r":\s*(?:public\s+)?RuntimePatch\b", item.code)
               or item.names == ["CityBucketPatch"] for n in item.names}

    def native(item):
        name = item.names[0] if item.names else ""
        if name in receivers:
            return item.text.split("{", 1)[0].rstrip() + receivers[name]
        if name == "loadRenderTuning":
            return render_tuning(item, marker, preview)
        if name == "PlotIndicatorSizePatch":
            return indicator(item)
        if name in patches:
            return patch_class(name, item)
        body = item.text
        for edits in (EDITS, EXTRA_EDITS):
            if name in edits:
                body = once(*edits[name], body, name)
        return re.sub(r"\bfopen\(", "gDLL->x5OpenGameFile(", body)

    wanted, emitted = [], {}
    for index, (item, kind) in enumerate(rows):
        if kind == "definition" and not item.anonymous and any(
                n.startswith(("Civ4BeyondSwordMods::", "smc::")) for n in item.names):
            wanted.append(index)
    header = blank(files[HEADER].replace("\r\n", "\n"))
    for name in re.findall(r"^\w+ (\w+)\(\);", header, re.M):
        wanted += owner[name]
    wanted += owner["memoryPatchesDisabled"]
    while wanted:
        index = wanted.pop()
        if index in emitted:
            continue
        emitted[index] = native(rows[index][0])
        for name in set(re.findall(r"[A-Za-z_]\w*", blank(emitted[index]))):
            wanted += [i for i in owner.get(name, ()) if i not in emitted]

    out = [item.text for item, kind in rows if kind == "directive" and item.text.startswith("#include")]
    out += ["#include <stdexcept>\n", PRELUDE]
    out += [item.text for item, kind in rows if kind == "directive" and item.text.startswith("#define")]
    flag_count = ('static void x5FlagStackCount()\n{\n\tx5Setting("FlagStackCount", "%d %g %g %g %d %d %d", '
                  "(int)g_bFlagStackCountEnabled,\n\t\t\tg_fFlagCountX, g_fFlagCountY, g_fFlagCountScale, "
                  "g_iFlagCountNumberColor,\n\t\t\tg_iFlagCountBackgroundColor, g_iFlagCountUnderlayColor);\n}\n")
    options = {"g_bFlagStackCountEnabled", "g_fFlagCountX", "g_fFlagCountY", "g_fFlagCountScale",
               "g_iFlagCountNumberColor", "g_iFlagCountBackgroundColor", "g_iFlagCountUnderlayColor"}
    order = []

    def place(index):
        if index in order:
            return
        for name in re.findall(r"[A-Za-z_]\w*", blank(emitted[index])):
            for other in owner.get(name, ()):
                if other > index and rows[other][0].kind == "variable":
                    place(other)
        order.append(index)

    for index in sorted(emitted):
        place(index)
    for index in order:
        out.append(emitted[index])
        options.difference_update(rows[index][0].names)
        if not options and flag_count:
            out.append(flag_count)
            flag_count = ""
    if flag_count:
        raise ValueError("engine patch unit: flag stack options are missing")
    result = "\n".join(out)
    left = re.findall(r"\b(?:VirtualProtect|smcWrite\w*|smcLocate|__asm|HMODULE|HWND|reinterpret_cast<byte\s*\*?>?)\b",
                      blank(result))
    if left:
        raise ValueError(f"engine patch unit: {sorted(set(left))} still reach the EXE")
    files[UNIT] = result
    utility_slot(files, SETTING)
    utility_slot(files, OPEN)
    utility_slot(files, WINDOW)
    utility_slot(files, "void x5PlotIndicatorSize(float onScreen, float offScreen)")
    return True
