# SPDX-License-Identifier: MIT
import contextlib
import ctypes
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

import build


class SourceBuild(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.sources = self.root / "source bundle"
        self.sdk = self.sources / "linux"
        self.sdk.mkdir(parents=True)
        self.config = {"units": ["base.cpp", "extra.cpp"], "precompile": ["base.cpp"], "cpp20": ["extra.cpp"]}
        self.spec = {"features": ["TEST_BUILD"], "linux": self.config}
        for name in self.config["units"]:
            (self.sdk / name).touch()

    def save(self):
        (self.sources / "sources.json").write_text(json.dumps(self.spec), encoding="utf-8")

    def test_exact_sources(self):
        self.save()
        self.assertEqual(build.recipe(self.sources, "linux"), (["TEST_BUILD"], self.config))
        (self.sdk / "stray.cpp").touch()
        with self.assertRaises(ValueError):
            build.recipe(self.sources, "linux")

    def test_invalid_recipe(self):
        for key, value in [("units", ["../base.cpp"]), ("units", ["base.cpp"] * 2),
                           ("cpp20", ["base.cpp"]), ("precompile", ["stray.cpp"]),
                           ("optimization", 0), ("optimization", 3), ("optimization", True),
                           ("ndebug", "false"), ("lto", 1),
                           ("boost_thread", ["../outside.cpp"]), ("boost_thread", ["a/b.cpp", "c/b.cpp"])]:
            with self.subTest(key=key, value=value):
                self.spec["linux"] = dict(self.config, **{key: value})
                self.save()
                with self.assertRaises(ValueError):
                    build.recipe(self.sources, "linux")
        self.spec.update(linux=self.config, features=["-options"])
        self.save()
        with self.assertRaises(ValueError):
            build.recipe(self.sources, "linux")

    def test_windows_optimization(self):
        shutil.copytree(self.sdk, self.sources / "windows")
        cfg = self.spec["windows"] = dict(units=self.config["units"], optimization=1, ndebug=False)
        self.save()
        self.assertEqual(build.recipe(self.sources, "windows"), (["TEST_BUILD"], cfg))
        cfg["lto"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "Linux"):
            build.recipe(self.sources, "windows")

    def gcc_args(self):
        if not sys.platform.startswith("linux") or sys.version_info[:2] != (3, 14) or not shutil.which("g++"):
            self.skipTest("Smoke test needs Linux x64, GCC and CPython 3.14 development files")
        prefix = Path(sys.base_prefix)
        if not (prefix / "include/python3.14/Python.h").is_file() or not (prefix / "lib/libpython3.14.so").is_file():
            self.skipTest("Missing CPython headers or shared library")
        compiler = self.root / "g++"
        compiler.symlink_to(shutil.which("g++"))
        args = SimpleNamespace(system="linux", source=self.sources, python=prefix, pybind11=self.root,
                               cxx=os.path.relpath(compiler), jobs=2, output=self.root / "build")
        (self.root / "pybind11").mkdir()
        (self.root / "pybind11/pybind11.h").touch()
        return args

    def test_lto_and_explicit_header(self):
        args = self.gcc_args()
        args.jobs = 1
        self.config.pop("cpp20")
        self.config.update(lto=True, optimization=1, ndebug=False)
        self.save()
        (self.sdk / "CvGameCoreDLL.h").write_text(
            '#if defined(NDEBUG) || !defined(__OPTIMIZE__)\n#error Wrong flags\n#endif\n'
            'int extra();\n')
        (self.sdk / "base.cpp").write_text('extern "C" int answer() { return extra() + 1; }\n')
        (self.sdk / "extra.cpp").write_text('#include "CvGameCoreDLL.h"\nint extra() { return 41; }\n')
        with contextlib.redirect_stdout(io.StringIO()):
            build.build(args)
        self.assertEqual(ctypes.CDLL(str(args.output / "libCvGameCoreDLL.so")).answer(), 42)
        self.assertFalse((args.output / "sdk/CvGameCoreDLL.h.gch").exists())

    def test_gcc(self):
        args = self.gcc_args()
        self.config.update(boost_thread=["lib/thread.cpp"], local_allocator=True, features=["TARGET_FEATURE"])
        (self.sdk / "lib").mkdir()
        (self.sdk / "lib/thread.cpp").write_text('extern "C" int first_value() { return 40; }\n')
        self.save()
        (self.sdk / "CvGameCoreDLL.h").write_text('extern "C" int first_value();\n')
        (self.sdk / "base.cpp").write_text('#ifdef TARGET_FEATURE\nextern "C" int value() { return first_value()+1; }\n#endif\n')
        (self.sdk / "extra.cpp").write_text('consteval int one() { return 1; }\nextern "C" int value();\n'
                                             'extern "C" int answer() { return value() + one(); }\n')
        with contextlib.redirect_stdout(io.StringIO()):
            build.build(args)
        lib = ctypes.CDLL(str(args.output / "libCvGameCoreDLL.so"))
        self.assertEqual(lib.answer(), 42)
        self.assertFalse(hasattr(lib, "first_value"))
        with self.assertRaises(FileExistsError):
            build.build(args)


if __name__ == "__main__":
    unittest.main()
