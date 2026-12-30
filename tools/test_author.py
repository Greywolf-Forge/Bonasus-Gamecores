# SPDX-License-Identifier: MIT
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import author


class LocalGameCore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "source"
        self.units = {"CvGame.h": b"struct CvGame {};\n", "CvGame.cpp": b"int x = 1;\n",
                      "CvDLLUtility.cpp": b"void call();\n", "CvXMLLoadUtility.cpp": b"int load();\n",
                      "provider.cpp": b"int provider();\n", "CvGameCoreDLL.cpp": b"int setup();\n"}
        self.systems = ["linux", "windows"]
        self.spec = dict(profile="original", features=["FOO"])
        for system in self.systems:
            dest = self.src / system
            dest.mkdir(parents=True)
            for name, data in self.units.items():
                (dest / name).write_bytes(data)
            self.spec[system] = dict(units=sorted(n for n in self.units if n.endswith(".cpp")))
        (self.src / "sources.json").write_text(json.dumps(self.spec))
        self.raw = {s: author.contract(self.src, s) for s in self.systems}
        self.published = {}
        for system in self.systems:
            files = dict(self.units)
            files["CvGame.h"] += b"// File provenance\n"
            self.published[system] = author.contract_inputs(self.spec, system, files.items())
        mapping = {"original": dict(contracts=self.raw, source_contracts=self.published)}
        check = patch.object(author, "profiles", return_value=mapping)
        check.start()
        self.addCleanup(check.stop)

    def test_explicit_source_forms_use_one_contract(self):
        self.assertNotEqual(self.raw["linux"], self.raw["windows"])
        for system in self.systems:
            self.assertNotEqual(self.raw[system], self.published[system])
            self.assertEqual(self.raw[system], author.describe(self.src, system)["contract"])
            (self.src / system / "CvGame.cpp").write_text("int x = 41;\n")
            self.assertEqual(self.raw[system], author.describe(self.src, system)["contract"])
            (self.src / system / "CvGame.h").write_bytes(self.units["CvGame.h"] + b"// File provenance\n")
            self.assertEqual(self.raw[system], author.describe(self.src, system)["contract"])

    def test_changed_bindings_recipe_and_headers_are_rejected(self):
        for name, data in self.units.items():
            if name == "CvGame.cpp":
                continue
            path = self.src / "linux" / name
            path.write_bytes(data + b"\n")
            with self.subTest(file=name), self.assertRaisesRegex(ValueError, "Incompatible"):
                author.describe(self.src, "linux")
            path.write_bytes(data)
        self.spec["features"].append("WIDER_ABI")
        (self.src / "sources.json").write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            author.describe(self.src, "windows")
        del self.spec["features"][-1]
        self.spec["profile"] = "untested"
        (self.src / "sources.json").write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(ValueError, "No qualified"):
            author.describe(self.src, "windows")

    def test_release_metadata_and_stable_source(self):
        builds = []
        for system in self.systems:
            dest = self.root / system
            dest.mkdir()
            image = dest / author.LIBRARIES[system]
            image.write_bytes(system.encode())
            author.record(dest, author.describe(self.src, system), image)
            builds.append(dest)
        args = SimpleNamespace(id="new", variant="large", version="1", saves="v1", original=None,
                               build=builds, output=self.root / "package")
        with contextlib.redirect_stdout(io.StringIO()):
            author.package(args)
        marker = args.output / "Assets/BonasusGameCore.source"
        rules = sha256(b"bonasus.gamecore.source.v1\0" + marker.read_bytes()).hexdigest()
        for system in self.systems:
            dest = args.output / "Bonasus/new-large-1" / (system + "-amd64")
            record = json.loads((dest / "gamecore.json").read_bytes())
            self.assertEqual(rules, record["rules"])
            self.assertEqual(self.raw[system], record["contract"])
        args.original = marker
        args.version = "2"
        args.output = self.root / "update"
        with contextlib.redirect_stdout(io.StringIO()):
            author.package(args)
        self.assertEqual(marker.read_bytes(), (args.output / "Assets" / marker.name).read_bytes())
        args.output = self.root / "bad"
        manifest = builds[0] / "gamecore.json"
        old = json.loads(manifest.read_bytes())
        for field, value in (("contract", self.raw["windows"]), ("arch", "x86"), ("abi", "unexpected"),
                             ("requires", ["unavailable"]), ("bytes", 1), ("library_sha256", "0" * 64)):
            manifest.write_text(json.dumps({**old, field: value}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                author.package(args)
            self.assertFalse(args.output.exists())


if __name__ == "__main__":
    unittest.main()
