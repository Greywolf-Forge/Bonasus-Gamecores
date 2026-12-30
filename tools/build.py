# SPDX-License-Identifier: MIT
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess


def recipe(root, system):
    spec = json.loads((root / "sources.json").read_bytes())
    config = spec[system]
    units = config["units"]
    if not isinstance(units, list) or not units or len(set(units)) != len(units) or any(
        not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*\.cpp", name) for name in units
    ):
        raise ValueError("Invalid translation unit list")
    if set(units) != {p.name for p in (root / system).glob("*.cpp")}:
        raise ValueError("Source tree differs from the translation unit list")
    for option in ("precompile", "cpp20", "hidden"):
        if not set(config.get(option, [])) <= set(units):
            raise ValueError(f"Unknown translation unit in {option}")
    if set(config.get("cpp20", [])) & set(config.get("precompile", [])):
        raise ValueError("A C++20 unit cannot use the C++17 precompiled header")
    if "optimization" in config and (type(config["optimization"]) is not int or config["optimization"] not in (1, 2)):
        raise ValueError("Expected optimization level 1 or 2")
    for key in ("ndebug", "lto"):
        if key in config and type(config[key]) is not bool:
            raise ValueError(f"Expected a boolean for {key}")
    if config.get("lto") and system != "linux":
        raise ValueError("Link-time optimization is only supported for Linux")
    threads = config.get("boost_thread", [])
    if threads:
        if system != "linux" or len(threads) != len(set(threads)) or any(
            not re.fullmatch(r"[a-zA-Z0-9_]+/[a-zA-Z0-9_]+\.cpp", name) for name in threads
        ):
            raise ValueError("Invalid Boost.Thread units")
        if len({Path(s).stem for s in threads}) != len(threads):
            raise ValueError("Duplicate Boost.Thread object")
    features = config.get("features", spec["features"])
    for feature in features:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", feature):
            raise ValueError(f"Invalid feature {feature}")
    return features, config


def build(args):
    if args.jobs < 1:
        raise ValueError("Expected a positive job count")
    windows = args.system == "windows"
    features, cfg = recipe(args.source, args.system)
    local = getattr(args, "local", False)
    if local:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import author
        descriptor = author.describe(args.source, args.system)
    cxx = args.cxx or ("x86_64-w64-mingw32-g++" if windows else "g++")
    executable = shutil.which(cxx)
    if executable is None:
        raise FileNotFoundError(f"Compiler not found: {cxx}")
    cxx = str(Path(executable).absolute())
    machine = subprocess.check_output([cxx, "-dumpmachine"], text=True).strip()
    if not machine.startswith("x86_64-") or ("mingw" if windows else "linux") not in machine:
        raise ValueError(f"Wrong compiler target {machine}")
    py, work = args.python.resolve(), args.output.resolve()
    headers = py / ("include" if windows else "include/python3.14")
    if not (headers / "Python.h").is_file() or not (args.pybind11 / "pybind11/pybind11.h").is_file():
        raise ValueError("Expected CPython 3.14 and pybind11 headers")
    if work.is_relative_to((args.source / args.system).resolve()):
        raise ValueError("Choose an output directory outside the source tree")
    work.mkdir(parents=True, exist_ok=False)
    sdk = work / "sdk"
    shutil.copytree(args.source / args.system, sdk)
    level = cfg.get("optimization", 1 if cfg.get("cpp20") else 2)
    flags = ["-std=c++17", "-Dregister=", "-DFINAL_RELEASE=1", "-D_USRDLL=1",
             "-mfpmath=387", "-fno-tree-vectorize", "-ftrivial-auto-var-init=zero",
             "-Wno-deprecated-declarations", "-Wno-template-body", "-fwrapv",
             f"-O{level}", "-I" + str(sdk),
             "-I" + str(args.pybind11.resolve()), "-isystem", str(headers),
             f"-ffile-prefix-map={sdk}=.", *("-D" + f for f in features)]
    if cfg.get("ndebug", True):
        flags.append("-DNDEBUG")
    if windows:
        flags.extend(["-g0", "-Wa,-mbig-obj"])
    else:
        flags.append("-fPIC")
        if cfg.get("lto"):
            flags.extend(["-fno-semantic-interposition", "-fno-plt", "-flto", "-fno-fat-lto-objects", "-g1"])
        if cfg.get("boost_thread"):
            flags.append("-pthread")
        if cfg.get("local_allocator"):
            flags.append("-fno-sized-deallocation")



    pch = work / "pch.h"

    def compile_one(name):
        options = []
        source = str(sdk / name) if windows else name
        obj = (work / "objects" / name).with_suffix(".o")
        obj.parent.mkdir(parents=True, exist_ok=True)
        if name == pch.name:
            source = str(pch)
            obj = pch.with_suffix(".h.gch")
            options = ["-x", "c++-header"]
        elif name in cfg.get("precompile", []):
            options = ["-include", str(pch), "-Werror=invalid-pch"]
        if name in cfg.get("cpp20", []):
            options.append("-std=c++20")
        if name in cfg.get("hidden", []):
            options.append("-fvisibility=hidden")
        log = work / (name + ".log")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("wb") as stream:
            cmd = [cxx, *flags, *options, "-c", source, "-o", str(obj)]
            if subprocess.run(cmd, cwd=sdk, stdout=stream, stderr=stream).returncode:
                raise RuntimeError(f"Compilation failed for {name}. See {log}")
        return obj

    if cfg.get("precompile"):
        pch.write_text('#include "CvGameCoreDLL.h"\n', encoding="ascii")
        compile_one(pch.name)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        threads = list(pool.map(compile_one, cfg.get("boost_thread", [])))
        objects = list(pool.map(compile_one, cfg["units"]))
    name = "X5GameCore.dll" if windows else "libCvGameCoreDLL.so"
    if windows:

        link = ["-Wl,--no-insert-timestamp,--export-all-symbols,--disable-auto-image-base"]
        libs = [py / "libs/python314.lib", "-lpsapi"]
        if args.mingw_lib:
            libs.insert(0, "-L" + str(args.mingw_lib.resolve()))
    else:
        link = ["-Wl,-z,defs", "-Wl,-soname," + name]
        libs = [f"-L{py}/lib", f"-Wl,-rpath,{py}/lib", "-lpython3.14", "-ldl", "-lm"]
        if threads:
            archive = work / "libboost_thread.a"
            subprocess.run(["ar", "rcs", archive, *threads], check=True)
            link.append("-Wl,--exclude-libs," + archive.name)
            libs.insert(0, archive)
        else:
            libs.append("-pthread")
        if cfg.get("lto"):

            link.extend(["-fPIC", f"-O{level}", "-g", f"-flto={min(args.jobs, 4)}", "-Wl,--as-needed"])
        if cfg.get("lto") or cfg.get("local_allocator"):
            link.append("-Wl,-Bsymbolic-functions")
        if cfg.get("local_allocator"):
            symbols = work / "local.map"
            symbols.write_text("{ local: _ZnwmRKSt9nothrow_t; };\n", encoding="ascii")
            link.append("-Wl,--version-script=" + str(symbols))
    image = work / name
    if local:
        def compile_stamp(source, obj):
            subprocess.run([cxx, *flags, "-c", source, "-o", obj], check=True)
        objects.append(author.build_stamp(work, descriptor, compile_stamp))
    subprocess.run([cxx, "-shared", *link, "-o", image, *objects, *libs], check=True)
    if local:
        author.record(work, descriptor, image)
    print(f"{len(objects) + len(threads)} files compiled")
    print(sha256(image.read_bytes()).hexdigest(), image.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compile a GameCore source bundle on Linux with GCC or MinGW-w64.")
    parser.add_argument("source", type=Path)
    parser.add_argument("system", choices=("linux", "windows"))
    parser.add_argument("output", type=Path, help="new directory for build products")
    parser.add_argument("--python", type=Path, required=True, help="target CPython 3.14 prefix")
    parser.add_argument("--pybind11", type=Path, required=True, help="pybind11 include directory")
    parser.add_argument("--cxx", help="compiler executable")
    if Path(__file__).with_name("author.py").is_file():
        parser.add_argument("--local", action="store_true", help="embed a compatible built-in adapter contract")
    parser.add_argument("--mingw-lib", type=Path, help="additional MinGW runtime library directory")
    parser.add_argument("-j", "--jobs", type=int, default=2)
    build(parser.parse_args())
