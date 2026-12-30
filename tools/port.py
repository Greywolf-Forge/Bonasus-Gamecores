import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from author import original_dll
from porter import adapt, normalize, sdk, windows

INPUTS = json.loads((TOOLS / "porter/inputs.json").read_bytes())
SUPPORT = {
    "compat_python_registry.cpp", "gc_enums.hpp", "hash_map_compat.hpp",
    "queue_record_lifetime.cpp", "queue_record_lifetime.hpp", "queue_record_python.hpp",
    "sdk_int_enum.hpp", "text_arguments.hpp", "text_contract.cpp", "text_contract.hpp",
    "x2_boost_python.h", "x2_py2_api.h", "x2_pystr.h", "x2_win32_compat.cpp",
    "x2_win32_compat.h", "x2_x87.h", "x3_sdk_int_enum_casters.hpp",
}
INTERFACES = {
    "CvDLLUtilityIFaceBase.h", "CvDLLWidgetData.cpp", "CvDllPythonEvents.cpp", "CvEnums.h",
    "CvGame.h", "CvGameTextMgr.cpp", "CvGlobals.h", "CvInfos.h", "CvInitCore.cpp",
    "CvPlayer.h", "CvRandom.cpp", "CyCityInterface1.cpp", "CyEnumsInterface.cpp",
    "CySelectionGroupInterface.cpp", "CyStructsInterface1.cpp", "FVariableSystem.inl",
}


def source_names(folder, partial=False):
    files = set()
    for path in folder.iterdir():
        if path.suffix not in (".cpp", ".h", ".inl"):
            continue
        if path.is_symlink() or not path.is_file() or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", path.name):
            raise ValueError(f"Unexpected SDK input {path.name}")
        files.add(path.name)
    if len({s.lower() for s in files}) != len(files):
        raise ValueError("Ambiguous SDK filenames")
    if not files or not partial and not {"CvGameCoreDLL.h", "CvGame.cpp", "CvGlobals.cpp"} <= files:
        raise ValueError(f"Expected the mod C++ sources in {folder}. Use --sdk to supply them separately.")
    return files


def prepare(source, names, out):
    out.mkdir()
    folded = {name.lower(): name for name in names}
    include = re.compile(r'(#\s*include\s*")([^"]+)(")')

    def filename(match):
        key = match[2].replace("\\", "/").removeprefix("./").lower()
        return match[1] + folded.get(key, match[2]) + match[3]

    for name in sorted(names):
        data = (source / name).read_bytes().replace(b"\r\n", b"\n")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            data = "".join(bytes([n]).decode("cp1252", "ignore") or chr(n) for n in data).encode()
        text = include.sub(filename, data.decode("latin1"))
        for _, pattern, replacement in normalize.MSVC:
            text = pattern.sub(replacement, text)
        text, _ = normalize.for_scope(text.replace("typename typename ", "typename "))
        (out / name).write_bytes(text.encode("latin1"))
    normalize.apply(str(out), lambda _: None)
    for path in sorted(out.iterdir()):
        text, count = normalize.long32(path.read_text(encoding="latin1"))
        if count:
            path.write_bytes(text.encode("latin1"))


def shared_sources(archive):
    raw = archive.read_bytes()
    sdk.require(sha256(raw).hexdigest(), INPUTS["stock"], "BTS x64 source archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def read(name):
            data = z.read("bts319/" + name)
            head, line, body = data.partition(b"#line 1\n")
            if not line or head.count(b"\n") != 1:
                raise ValueError(f"Missing source header in {name}")
            if Path(name).name in INTERFACES:
                body = re.sub(rb" ?(?:// x2:[^\n]*|/\* x2:.*?\*/)", b"", body)
            return body

        files = {name: read("linux/" + name) for name in sorted(SUPPORT | INTERFACES)}
        provider = read("windows/x5_provider.cpp")
        notices = {name: z.read("bts319/Notices/" + name)
                   for name in ("Bonasus.txt", "Bonasus-compatibility.txt", "pybind11.txt")}
    return files, provider, notices


def shared_text(text):
    def convert(match):
        buf, tail, dest = match.groups()
        limit = (f"x3textabi::remaining({dest})" if dest
                 else f"(sizeof({buf})/sizeof({buf}[0])-1)")
        return f"x2_swprintf({buf}, gDLL->getTextPrintfLiteral({limit}, {tail}"
    return re.sub(r"x2_swprintf\((\w+), gDLL->getText\(([^;\n]+\)\.GetCString\(\)\);"
                  r"(?:\s*wcscat\((\w+), \1\);)?)", convert, text)


def reference(base, files, out):
    out.mkdir()
    for name in sorted(SUPPORT | INPUTS["files"].keys()):
        if name in files:
            (out / name).write_bytes(files[name])
            continue
        text = (base / name).read_text(encoding="utf-8")
        if name in ("CvCity.cpp", "CvPlayer.cpp"):
            text = shared_text(text)
        if name in ("CvGame.cpp", "FVariableSystem.h"):
            text = text.replace("std::unordered_map<", "stdext::hash_map<")
        if name == "LinkedList.h":
            marker = "template <class tVARTYPE> class CLinkList;"
            destructor = "virtual ~CLLNode() {}"
            sdk.require(text.count(marker), 1, "queue type")
            sdk.require(text.count(destructor), 1, "queue destructor")
            text = text.replace(marker, '#include "queue_record_lifetime.hpp"\n\n' + marker)
            text = text.replace(destructor, "virtual ~CLLNode() { x3queue::expire_node(&m_data); }")
        (out / name).write_text(text, encoding="utf-8")


def output_digest(directory):
    digest = sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            name = path.relative_to(directory).as_posix()
            digest.update(name.encode("utf-8") + b"\0" + sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def vcproj_files(source, names):
    path = source / "CvGameCoreDLL.vcproj"
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular Visual C++ project at {path}")
    root = ET.parse(path).getroot()
    target = '[@Name="Final Release|Win32"]'
    if root.tag != "VisualStudioProject" or len(root.findall("./Configurations/Configuration" + target)) != 1:
        raise ValueError("Expected one Final Release|Win32 configuration")
    units = set()
    for entry in root.findall("./Files//File"):
        file = entry.attrib["RelativePath"].replace("\\", "/").removeprefix("./")
        if Path(file).suffix.lower() not in (".c", ".cpp", ".cxx", ".cc"):
            continue
        configs = entry.findall("FileConfiguration" + target)
        if len(configs) > 1:
            raise ValueError(f"Duplicate configuration for {file}")
        flag = configs[0].get("ExcludedFromBuild", "false").lower() if configs else "false"
        if flag in ("true", "1"):
            continue
        if flag not in ("false", "0") or not file.endswith(".cpp") or file not in names or file in units:
            raise ValueError(f"Unsupported Final Release source {file}")
        units.add(file)
    units.discard("_precompile.cpp")
    if not units:
        raise ValueError("No Final Release source files")
    return units | {n for n in names if not n.endswith(".cpp")}


def choose_profile(args, dll, source):
    retail = sha256(dll).hexdigest() if dll else None
    rows = INPUTS["profiles"]
    matched = [name for name, row in rows.items() if row["retail"] == retail]
    if args.candidate is None:
        if args.feature or args.makefile or args.vcproj or args.instantiate_xml or args.overlay or args.standard_types:
            raise ValueError("Only a new candidate can supply build settings")
        if args.compatible_with:
            name = args.compatible_with
            row = rows.get(name, {})
            if not row.get("contracts"):
                raise ValueError(f"No supported local adapter for {name}")
            if matched and name not in matched and not (row.get("family") and
                    any(rows[m].get("family") == row["family"] for m in matched)):
                raise ValueError("Original DLL belongs to a different SDK family")
            row = dict(row, retail=retail)
            if "overlay" in row:
                row["overlay"] = sdk.sdk_digest(source)
            return name, row
        if len(matched) != 1:
            raise ValueError(f"No matching SDK profile for {retail}")
        return matched[0], rows[matched[0]]
    published = json.loads((TOOLS.parent / "index.json").read_bytes())["profiles"]
    if matched or args.candidate in rows or any(
        p["id"] == args.candidate or retail in p["original_dll_sha256"] for p in published
    ):
        raise ValueError("Use the existing profile for this ID or DLL")
    if not re.fullmatch(r"[a-z][a-z0-9]{0,47}", args.candidate):
        raise ValueError("Invalid candidate ID")
    if any(not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", name) for name in args.feature):
        raise ValueError("Expected feature names without compiler options")
    row = dict(retail=retail, features=sorted(set(args.feature)), instantiate_xml=args.instantiate_xml,
               sdk=adapt.source_digest(source, (".cpp", ".h", ".inl")))
    if args.standard_types:
        row["standard_types"] = True
    if args.overlay:
        row["overlay"] = row.pop("sdk")
        if args.parent_sdk:
            row["parent_sdk"] = sdk.sdk_digest(args.parent_sdk)
    if args.makefile:
        makefile = source / "Makefile"
        if makefile.is_symlink():
            raise ValueError("Expected a regular SDK Makefile")
        objects, = re.findall(r"^Final_Release_OBJS = (.+)$", makefile.read_text(encoding="latin1"), re.M)
        if any(not re.fullmatch(r"Final_Release/[\w.-]+\.obj", obj) for obj in objects.split()):
            raise ValueError("Candidate Makefile must list top-level SDK objects only")
        row["makefile"] = sdk.digest(makefile)
    return args.candidate, row


def generate(args):
    stock = args.bts.resolve(strict=True) / "CvGameCoreDLL"
    mod = args.mod.resolve(strict=True)
    source = (args.sdk or mod / "CvGameCoreDLL").resolve(strict=True)
    target = args.output.absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    parent = args.parent_sdk.resolve(strict=True) if args.parent_sdk else None
    roots = [stock.parent, mod, source]
    if parent:
        roots.append(parent)
        source_names(parent)
    if any(target.resolve().is_relative_to(root) for root in roots):
        raise ValueError("Choose an output path outside the game and SDK")
    if not shutil.which("git"):
        raise FileNotFoundError("Git is required for three-way merges")
    original = args.original or mod / "Assets/CvGameCoreDLL.dll"
    dll = b"" if args.compatible_with and not args.original and not original.exists() else original_dll(original)
    source_names(source, partial=True)
    profile, row = choose_profile(args, dll, source)
    for name, expected in INPUTS["files"].items():
        sdk.require(sdk.digest(stock / name), expected, "BTS 3.19 " + name)
    shared, provider, notices = shared_sources(args.stock)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        work = Path(tmp)
        source = sdk.source_tree(source, stock, INPUTS["files"], row, work, parent)
        source_names(source)
        if args.compatible_with or args.candidate and args.overlay:
            row["sdk"] = sdk.sdk_digest(source)
        names = sdk.input_files(source, row)
        if args.vcproj:
            names = vcproj_files(source, names)
        reserved = SUPPORT | {"x5_provider.cpp", "x5_mod_services.cpp", "x5_external.cpp"}
        collision = {n.lower() for n in names} & {n.lower() for n in reserved}
        if collision:
            raise ValueError(f"Reserved source names {sorted(collision)}")
        print(f"{profile} · {len(names)} SDK files · {row['retail']}", flush=True)
        base, active, native = work / "base", work / "mod", work / "native"
        prepare(stock, INPUTS["files"], base)
        reference(base, shared, native)
        prepare(source, names, active)
        files = sdk.convert_sdk(names, active, base, native, SUPPORT, row, dll)
        linux = {k: v.encode() for k, v in files.items()}
        pe = linux.copy()
        windows.platform_services(pe)
        windows.materialize(pe, provider)
        result = work / "result"
        spec = dict(profile=profile, features=row["features"], original_dll_sha256=row["retail"])
        for platform, inputs in (("linux", linux), ("windows", pe), ("Notices", notices)):
            directory = result / platform
            directory.mkdir(parents=True)
            for name, data in inputs.items():
                (directory / name).write_bytes(data)
            if platform != "Notices":
                spec[platform] = dict(units=[n for n in inputs if n.endswith(".cpp")])
        spec["linux"]["precompile"] = sorted(set(spec["linux"]["units"]) & INPUTS["files"].keys())
        (result / "sources.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="ascii")
        digest = output_digest(result)
        if args.compatible_with:
            import author
            for platform in ("linux", "windows"):
                author.describe(result, platform)
        elif not args.candidate:
            sdk.require(digest, row["output"], "generated Linux and Windows trees")
        target.mkdir()
        result.rename(target)
    print("Source tree SHA-256", digest)
    for platform in ("linux", "windows"):
        print(platform, len(spec[platform]["units"]), "translation units")
    if args.candidate:
        print("Unqualified candidate. Test the ABI, save format and gameplay before requesting support.")
    if args.compatible_with:
        print("SDK inputs match the local adapter. Use build.py --local and test gameplay and save compatibility.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Port a BTS 3.19 mod SDK to x64 on Linux.")
    parser.add_argument("bts", type=Path, help="Beyond the Sword directory containing CvGameCoreDLL")
    parser.add_argument("mod", type=Path, help="mod directory (x86 DLL optional with --compatible-with)")
    parser.add_argument("stock", type=Path, help="bts319-source.zip from gc-1")
    parser.add_argument("output", type=Path, help="new directory outside the installation and SDK")
    parser.add_argument("--sdk", type=Path, help="custom SDK directory containing the mod's C++ files")
    parser.add_argument("--original", type=Path, help="a separate original DLL, for example a second player limit")
    parser.add_argument("--parent-sdk", type=Path, help="parent SDK to layer between stock and the supplied changes")
    parser.add_argument("--overlay", action="store_true", help="candidate sources contain changes to BTS or a parent SDK")
    parser.add_argument("--standard-types", action="store_true", help="candidate needs standard C++ types and typed pointer returns")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate", help="new profile ID for an unrecognized DLL")
    mode.add_argument("--compatible-with", metavar="PROFILE", help="check a custom SDK against a supported built-in adapter")
    parser.add_argument("--feature", action="append", default=[], help="candidate preprocessor symbol")
    project = parser.add_mutually_exclusive_group()
    project.add_argument("--vcproj", action="store_true", help="use Final Release|Win32 from CvGameCoreDLL.vcproj")
    project.add_argument("--makefile", action="store_true", help="select the candidate's Final_Release_OBJS")
    parser.add_argument("--instantiate-xml", action="store_true", help="instantiate external XML loaders")
    try:
        generate(parser.parse_args())
    except (OSError, ValueError, KeyError, ET.ParseError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Port failed: {exc}\n")
