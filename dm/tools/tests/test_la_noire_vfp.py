import importlib.util
import io
import pathlib
import struct
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "gfx" / "tools" / "shader_split.py"
SPEC = importlib.util.spec_from_file_location("la_noire_shader_split_test", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
# Import is intentionally isolated from the real profile and filesystem inputs.
sys.modules[SPEC.name] = MODULE
sys.path.insert(0, str(SCRIPT.parent))
import os
os.environ.setdefault("DM_GAME", "0100830004FB6000")

# shader_split imports the profile and platform helpers at module import time;
# tests execute in the repository's normal test environment with a fixed profile.
SPEC.loader.exec_module(MODULE)


def fake_shader(st="vs"):
    """Small structurally valid control/code pair for VFP array framing tests."""
    ctl = bytearray(0x760)
    ctl[:4] = bytes.fromhex("34127698")
    struct.pack_into("<I", ctl, 0x20, len(ctl))
    code = bytearray(0x80)
    # A graphics code header with SPH stage 0=vertex / 5=pixel.
    code[:4] = bytes.fromhex("78563412")
    stage_code = 0 if st == "vs" else 5
    struct.pack_into("<I", code, 0x30, stage_code << 10 | 1)
    struct.pack_into("<I", ctl, 0x704, len(code))
    return bytes(ctl), bytes(code)


def make_vfp(stages=("vs", "ps")):
    records = []
    controls = bytearray()
    codes = bytearray()
    for st in stages:
        ctl, code = fake_shader(st)
        h = bytearray(0x120)
        h[:4] = bytes.fromhex("91688619")
        struct.pack_into("<4I", h, 0xC0, len(controls), len(codes), len(code), len(ctl))
        records.append(bytes(h))
        controls.extend(ctl)
        codes.extend(code)
    headers = b"".join(records)
    return struct.pack("<4Q", 0, len(headers), len(controls), len(codes)) + headers + controls + codes


def make_wad(vfp):
    name = b"out/graphicsdata/programs.vfp.nx"
    table_end = 8 + 12
    offset = table_end
    names_at = offset + len(vfp)
    directory = struct.pack("<III", 0x1A09464A, offset, len(vfp))
    names = struct.pack("<H", len(name)) + name
    return b"WAD" + bytes([1]) + struct.pack("<I", 1) + directory + vfp + names


class LaNoireVFPTests(unittest.TestCase):
    def test_reads_split_arrays_and_returns_vfp_offsets(self):
        data = make_vfp()
        got = MODULE.noire_vfp_shaders(data, "/fixture/programs.vfp.nx")
        self.assertEqual(len(got), 2)
        self.assertEqual([x[1] for x in got], ["vs", "ps"])
        self.assertTrue(got[0][0].endswith("#VFP@0x20"))
        self.assertEqual(len(got[0][2]), 0x760)
        self.assertEqual(len(got[0][3]), 0x80)

    def test_reads_vfp_member_from_wad(self):
        members = list(MODULE.wad_members(io.BytesIO(make_wad(make_vfp())), "/fixture/out.wad.nx"))
        self.assertEqual([name for name, _ in members], ["out/graphicsdata/programs.vfp.nx"])
        got = MODULE.noire_vfp_shaders(members[0][1], "/fixture/out.wad.nx/" + members[0][0])
        self.assertEqual(len(got), 2)
        self.assertEqual([x[1] for x in got], ["vs", "ps"])

    def test_wad_vfp_route_uses_array_parser_and_keeps_vfp_offsets(self):
        """The WAD member is VFP (three arrays), not a flat GLSLC scan."""
        source = SCRIPT.read_text(encoding="utf-8")
        wad_route = source.split("if head[:4] == b'WAD\\x01':", 1)[1].split(
            "if head[:4] == BND2:", 1
        )[0]
        self.assertIn("shaders = noire_vfp_shaders(data, label)", wad_route)
        self.assertNotIn("shaders = glslc_shaders(data, label", wad_route)
        self.assertIn("found.extend(shaders)", wad_route)
        fixture = make_wad(make_vfp(("vs", "ps", "ps")))
        names = list(MODULE.wad_members(io.BytesIO(fixture), "/fixture/out.wad.nx"))
        parsed = MODULE.noire_vfp_shaders(
            names[0][1], "/fixture/out.wad.nx/" + names[0][0]
        )
        self.assertEqual(len(parsed), 3)
        self.assertTrue(parsed[0][0].endswith("#VFP@0x20"))

        # The historical 0727bc6 WAD route used the generic flat GLSLC scan.
        self.assertEqual(
            MODULE.glslc_shaders(names[0][1], "/fixture/vfp.nx", need=False),
            [],
        )

    def test_rejects_truncated_array_lengths(self):
        data = bytearray(make_vfp())
        struct.pack_into("<Q", data, 8, 0xFFFFFFFF)
        with self.assertRaises(SystemExit):
            MODULE.noire_vfp_shaders(bytes(data), "/fixture/programs.vfp.nx")

    def test_rejects_non_contiguous_control_offsets(self):
        data = bytearray(make_vfp())
        # First record claims a hole at the start of the control array.
        struct.pack_into("<I", data, 32 + 0xC0, 4)
        with self.assertRaises(SystemExit):
            MODULE.noire_vfp_shaders(bytes(data), "/fixture/programs.vfp.nx")

    def test_rejects_bad_code_extent(self):
        data = bytearray(make_vfp())
        struct.pack_into("<I", data, 32 + 0xC8, 0xFFFFFFFF)
        with self.assertRaises(SystemExit):
            MODULE.noire_vfp_shaders(bytes(data), "/fixture/programs.vfp.nx")

    def test_rejects_wad_member_outside_region(self):
        raw = bytearray(make_wad(make_vfp()))
        struct.pack_into("<I", raw, 8 + 4, len(raw) + 1)
        with self.assertRaises(ValueError):
            list(MODULE.wad_members(io.BytesIO(bytes(raw)), "/fixture/out.wad.nx"))


if __name__ == "__main__":
    unittest.main()
