import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_physics_header_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_physics_header_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class PhysicsHeaderProbeTests(unittest.TestCase):
    def test_parse_sidecar_accepts_standard_and_packed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "sample.offsets.txt"
            lines = ["0 : : root.chunk.nx"]
            lines.extend(f"{i * 16} : outer.chunkpack.nx : inner/{i}.chunk.nx" for i in range(1, 7722))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            rows = MODULE.parse_index(path, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], "root.chunk.nx")
            self.assertEqual(rows[16][0], "inner/1.chunk.nx")

    def test_parse_index_accepts_small_valid_sidecar_without_fake_7722_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "small.offsets.txt"
            path.write_text(
                "0 : : root.physics.chunk.nx\\n"
                "32 : pack.chunkpack.nx : nested/member.physics.chunk.nx\\n",
                encoding="utf-8",
            )
            rows = MODULE.parse_index(path, 64)
            self.assertEqual(list(rows), [0, 32])
            self.assertEqual(rows[32][0], "nested/member.physics.chunk.nx")

    def test_parse_index_rejects_empty_sidecar(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "empty.offsets.txt"
            path.write_text("\\n", encoding="utf-8")
            with self.assertRaisesRegex(MODULE.ProbeError, "no valid rows"):
                MODULE.parse_index(path, 64)

    def test_section_boundary_delta_is_computed_relative_to_next_archive_member(self):
        tag0 = MODULE.SectionCandidate(b"TAG0", 0x10, 0x00000030, 0, 0x30, 0x40)
        next_offset = MODULE.next_indexed_offset({0x100: ("a", 1), 0x140: ("b", 2)}, 0x100)
        self.assertEqual(next_offset, 0x140)
        self.assertEqual(tag0.end - (next_offset - 0x100), 0)

    def test_next_indexed_offset_uses_archive_offsets_not_sidecar_order(self):
        rows = {
            100: ("a.physics.chunk.nx", 7),
            10: ("b.physics.chunk.nx", 2),
            400: ("c.chunk.nx", 11),
        }
        self.assertEqual(MODULE.next_indexed_offset(rows, 100), 400)
        self.assertEqual(MODULE.next_indexed_offset(rows, 400), None)

    def test_havok_section_candidates_decode_big_endian_sizes(self):
        data = bytearray(0x80)
        struct.pack_into(">I", data, 0x10, 0x40028188)
        data[0x14:0x18] = b"TAG0"
        struct.pack_into(">I", data, 0x18, 0x10)
        data[0x1C:0x20] = b"SDKV"
        data[0x20:0x28] = b"20150100"
        struct.pack_into(">I", data, 0x28, 0x40025748)
        data[0x2C:0x30] = b"DATA"

        candidates = MODULE.find_section_candidates(bytes(data))
        by_signature = {item.signature: item for item in candidates}
        self.assertEqual(by_signature[b"TAG0"].start, 0x10)
        self.assertEqual(by_signature[b"TAG0"].size, 0x28188)
        self.assertEqual(by_signature[b"SDKV"].start, 0x18)
        self.assertEqual(by_signature[b"SDKV"].size, 0x10)
        self.assertEqual(by_signature[b"DATA"].start, 0x28)
        self.assertEqual(by_signature[b"DATA"].size, 0x25748)
        self.assertEqual(data[by_signature[b"SDKV"].start + 8:][:8], b"20150100")

    def test_probe_labels_large_section_end_as_unvalidated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.offsets.txt"
            header = bytearray(0x200)
            header[:4] = MODULE.MAGIC
            struct.pack_into("<I", header, 4, 0x28178)
            struct.pack_into(">I", header, 0x10, 0x40028188)
            header[0x14:0x18] = b"TAG0"
            archive.write_bytes(header + bytes(0x1E00))
            lines = ["0 : : root.physics.chunk.nx", "16 : : member/16.chunk.nx"]
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            import contextlib
            import io
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.inspect(archive, sidecar, [0], 0x200)
            rendered = output.getvalue()
            self.assertIn("size_status=EXCEEDS_READ_WINDOW_UNVALIDATED", rendered)
            self.assertIn("UNVALIDATED_OUTSIDE_HEADER_WINDOW", rendered)
            self.assertIn("COMPARISON_ONLY_NOT_A_MEMBER_BOUNDARY", rendered)

    def test_section_candidate_marks_size_beyond_window_as_unvalidated(self):
        data = bytearray(0x80)
        struct.pack_into(">I", data, 0x10, 0x40028188)
        data[0x14:0x18] = b"TAG0"
        candidate = next(
            item for item in MODULE.find_section_candidates(bytes(data))
            if item.signature == b"TAG0"
        )
        self.assertEqual(candidate.start, 0x10)
        self.assertEqual(candidate.size, 0x28188)
        self.assertGreater(candidate.end, len(data))

    def test_section_candidate_can_be_bounded_by_supplied_window(self):
        data = bytearray(0x80)
        struct.pack_into(">I", data, 0x10, 0x00000030)
        data[0x14:0x18] = b"TAG0"
        candidate = next(
            item for item in MODULE.find_section_candidates(bytes(data))
            if item.signature == b"TAG0"
        )
        self.assertEqual(candidate.end, 0x40)
        self.assertLessEqual(candidate.end, len(data))
    def test_probe_cli_rejects_header_size_above_hard_cap(self):
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "unused.big.nx", "--sidecar",
             "unused.offsets.txt", "--offset", "0", "--header-size", "0x10001"],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--header-size must be between 0x80 and 0x10000", result.stderr)
    def test_physics_sample_selector_is_evenly_spaced_and_suffix_filtered(self):
        rows = {
            0: ("a/one.physics.chunk.nx", 1),
            10: ("a/not_physics.chunk.nx", 2),
            20: ("b/two.physics.chunk.nx", 3),
            30: ("b/other.chunk.nx", 4),
            40: ("c/three.physics.chunk.nx", 5),
            60: ("d/four.physics.chunk.nx", 6),
            80: ("e/five.physics.chunk.nx", 7),
            100: ("f/six.physics.chunk.nx", 8),
        }
        self.assertEqual(MODULE.select_physics_offsets(rows, 3), [0, 60, 100])
        self.assertEqual(MODULE.select_physics_offsets(rows, 99), [0, 20, 40, 60, 80, 100])
        with self.assertRaises(MODULE.ProbeError):
            MODULE.select_physics_offsets(rows, 0)

    def test_parse_sidecar_rejects_duplicate_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7721)]
            lines.append("1 : : duplicate.chunk.nx")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(MODULE.ProbeError):
                MODULE.parse_index(path, 10000)

    def test_parse_sidecar_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "bad.offsets.txt"
            lines = [f"{i} : : member/{i}.chunk.nx" for i in range(7722)]
            lines[-1] = "10000 : : outside.chunk.nx"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(MODULE.ProbeError):
                MODULE.parse_index(path, 10000)

    def test_probe_does_not_label_arbitrary_u32_as_archive_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            header = bytearray(0x200)
            header[:4] = MODULE.MAGIC
            struct.pack_into("<I", header, 4, 0x28178)
            struct.pack_into("<I", header, 0x10, 0x28188)
            struct.pack_into("<I", header, 0x3C, 0x400)
            header[0x14:0x18] = b"TAG0"
            header[0x1C:0x28] = b"SDKV20150100"
            # The probe requires 7,722 unique in-bounds offsets.
            archive.write_bytes(header + b"\0" * 0x1E00)
            lines = ["0 : : root.chunk.nx"]
            lines.extend(
                f"{i} : : member/{i}.chunk.nx" for i in range(1, 7722)
            )
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            import contextlib
            import io
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.inspect(archive, sidecar, [0], 0x200)
            rendered = output.getvalue()
            self.assertIn("OBSERVED_HEADER_FIELD_CANDIDATE", rendered)
            self.assertIn("DUPLICATED_SIZE_WORD_CANDIDATE", rendered)
            self.assertIn("FIELD_PLUS_0x10", rendered)
            self.assertIn("U32_REL_0x10\t0x00028188\t", rendered)
            self.assertIn("COMMON_VALUE_0x400", rendered)
            self.assertNotIn("ARCHIVE_BOUNDED_AS_ABSOLUTE_LENGTH", rendered)
            self.assertNotIn("RELATIVE_END_IN_ARCHIVE", rendered)

    def test_probe_reports_known_header_tags_without_writing_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            header = bytearray(0x200)
            header[:4] = MODULE.MAGIC
            struct.pack_into("<I", header, 4, 0x1234)
            header[0x20:0x24] = b"TAG0"
            header[0x28:0x34] = b"SDKV20150100"
            header[0x40:0x44] = b"WDATA"
            # The probe requires 7,722 unique in-bounds offsets.
            archive.write_bytes(header + b"\0" * 0x1E00)
            lines = ["0 : : root.chunk.nx"]
            lines.extend(
                f"{i} : : member/{i}.chunk.nx" for i in range(1, 7722)
            )
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            before = archive.read_bytes()
            import contextlib
            import io
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.inspect(archive, sidecar, [0], 0x200)
            rendered = output.getvalue()
            self.assertIn("MAGIC_03C551F1\tTrue", rendered)
            self.assertIn("ASCII_SUBSTRING_TAG0\t['0x20']", rendered)
            self.assertIn("ASCII_SUBSTRING_SDKV20150100\t['0x28']", rendered)
            self.assertIn("ASCII_SUBSTRING_WDATA\t['0x40']", rendered)
            self.assertEqual(archive.read_bytes(), before)


    def test_hdat_exact_marker_is_not_a_data_marker(self):
        header = bytearray(0x40)
        header[0x2C:0x30] = b"HDAT"
        self.assertEqual(header[0x2C:0x30], b"HDAT")
        self.assertEqual(header.find(b"HDAT"), 0x2C)
        self.assertEqual(header.find(b"DATA"), -1)
        self.assertNotEqual(header[0x2C:0x30], b"DATA")

    def test_probe_prints_exact_secondary_marker_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            archive = root / "sample.big.nx"
            sidecar = root / "sample.big.nx.offsets.txt"
            header = bytearray(0x200)
            header[:4] = MODULE.MAGIC
            struct.pack_into("<I", header, 4, 0x1234)
            struct.pack_into(">I", header, 0x10, 0x00001244)
            header[0x14:0x18] = b"TAG0"
            struct.pack_into(">I", header, 0x18, 0x40000010)
            header[0x1C:0x28] = b"SDKV20150100"
            struct.pack_into(">I", header, 0x28, 0x40000010)
            header[0x2C:0x30] = b"HDAT"
            archive.write_bytes(header + bytes(0x1E00))
            lines = ["0 : : root.physics.chunk.nx", "16 : : member/16.chunk.nx"]
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            import contextlib
            import io
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                MODULE.inspect(archive, sidecar, [0], 0x200)
            rendered = output.getvalue()
            self.assertIn("SECONDARY_MARKER_AT_REL_0x2c\tHDAT", rendered)
            self.assertIn("ASCII_SUBSTRING_DATA\t[]", rendered)

if __name__ == "__main__":
    unittest.main()
