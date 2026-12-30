import hashlib
import re


def wide_format_literals(source):
    call = re.compile(r'\b[fF]ormat\(\s*L"((?:[^"\\\n]|\\.)*)"\s*,')
    sign = re.compile(r'(\?\s*)("[+-]")(\s*:\s*)""(?=[\s)]*\Z)')
    token = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|.', re.S)
    edits = []
    for match in call.finditer(source):
        kinds = wide_format_slots(match[1])
        depth, start, args = 0, match.end(), []
        for t in token.finditer(source, match.end()):
            if t[0] in "([{":
                depth += 1
            elif t[0] in ")]}":
                depth -= 1
            if depth < 0 or t[0] == ";" or t[0] == "," and depth == 0:
                args.append((start, t.start()))
                start = t.end()
                if t[0] != ",":
                    break
        for is_wide, (lo, hi) in zip(kinds, args):
            if is_wide:
                fixed = sign.sub(r'\1L\2\3L""', source[lo:hi])
                if fixed != source[lo:hi]:
                    edits.append((lo, hi, fixed))
    for lo, hi, fixed in reversed(edits):
        source = source[:lo] + fixed + source[hi:]
    return source


def wide_format_slots(fmt):
    conversion = re.compile(r"%(%|[-+ #0]*[\d*]*(?:\.[\d*]*)?[hlLwI\d]*[a-zA-Z])")
    kinds = [c for c in conversion.findall(fmt) if c != "%"]
    if any("*" in c for c in kinds):
        return []
    return [c.lstrip("-+ #0123456789.") in ("s", "ls") for c in kinds]


def member_declarations(source):
    candidate = re.compile(
        r"^([ \t]+(?!friend\b|return\b)\w+(?:<\w+>)?\*?[ \t]+)(Cv\w+)::"
        r"(?=\w+\([^;{}\n]*\)(?: const)?;)", re.M)

    def unqualify(match):
        scope = source[:match.start()].rsplit("\n};", 1)[-1]
        if re.search(r"^class " + match[2] + r"\b[^;{}]*\{", scope, re.M):
            return match[1]
        return match[0]

    return candidate.sub(unqualify, source)


def default_overloads(source, headers):
    spec = re.compile(r"^BOOST_PYTHON_MEMBER_FUNCTION_OVERLOADS\((\w+), (\w+)::(\w+), (\d+), (\d+)\)$", re.M)
    for row in spec.findall(source):
        helper, owner, method, lo, hi = row
        lo, hi = int(lo), int(hi)
        api = re.sub(r"/\*.*?\*/|//[^\n]*", "", headers[owner + ".h"], flags=re.S)
        params, = re.findall(rf"^[ \t]*(?!return\b)[\w:&* \t]+[ \t]+{method}\(([^();]*)\)\s*(?:const\s*)?[;{{]", api, re.M)
        fields = params.split(",") if params.strip() else []
        if lo == hi == len(fields):
            continue
        if len(fields) < hi or lo > hi or any("=" not in p for p in fields[lo:]):
            raise ValueError(f"invalid SDK default arguments for {owner}::{method}")
        signature = re.compile(
            rf'^([ \t]*)\.def\("(\w+)", &{owner}::{method}, {helper}\(\s*(?:python::)?args\([^\n]*?\), ("[^"]*")\)\)$', re.M)
        match, = signature.finditer(source)
        indent, name, doc = match.groups()
        overloads = []
        for n in range(lo, min(hi + 1, len(fields))):
            args = [f"{owner}& self"]
            values = []
            for arg in fields[:n]:
                decl = arg.split("=")[0].strip()
                ident = re.search(r"\w+$", decl)
                if not ident or not decl[:ident.start()].strip():
                    raise ValueError(f"unnamed SDK argument for {name}: {decl}")
                args.append(decl)
                values.append(ident[0])
            call = f"self.{method}({', '.join(values)})"
            overloads.append(f'{indent}.def("{name}", []({", ".join(args)}) -> decltype(auto) {{ return {call}; }}, {doc})')
        if hi == len(fields):
            overloads.append(f'{indent}.def("{name}", &{owner}::{method}, {doc})')
        source = source.replace(match[0], "\n".join(overloads))
        source = spec.sub(lambda m: "" if m[1] == helper else m[0], source)
    return source


def info_receivers(source, definitions):
    block = re.compile(r'python::class_<(Cv\w+Info), python::bases<CvInfoBase> >\("\1"\)([^;]*);')
    getter = re.compile(r'(?m)^([ \t]*\.def\("(get\w+)", &)(Cv\w+Info)::\2,')

    def fix(group):
        target = group[1]

        def bind(m):
            name, declared = m[2], m[3]
            if target == declared:
                return m[0]
            def signatures(owner):
                return re.findall(rf"(?m)^(\w+) {owner}::{name}(\([^()\n]*\) const)$", definitions)
            actual = signatures(target)
            if len(actual) != 1 or signatures(declared) != actual:
                raise ValueError(f"unverified {declared}::{name} exported on {target}")
            return f"{m[1]}{target}::{name},"

        return getter.sub(bind, group[0])

    return block.sub(fix, source)


def integer_flag_sets(source):
    def flags(m):
        name, body = m.groups()
        kind = "X5Flags_" + name
        values = re.sub(r'(\.value\("\w+",\s*)(\w+)\)', rf'\1static_cast<{kind}>(\2))', body)
        if body.count(".value(") != values.count("static_cast<"):
            raise ValueError("unrecognized SDK integer flags")
        return f'enum class {kind} : int {{}};\n\tx3bp::enum_<{kind}>("{name}"){values};'

    return re.sub(r'(?:python|x3bp)::enum_<int>\("(\w+)"\)([^;]*);', flags, source)


def adapt_source(name, source):
    if name.endswith(".cpp"):
        source = wide_format_literals(source)
        source = re.sub(r"(?m)^int settlersMaps\[\d+\](?=\[\d+\]\[\d+\]\s*=\s*\{)",
                        "int settlersMaps[MAX_PLAYERS]", source)
        source = re.sub(r"(?m)^static (?=enum \w+\s*\{[^{}]*\};)", "", source)
        if "MODPORT_WIDEN(" in source and "#define MODPORT_WIDEN(" not in source:
            source = "#define X5_WIDE_TOKEN(s) L##s\n#define MODPORT_WIDEN(s) X5_WIDE_TOKEN(s)\n" + source
        source = re.sub(r'\bx2_swprintf(?=\(\w+,\s*\d+,\s*L")', 'x2_swprintf_n', source)
        source = re.sub(
            r'(^void Cy\w+::set\w+\([^()\n]*\)\n\{\n[ \t]+)return (m_p\w+) \? '
            r'(\2->set\w+\([^;\n]*\)) : (?:false|NULL);(?=\n\})', r'\1if (\2) \3;', source, flags=re.M)
    elif name.endswith(".h"):
        source = member_declarations(source)
        source = re.sub(r"(?<!typename )(std::map<std::pair<InfoType, EffectType>, int>::(?:const_)?iterator)\b",
                        r"typename \1", source)
    elif name.endswith(".inl") and "TurnValueMap<TKey>::" in source:
        source = re.sub(r"(?<![\w:])((?:TurnValueMap<TKey>::)?(?:data|keyed_stats)::(?:const_)?iterator)\b",
                        r"typename \1", source)
    return adapt_ownership(name, source)


def graphics_paging(source):
    def replace(token, replacement):
        nonlocal source
        if source.count(token) != 1:
            raise ValueError(f"unrecognized graphics paging contract at {token}")
        source = source.replace(token, replacement)

    if all(source.count(token) == 1 for token in (
            "memset(newTable, 0, iNewSize * sizeof(GraphicsPagingInfo));",
            "if (iSearchStartHintIndex >= iPageTableSize)",
            "iNumPagedInPlots++;")) and "iPageTableSize <= iNumPagedInPlots++" not in source:
        return source

    replace("new GraphicsPagingInfo[iNewSize];", "new GraphicsPagingInfo[iNewSize]();")
    hint = "static int iSearchStartHintIndex = 0;"
    replace(hint, hint + "\n\tif (iNumPagedInPlots == 0) iSearchStartHintIndex = 0;")
    replace("iPageTableSize <= iNumPagedInPlots++", "iPageTableSize <= iNumPagedInPlots")
    replace("return findFreePagingTableSlot();",
            "const int slot = findFreePagingTableSlot();\n"
            "\tif (slot < 0 || slot >= iPageTableSize)\n"
            "\t\tthrow std::logic_error(\"inconsistent graphics paging table\");\n"
            "\t++iNumPagedInPlots;\n\treturn slot;")
    return "#include <stdexcept>\n#line 1\n" + source


def owner_city_pipeline(source):
    factory = "CvPlayer::createCityTurnPipeline"
    if factory not in source:
        return source
    plan = re.compile(
        r"(CvPlayer::createCityTurnPipeline\(\)\s*\{\s*)"
        r"unsigned int numCPU\s*=\s*x3::modport::system_online_processor_count\(\);\s*"
        r"int iMaxThreads\s*=\s*std::max\(1, \(\(int\)numCPU / 2\)\);\s*"
        r"int iThreads\s*=\s*\(GC\.getGameINLINE\(\)\.isGameMultiPlayer\(\) \? 1 : "
        r"std::min\(iMaxThreads, std::max\(1, 1 \+ getNumCities\(\) / 8\)\)\);"
        r"(?=\s*CvPipeline\s*\*\s*pResult\s*=\s*new CvPipeline\(iThreads\);)"
    )
    result, count = plan.subn(r"\1const int iThreads = 1;", source)
    if count != 1 or source.count(factory) != 1:
        raise ValueError("unrecognized city pipeline scheduling contract")
    return result


def borrow_art_buttons(source):
    getter = re.compile(
        r"(?m)^(const TCHAR\s*\*\s*Cv\w+Info::\w+\([^;{}]*\) const\s*\{)\s*"
        r"CvString\s+(\w+)\s*;\s*\2\s*=\s*(getArtInfo\([^;{}]*\)->getButton\(\))\s*;\s*"
        r"return\s+\2\s*;\s*\}")
    return getter.sub(r'\1\n\tconst auto* \2 = \3;\n\treturn \2 ? \2 : "";\n}', source)


def adapt_ownership(name, source):
    if name == "CvInfos.cpp":
        source = borrow_art_buttons(source)
    if name == "CvPlot.cpp" and "GraphicsPagingInfo" in source:
        return graphics_paging(source)
    if name == "CvPlayer.cpp":
        source = owner_city_pipeline(source)
    if name == "CvGame.cpp":
        return game_lifetime(source)
    return match_array_deletes(name, source)


def game_lifetime(source):
    copy = "GET_PLAYER(eOldActivePlayer).isOption("
    if copy in source:
        slot = "GC.getInitCore().setSlotStatus(eOldActivePlayer, SS_COMPUTER);"
        event = "CvEventReporter::getInstance().playerSwitch(eOldActivePlayer, eNewValue);"
        block = (r"if \(!isHotSeat\(\)\)(?=\s*\{\s*for\s*\([^{}]*\)\s*\{\s*"
                 r"GET_PLAYER\(eNewValue\)\.setOption\([^;]*" + re.escape(copy) + ")")
        if (source.count(copy) != 1 or source.count(slot) != 1 or source.count(event) != 1
                or len(re.findall(block, source)) != 1):
            raise ValueError("unrecognized transfer of previous player options")
        source = source.replace(slot, "if (eOldActivePlayer != NO_PLAYER) " + slot)
        source = source.replace(event, "if (eOldActivePlayer != NO_PLAYER) " + event)
        source = re.sub(block, "if (eOldActivePlayer != NO_PLAYER && !isHotSeat())", source)

    if "m_aiCivilizationHistory" in source:
        alloc = r"m_aiCivilizationHistory\s*=\s*new [^;]*\[NUM_HISTORY_TYPES\];"
        release = "SAFE_DELETE_ARRAY(m_aiCivPeriod);"
        if (len(re.findall(alloc, source)) != 1 or source.count(release) != 1
                or not re.search(r"CvGame::~CvGame\(\)\s*\{[^{}]*" + re.escape(release), source)
                or re.search(r"(?:DELETE\w*\(|delete\s*\[\]\s*)m_aiCivilizationHistory", source)):
            raise ValueError("unrecognized civilization history lifetime")
        source = source.replace(release, release + "\n\tSAFE_DELETE_ARRAY(m_aiCivilizationHistory);")
    return source


def match_array_deletes(name, source):
    owners = {
        "CvReplayInfo.cpp": ("m_pcMinimapPixels", "(?:unsigned char|byte)", 2, 3),
        "CvDLLButtonPopup.cpp": ("paeNewCivics", "CivicTypes", 1, 1),
    }
    if name not in owners:
        return source
    field, element, allocations, releases = owners[name]
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
    if not re.search(rf"\b{field}\b", code):
        return source
    writes = re.findall(rf"\b{field}\s*=(?!=)\s*([^;]+);", code)
    if len(writes) != allocations or any(
        not re.fullmatch(rf"new\s+{element}\s*\[.+\]\s*", expr) for expr in writes
    ):
        raise ValueError(f"{name}: unrecognized allocation of {field}")
    delete = rf"(?m)^(\s*)SAFE_DELETE(?:_ARRAY)?\(\s*{field}\s*\);"
    if len(re.findall(delete, code)) != releases:
        raise ValueError(f"{name}: unrecognized lifetime of {field}")
    result, count = re.subn(delete, rf"\1SAFE_DELETE_ARRAY({field});", source)
    if count != releases:
        raise ValueError(f"{name}: ambiguous cleanup of {field}")
    return result


def source_digest(directory, suffixes):
    digest = hashlib.sha256()
    for path in sorted(directory.iterdir()):
        if path.suffix in suffixes:
            digest.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()
