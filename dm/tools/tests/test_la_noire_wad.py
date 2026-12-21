import importlib.util
import io
import pathlib
import struct
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "dm/gfx/tools/la_noire_wad.py"
SPEC = importlib.util.spec_from_file_location("la_noire_wad", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def make_wad():
    # Two table rows at 0x08..0x20, contiguous payloads, then the name table.
    first = b"VFP!"
    second = b"OTHER"
    table_end = 8 + 2 * 12
    first_offset = table_end
    second_offset = first_offset + len(first)
    names_at = second_offset + len(second)
    names = (
        struct.pack("<H", len(b"out/graphicsdata/programs.vfp.nx"))
        + b"out/graphicsdata/programs.vfp.nx"
        + struct.pack("<H", len(b"out/readme.bin"))
        + b"out/readme.bin"
    )
    raw = bytearray(b"WAD\x01" + struct.pack("<I", 2))
    raw += struct.pack("<III", 0x1A09464A, first_offset, len(first))
    raw += struct.pack("<III", 0x12345678, second_offset, len(second))
    raw += first + second + names
    assert len(raw) == names_at + len(names)
    return raw


class LaNoireWADTests(unittest.TestCase):
    def test_reads_names_and_member_bytes(self):
        got = list(MODULE.wad_members(io.BytesIO(make_wad()), "fixture.wad"))
        self.assertEqual(
            got,
            [
                ("out/graphicsdata/programs.vfp.nx", b"VFP!"),
                ("out/readme.bin", b"OTHER"),
            ],
        )

    def test_reports_member_metadata_without_changing_yielded_api(self):
        diagnostics = []
        got = list(
            MODULE.wad_members(
                io.BytesIO(make_wad()),
                "fixture.wad",
                on_member=lambda *item: diagnostics.append(item),
            )
        )
        self.assertEqual([item[0] for item in diagnostics], [0, 1])
        self.assertEqual(
            diagnostics[0][1:5],
            (0x1A09464A, 8 + 2 * 12, 4, "out/graphicsdata/programs.vfp.nx"),
        )
        self.assertEqual(diagnostics[0][5], b"VFP!")
        self.assertEqual(got[0], ("out/graphicsdata/programs.vfp.nx", b"VFP!"))

    def test_rejects_bad_magic(self):
        raw = bytearray(make_wad())
        raw[:4] = b"NOPE"
        with self.assertRaises(MODULE.WADFormatError):
            list(MODULE.wad_members(io.BytesIO(raw), "bad.wad"))

    def test_rejects_out_of_bounds_member(self):
        raw = bytearray(make_wad())
        struct.pack_into("<I", raw, 8 + 4, 0xFFFFFFF0)
        with self.assertRaises(MODULE.WADFormatError):
            list(MODULE.wad_members(io.BytesIO(raw), "bad.wad"))

    def test_rejects_overlapping_members(self):
        raw = bytearray(make_wad())
        # The second payload starts inside the first payload.
        struct.pack_into("<I", raw, 8 + 12 + 4, 8 + 2 * 12 + 1)
        with self.assertRaises(MODULE.WADFormatError):
            list(MODULE.wad_members(io.BytesIO(raw), "bad.wad"))

    def test_rejects_truncated_name_table(self):
        raw = make_wad()[:-2]
        with self.assertRaises(MODULE.WADFormatError):
            list(MODULE.wad_members(io.BytesIO(raw), "bad.wad"))

    def test_rejects_path_traversal(self):
        raw = bytearray(make_wad())
        old = b"out/graphicsdata/programs.vfp.nx"
        new = b"out/../graphicsdata/programs.vfp.nx"
        names_at = struct.unpack_from("<I", raw, 8 + 12 + 4)[0]
        names_at += struct.unpack_from("<I", raw, 8 + 12 + 8)[0]
        raw[names_at:names_at + 2] = struct.pack("<H", len(new))
        raw[names_at + 2:names_at + 2 + len(old)] = new
        with self.assertRaises(MODULE.WADFormatError):
            list(MODULE.wad_members(io.BytesIO(raw), "bad.wad"))


    def test_shader_split_uses_binary_signatures_not_literal_backslashes(self):
        source = (SCRIPT.parent / "shader_split.py").read_text(encoding="utf-8")
        self.assertIn(r"if head[:4] == b'WAD\x01':", source)
        self.assertIn(r"header[:4] != b'\x91\x68\x86\x19'", source)
        self.assertNotIn(r"b'WAD\\x01'", source)
        self.assertNotIn(r"b'\\x91\\x68\\x86\\x19'", source)


if __name__ == "__main__":
    unittest.main()
