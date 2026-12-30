from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import port
from porter import adapt, normalize, sdk


class ModPort(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.mod = self.root / "Test mod"
        self.src = self.mod / "CvGameCoreDLL"
        self.src.mkdir(parents=True)
        for name in ("CvGameCoreDLL.h", "CvGame.cpp", "CvGlobals.cpp"):
            (self.src / name).write_bytes(b"int value;\r\n")
        self.args = SimpleNamespace(candidate=None, compatible_with=None, feature=[], instantiate_xml=False, makefile=False, vcproj=False,
                                    overlay=False, standard_types=False, parent_sdk=None, original=None,
                                    mod=self.mod, bts=self.root, sdk=None, output=self.root / "out")
        self.dll = bytearray(256)
        self.dll[:2] = b"MZ"
        struct.pack_into("<I", self.dll, 60, 128)
        struct.pack_into("<4sH", self.dll, 128, b"PE\0\0", 0x14C)
        struct.pack_into("<HH", self.dll, 150, 0x2000, 0x10B)

    def test_require_original_dll(self):
        path = self.root / "original.dll"
        path.write_bytes(self.dll)
        self.assertEqual(port.original_dll(path), self.dll)
        for offset in (0, 60, 128, 132, 151, 152):
            bad = self.dll.copy()
            bad[offset] = 0
            path.write_bytes(bad)
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                port.original_dll(path)
        path.write_bytes(self.dll[:153])
        with self.assertRaises(ValueError):
            port.original_dll(path)

    def test_source_names(self):
        self.assertEqual(len(port.source_names(self.src)), 3)
        (self.src / "cVgame.cpp").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            port.source_names(self.src)
        (self.src / "cVgame.cpp").unlink()
        (self.src / "foreign.h").symlink_to(self.src / "CvGameCoreDLL.h")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            port.source_names(self.src)

    def test_select_known_profile_and_verify_input(self):
        self.args.candidate = "example1"
        profile, row = port.choose_profile(self.args, self.dll, self.src)
        with patch.dict(port.INPUTS, profiles={profile: row}):
            self.args.candidate = "example2"
            with self.assertRaises(ValueError):
                port.choose_profile(self.args, self.dll, self.src)
            self.args.candidate = None
            self.assertEqual(port.choose_profile(self.args, self.dll, self.src), (profile, row))
            self.assertEqual(sdk.input_files(self.src, row), port.source_names(self.src))
            (self.src / "CvGame.cpp").write_bytes(b"int changed;")
            with self.assertRaisesRegex(ValueError, "mod SDK"):
                sdk.input_files(self.src, row)
            with self.assertRaisesRegex(ValueError, "No matching"):
                port.choose_profile(self.args, self.dll + b"x", self.src)
            self.args.feature = ["CUSTOM"]
            with self.assertRaisesRegex(ValueError, "settings"):
                port.choose_profile(self.args, self.dll, self.src)

    def test_candidates_cannot_replace_published_profiles(self):
        published = json.loads((port.TOOLS.parent / "index.json").read_bytes())["profiles"]
        for entry in published:
            self.args.candidate = entry["id"]
            with self.subTest(profile=entry["id"]), self.assertRaises(ValueError):
                port.choose_profile(self.args, self.dll, self.src)
        for name, row in port.INPUTS["profiles"].items():
            record, = (entry for entry in published if entry["id"] == name)
            self.assertIn(row["retail"], record["original_dll_sha256"])

    def test_candidate_features_and_id(self):
        for value in ("../path", "", "2.0", "test port"):
            self.args.candidate = value
            with self.subTest(candidate=value), self.assertRaisesRegex(ValueError, "candidate ID"):
                port.choose_profile(self.args, self.dll, self.src)
        self.args.candidate = "example"
        self.args.feature = ["-O3"]
        with self.assertRaisesRegex(ValueError, "feature"):
            port.choose_profile(self.args, self.dll, self.src)
        self.args.feature = ["Z", "A", "A"]
        self.args.instantiate_xml = True
        _, row = port.choose_profile(self.args, self.dll, self.src)
        self.assertTrue(row["instantiate_xml"])
        self.assertEqual(row["features"], ["A", "Z"])
        self.assertEqual(row["retail"], sha256(self.dll).hexdigest())

    def test_read_release_objects_without_running_make(self):
        self.args.candidate = "example"
        self.args.makefile = True
        makefile = self.src / "Makefile"
        makefile.write_bytes(b"Final_Release_OBJS = Final_Release/CvGame.obj\nall:\n\tfalse\n")
        _, row = port.choose_profile(self.args, self.dll, self.src)
        self.assertEqual(sdk.input_files(self.src, row), {"CvGameCoreDLL.h", "CvGame.cpp"})
        makefile.write_bytes(b"Final_Release_OBJS = Final_Release/CvGame.obj other.obj\n")
        with self.assertRaisesRegex(ValueError, "release project"):
            sdk.input_files(self.src, row)
        with self.assertRaisesRegex(ValueError, "top-level"):
            port.choose_profile(self.args, self.dll, self.src)

    def test_known_project_checks_both_source_and_project(self):
        project = self.src / "CvGameCoreDLL.vcproj"
        def write(items):
            project.write_text('<VisualStudioProject Name="CvGameCoreDLL"><Files>' + items +
                               '</Files></VisualStudioProject>')
            return dict(sdk=adapt.source_digest(self.src, (".cpp", ".h", ".inl")),
                        vcproj=sdk.digest(project))
        unit = '<File RelativePath=".\\CvGame.cpp"/>'
        spec = write(unit)
        self.assertEqual(sdk.input_files(self.src, spec), {"CvGameCoreDLL.h", "CvGame.cpp"})
        write('<File RelativePath="CvGlobals.cpp"/>')
        with self.assertRaisesRegex(ValueError, r"Visual C\+\+ project"):
            sdk.input_files(self.src, spec)
        for invalid in [unit + unit, '<File RelativePath="missing.cpp"/>',
                        '<File RelativePath="sub\\CvGame.cpp"/>', '<File RelativePath="CvGame.cpp">'
                        '<FileConfiguration ExcludedFromBuild="true"/></File>']:
            with self.subTest(files=invalid), self.assertRaisesRegex(ValueError, "translation unit"):
                sdk.input_files(self.src, write(invalid))

    def test_player_map_preserves_initialized_entries(self):
        source = "int settlersMaps[2][1][1] = {{{3}},{{5}}};\nint unrelated[2][1][1] = {};"
        expected = source.replace("settlersMaps[2]", "settlersMaps[MAX_PLAYERS]")
        self.assertEqual(adapt.adapt_source("Test.cpp", source), expected)
        self.assertEqual(adapt.adapt_source("Test.cpp", expected), expected)

    def test_visual_cpp_release_uses_only_selected_files(self):
        path = self.src / "CvGameCoreDLL.vcproj"
        self.assertIn("CvGlobals.cpp", port.source_names(self.src))
        project = r"""<VisualStudioProject>
          <Configurations><Configuration Name="Final Release|Win32"/></Configurations>
          <Files><Filter>
            <File RelativePath=".\CvGame.cpp"><FileConfiguration Name="Debug|Win32" ExcludedFromBuild="TRUE"/></File>
            <File RelativePath=".\Unused.cpp"><FileConfiguration Name="Final Release|Win32" ExcludedFromBuild="true"/></File>
          </Filter></Files>
        </VisualStudioProject>"""
        path.write_text(project)
        names = port.source_names(self.src)
        self.assertEqual(port.vcproj_files(self.src, names), {"CvGame.cpp", "CvGameCoreDLL.h"})
        for invalid in ("Absent.cpp", r"sub\CvGame.cpp", "other.c"):
            path.write_text(project.replace("CvGame.cpp", invalid))
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "Unsupported"):
                port.vcproj_files(self.src, names)
        path.write_text(project.replace("Final Release", "Release"))
        with self.assertRaisesRegex(ValueError, "configuration"):
            port.vcproj_files(self.src, names)

    def test_exported_enums_also_compile_outside_the_main_header(self):
        raw = "enum DllExport Extra { NO_EXTRA = -1 };\nenum Keep : int { YES };\n"
        result = sdk.bind_enum_types(raw, {"Extra", "Keep"})
        self.assertIn('#include "x2_win32_compat.h"', result)
        self.assertIn("enum DllExport Extra : int", result)
        self.assertEqual(sdk.bind_enum_types(result, {"Extra", "Keep"}), result)
        self.assertEqual(sdk.bind_enum_types("enum A { X };", {"A"}), "enum A : int { X };")

    def test_readonly_members_use_the_readonly_binding(self):
        shim = "x2_boost_python.h"
        header = ("\ttemplate <class M>\n\tclass_& def_readwrite(const char* name, M member) "
                  "{ m_class.def_readwrite(name, member); return *this; }\n")
        files = {shim: header, "Info.cpp": 'info.def_readonly("name", &Info::name);'}
        sdk.bind_readonly(files)
        self.assertIn(header, files[shim])
        self.assertEqual(files[shim].count("m_class.def_readwrite("), 1)
        self.assertIn("m_class.def_readonly(name, member);", files[shim])
        files[shim] = header.replace("m_class.", "renamed.")
        with self.assertRaisesRegex(ValueError, "member binding"):
            sdk.bind_readonly(files)

    def test_pinned_stock_archive(self):
        archive = self.root / "stock.zip"
        archive.write_bytes(b"Not a ZIP")
        with self.assertRaisesRegex(ValueError, "BTS x64 source archive"):
            port.shared_sources(archive)

    def test_output_must_be_new_and_separate(self):
        for path in (self.mod, self.src, self.root / "missing"):
            if not path.exists():
                path.symlink_to(self.root / "absent")
            self.args.output = path
            with self.assertRaises(FileExistsError):
                port.generate(self.args)
        for path in (self.src / "out", self.mod / "out", self.root / "out"):
            self.args.output = path
            with self.assertRaisesRegex(ValueError, "outside"):
                port.generate(self.args)
            self.assertFalse(path.exists())

    def test_digest_includes_paths_and_data(self):
        tree = port.output_digest(self.src)
        source = self.src / "CvGame.cpp"
        other = self.src / "Other.cpp"
        source.rename(other)
        self.assertNotEqual(port.output_digest(self.src), tree)
        other.rename(source)
        self.assertEqual(port.output_digest(self.src), tree)
        source.write_bytes(b"int updated;")
        self.assertNotEqual(port.output_digest(self.src), tree)

    def test_three_way_merge(self):
        paths = [self.root / p for p in ("mod", "base", "native")]
        for path, text in zip(paths, ("mod\nb\nc\n", "a\nb\nc\n", "a\nb\nnative\n")):
            path.write_text(text)
        self.assertEqual(sdk.merge(*paths), "mod\nb\nnative\n")
        paths[2].write_text("different\nb\nc\n")
        with self.assertRaisesRegex(ValueError, "overlapping"):
            sdk.merge(*paths)

    def test_formatted_text_uses_destination_capacity(self):
        call = 'x2_swprintf(tmp, gDLL->getText("KEY").GetCString());'
        self.assertIn("sizeof(tmp)", port.shared_text(call))
        self.assertIn("remaining(buf)", port.shared_text(call + "\nwcscat(buf, tmp);"))
        self.assertNotIn("remaining(buf)", port.shared_text(call + "\nwcscat(buf, other);"))

    def test_widths_and_ownership(self):
        result, count = normalize.long32('unsigned long bits; long long t; const char *s = "long";')
        self.assertEqual(count, 1)
        self.assertEqual(result, 'std::uint32_t bits; long long t; const char *s = "long";')
        files = {"CvString.h": "\tCvWStringBuffer()\n",
                 "text.cpp": 'void f(CvWStringBuffer& text) { logBBAI("%S", text); }'}
        sdk.bind_format_buffers(files)
        self.assertIn("= delete;", files["CvString.h"])
        self.assertIn("CvWStringBuffer::textArgument(text)", files["text.cpp"])

    def test_paging_requires_a_known_lifetime_contract(self):
        code = ("new GraphicsPagingInfo[iNewSize];\nstatic int iSearchStartHintIndex = 0;\n"
                "if (iPageTableSize <= iNumPagedInPlots++) grow();\nreturn findFreePagingTableSlot();")
        result = adapt.graphics_paging(code)
        self.assertIn("new GraphicsPagingInfo[iNewSize]();", result)
        self.assertLess(result.index("slot < 0"), result.index("++iNumPagedInPlots"))
        with self.assertRaises(ValueError):
            adapt.graphics_paging(code.replace("grow();", "return findFreePagingTableSlot();"))
