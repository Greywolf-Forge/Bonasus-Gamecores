# SPDX-License-Identifier: MIT
"""Package a local GameCore using the player's built-in SDK adapter."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import struct
import tempfile


LIBRARIES = {"linux": "libCvGameCoreDLL.so", "windows": "X5GameCore.dll"}
ABI = "x5_sdk_adapter_v1"
RECEIPT = "gamecore.json"


def original_dll(path):
    dll = path.read_bytes()
    if len(dll) >= 64 and dll.startswith(b"MZ"):
        offset, = struct.unpack_from("<I", dll, 60)
        if 64 <= offset <= len(dll) - 26 and dll[offset:offset+4] == b"PE\0\0":
            machine, = struct.unpack_from("<H", dll, offset + 4)
            flags, magic = struct.unpack_from("<HH", dll, offset + 22)
            if machine == 0x14C and flags & 0x2000 and magic == 0x10B:
                return dll
    raise ValueError(f"Expected a 32-bit Windows GameCore DLL at {path}")


def contract_inputs(spec, system, files):
    settings = [ABI, system, "amd64", spec["profile"], spec["features"], spec[system]]
    out = sha256(json.dumps(settings, sort_keys=True, separators=(",", ":")).encode())
    for name, data in sorted(files):
        if (re.fullmatch(r"Cv[A-Za-z0-9_]+\.cpp", name) and
                not name.startswith(("CvDLL", "CvXML", "CvGameCoreDLL"))):
            continue
        out.update(name.encode() + b"\0" + sha256(data).digest())
    return out.hexdigest()


def contract(source, system):
    spec = json.loads((source / "sources.json").read_bytes())
    files = []
    for path in (source / system).iterdir():
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Expected a regular SDK input: {path.name}")
        files.append((path.name, path.read_bytes()))
    return contract_inputs(spec, system, files)


def profiles():
    return json.loads(Path(__file__).with_name("porter").joinpath("inputs.json").read_bytes())["profiles"]


def describe(source, system):
    profile = json.loads((source / "sources.json").read_bytes())["profile"]
    adapter = profiles().get(profile, {})
    expected = adapter.get("contracts", {}).get(system)
    if not expected:
        raise ValueError(f"No qualified local adapter for {profile} on {system}")
    published = adapter.get("source_contracts", {}).get(system)
    if contract(source, system) not in (expected, published):
        raise ValueError(f"Incompatible SDK headers, bindings or build recipe for {profile}")
    return dict(schema=1, abi=ABI, adapter=profile, contract=expected,
                os=system, arch="amd64", requires=["classic-campaign-v1"])


def build_stamp(work, descriptor, compiler):
    source = work / "contract.cpp"
    obj = work / "contract.o"
    source.write_text('__attribute__((used,section(".x5sdk"),aligned(1)))\n'
                      f'static const char contract[] = "{ABI}/{descriptor["contract"]}";\n', encoding="ascii")
    compiler(source, obj)
    return obj


def record(work, descriptor, image):
    data = image.read_bytes()
    descriptor.update(library_sha256=sha256(data).hexdigest(), bytes=len(data))
    (work / RECEIPT).write_text(json.dumps(descriptor, indent=2) + "\n", encoding="ascii")


def package(args):
    for label in (args.id, args.version, args.variant, args.saves):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}", label):
            raise ValueError(f"Invalid local identifier {label!r}")
    marker = f"bonasus.local.v1\n{args.id}\n".encode()
    if args.original:
        if args.original.name.casefold() == "bonasusgamecore.source":
            marker = args.original.read_bytes()
        else:
            rules = sha256(original_dll(args.original)).hexdigest()
            marker = None
    if marker is not None:
        rules = sha256(b"bonasus.gamecore.source.v1\0" + marker).hexdigest()
    target = args.output.resolve()
    if target.exists():
        raise ValueError("Choose a new folder for the local package")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        root = Path(tmp) / "package"
        top = root / "Bonasus" / f"{args.id}-{args.variant}-{args.version}"
        if marker is not None:
            (root / "Assets").mkdir(parents=True)
            (root / "Assets/BonasusGameCore.source").write_bytes(marker)
        adapter = None
        for build in args.build:
            meta = json.loads((build / RECEIPT).read_bytes())
            system = meta["os"]
            expected = profiles().get(meta["adapter"], {}).get("contracts", {}).get(system)
            if (system not in LIBRARIES or not expected or meta["contract"] != expected or
                    meta["schema"] != 1 or meta["abi"] != ABI or meta["arch"] != "amd64" or
                    meta["requires"] != ["classic-campaign-v1"]):
                raise ValueError("Build does not match a supported adapter and target")
            if adapter is not None and meta["adapter"] != adapter:
                raise ValueError("Platform builds must use the same SDK adapter")
            adapter = meta["adapter"]
            image = build / LIBRARIES[system]
            if image.stat().st_size != meta["bytes"] or sha256(image.read_bytes()).hexdigest() != meta["library_sha256"]:
                raise ValueError("The GameCore changed since the build")
            meta.update(id=args.id, version=args.version, variant=args.variant, saves=args.saves, rules=rules)
            folder = top / (system + "-amd64")
            folder.mkdir(parents=True)
            shutil.copyfile(image, folder / image.name)
            (folder / RECEIPT).write_text(json.dumps(meta, indent=2) + "\n", encoding="ascii")
        root.rename(target)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("build", type=Path, nargs="+", help="output folders from build.py --local")
    parser.add_argument("--id", required=True, help="stable mod identifier")
    parser.add_argument("--variant", default="standard")
    parser.add_argument("--version", required=True)
    parser.add_argument("--saves", required=True, help="change this ID for an incompatible save format")
    parser.add_argument("--original", type=Path, help="installed x86 DLL or source receipt, omit to create a receipt")
    package(parser.parse_args())
