# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LIBRARIES = {"linux": "libCvGameCoreDLL.so", "windows": "X5GameCore.dll"}
LIMIT = 64 << 20


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def filename(profile, package):
    return f"{profile['id']}-{package['os']}-{package['arch']}.zip"


def manifest(profile, package):
    return {**{k: v for k, v in profile.items() if k != "packages"},
            **{k: package[k] for k in ("release", "os", "arch", "library_sha256")}}


def valid_digest(value):
    return re.fullmatch("[0-9a-f]{64}", value) is not None


def validate(index):
    require(index["schema"] == 1 and index["profiles"], "Expected index schema 1 with profiles")
    ids, dlls = set(), set()
    for profile in index["profiles"]:
        key = profile["id"]
        require(re.fullmatch("[a-z][a-z0-9]{0,47}", key) and key not in ids, f"Bad profile ID {key}")
        ids.add(key)
        require(profile["abi"] == 1 and profile["original_dll_sha256"], f"Missing ABI or DLLs in {key}")
        for field in ("name", "version", "sdk", "credits", "license"):
            require(isinstance(profile[field], str) and profile[field].strip(), f"Missing {key}.{field}")
        for digest in profile["original_dll_sha256"]:
            require(valid_digest(digest) and digest not in dlls, f"Invalid or duplicate original in {key}")
            dlls.add(digest)
        seen = set()
        for package in profile["packages"]:
            name = filename(profile, package)
            target = package["os"], package["arch"], package["release"]
            require(target[0] in LIBRARIES and target[1] == "amd64", f"Unsupported target in {name}")
            require(valid_digest(package["library_sha256"]) and valid_digest(package["sha256"]), f"Invalid digest in {name}")
            require(type(package["size"]) is int and 0 < package["size"] <= LIMIT, f"Invalid size in {name}")
            if "signature" in package:
                signature = package["signature"]
                require(isinstance(signature, str) and re.fullmatch("[0-9a-f]{128}", signature),
                        f"Invalid signature format in {name}")
            require(re.fullmatch("gc-[1-9][0-9]{0,8}", package["release"]), f"Invalid tag in {name}")
            require(target not in seen, f"Duplicate {name} in {package['release']}")
            seen.add(target)


def read(path, limit=LIMIT):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
            f"Expected a regular file of at most {limit} bytes at {path}")
    return path.read_bytes()


def check_library(data, system):
    require(128 <= len(data) <= LIMIT, "Invalid library size")
    if system == "linux":
        require(data[:6] == b"\x7fELF\x02\x01" and data[16:20] == b"\x03\x00\x3e\x00",
                "Expected an x86-64 ELF shared object")
    else:
        pos = struct.unpack_from("<I", data, 60)[0]
        require(data[:2] == b"MZ" and pos + 26 <= len(data) and data[pos:pos+6] == b"PE\0\0\x64\x86"
                and data[pos+23] & 0x20 and data[pos+24:pos+26] == b"\x0b\x02",
                "Expected an x64 PE32+ DLL")


def is_notice(name):
    return re.fullmatch(r"Notices/[A-Za-z0-9][A-Za-z0-9._ ()-]*\.(?:md|txt|rtf)", name)


def pack(profile, system, release, source, out):
    lib = LIBRARIES[system]
    data = read(source / lib)
    check_library(data, system)
    entry = dict(os=system, arch="amd64", release=release, library_sha256=sha(data))
    archive = out / filename(profile, entry)
    notice_dir = source / "Notices"
    require(notice_dir.is_dir() and not notice_dir.is_symlink(), f"Missing notices for {archive.name}")
    files = {"GameCore.json": encode(manifest(profile, entry)), "Assets/" + lib: data}
    for path in sorted(notice_dir.iterdir()):
        name = "Notices/" + path.name
        require(is_notice(name), f"Invalid notice {name}")
        files[name] = read(path, 1 << 20)
    require(2 < len(files) <= 64, "Invalid entry count, expected 1 to 62 notices")
    require(len({n.casefold() for n in files}) == len(files), "Duplicate notices")
    with zipfile.ZipFile(archive, "x") as z:
        for name, content in files.items():
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    blob = read(archive)
    return dict(**entry, sha256=sha(blob), size=len(blob))


def verify(profile, entry, folder):
    path = folder / filename(profile, entry)
    data = read(path)
    require(len(data) == entry["size"] and sha(data) == entry["sha256"], f"Wrong archive {path.name}")
    library = "Assets/" + LIBRARIES[entry["os"]]
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(2 < len(names) <= 64 and len(names) == len({n.casefold() for n in names}), "Invalid entry count")
        for item in z.infolist():
            name = item.filename
            limit = LIMIT if name == library else 1 << 20
            require(name in (library, "GameCore.json") or is_notice(name), f"Unexpected file {name}")
            require(0 < item.file_size <= limit and item.external_attr >> 16 == 0o100644,
                    f"Invalid file {name}")
        require(z.testzip() is None, f"Corrupt archive {path.name}")
        require(json.loads(z.read("GameCore.json")) == manifest(profile, entry), "Wrong manifest")
        image = z.read(library)
        check_library(image, entry["os"])
        require(sha(image) == entry["library_sha256"], f"Wrong library in {path.name}")


def require_pair(profile, systems):
    missing = LIBRARIES.keys() - set(systems)
    if systems and missing:
        raise ValueError(f"{profile['id']} needs both platforms, missing {', '.join(sorted(missing))}")


def check(index, release, folder):
    validate(index)
    wanted = set()
    sources = {}
    for profile in index["profiles"]:
        systems = {entry["os"] for entry in profile["packages"] if entry["release"] == release}
        require_pair(profile, systems)
        if systems:
            sources[profile["id"] + "-source.zip"] = profile
        for entry in profile["packages"]:
            if entry["release"] == release:
                verify(profile, entry, folder)
                wanted.add(filename(profile, entry))
    present = {p.name for p in folder.glob("*.zip")}
    if sources.keys() & present:
        require(sources.keys() <= present, "Incomplete source archives")
        for name, profile in sources.items():
            path = profile["id"] + "/sources.json"
            with zipfile.ZipFile(folder / name) as archive:
                require(archive.namelist().count(path) == 1 and archive.getinfo(path).file_size <= (1 << 20),
                        f"Invalid source manifest in {name}")
                spec = json.loads(archive.read(path))
                require(spec["profile"] == profile["id"] and
                        spec["original_dll_sha256"] in profile["original_dll_sha256"], f"Wrong SDK in {name}")
                for system in LIBRARIES:
                    units = spec.get(system, {}).get("units", [])
                    require(units and all(f"{profile['id']}/{system}/{u}" in archive.NameToInfo for u in units),
                            f"Missing {system} sources in {name}")
        present -= sources.keys()
    require(wanted and wanted == present, "Unexpected or missing ZIPs")
    print(f"{release}: {len(wanted)} packages verified")


def build(index, release, source, out):
    validate(index)
    require(re.fullmatch("gc-[1-9][0-9]{0,8}", release), "Expected a release tag such as gc-1")
    for profile in index["profiles"]:
        require_pair(profile, {s for s in LIBRARIES if (source / (s + "-amd64") / profile["id"]).is_dir()})
    out.mkdir(parents=True, exist_ok=False)
    for profile in index["profiles"]:
        for system in LIBRARIES:
            directory = source / (system + "-amd64") / profile["id"]
            if directory.is_dir():
                item = pack(profile, system, release, directory, out)

                if not any(item == {k: v for k, v in old.items() if k != "signature"}
                           for old in profile["packages"]):
                    profile["packages"].append(item)
    check(index, release, out)
    (out / "index.json").write_bytes(encode(index))


def main():
    parser = argparse.ArgumentParser(description="Build or verify GameCore release packages")
    parser.add_argument("--index", type=Path, default=ROOT / "index.json")
    commands = parser.add_subparsers(dest="action", required=True)
    package = commands.add_parser("build")
    package.add_argument("release")
    package.add_argument("source", type=Path)
    package.add_argument("out", type=Path)
    test = commands.add_parser("check")
    test.add_argument("release", nargs="?")
    test.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    index = json.loads(read(args.index, 1 << 20))
    if args.action == "build":
        build(index, args.release, args.source, args.out)
    elif args.release and args.folder:
        check(index, args.release, args.folder)
    elif args.release or args.folder:
        parser.error("check requires both a tag and a directory")
    else:
        validate(index)
        print(f"{len(index['profiles'])} profiles verified")


if __name__ == "__main__":
    main()
