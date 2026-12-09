import importlib.util
import pathlib
import struct
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_tail_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_tail_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class TailProbeHelpersTests(unittest.TestCase):
    def test_load_rows_uses_repository_parser_and_keeps_single_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "sample.offsets.txt"
            sidecar.write_text(
                "\n".join(f"{i * 16} : : member/{i}.chunk.nx" for i in range(7722)) + "\n",
                encoding="utf-8",
            )
            rows = MODULE.load_rows(sidecar, 7722 * 16 + 1)
            self.assertEqual(len(rows), 7722)
            self.assertEqual(rows[0][0], 0)
            self.assertEqual(rows[-1][0], 7721 * 16)

    def test_load_rows_rejects_duplicate_and_out_of_range_offsets(self):
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = pathlib.Path(tmp) / "bad.offsets.txt"
            lines = ["0 : : first.chunk.nx"]
            lines.extend(f"{i} : : member/{i}.chunk.nx" for i in range(1, 7721))
            lines.append("1 : : duplicate.chunk.nx")
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 10000)
            lines[-1] = "99999 : : outside.chunk.nx"
            sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                MODULE.load_rows(sidecar, 50000)

    def test_member_category_is_explicit_and_case_insensitive(self):
        self.assertEqual(MODULE.member_category("a/GRAPHICS2/b.chunk.nx"), "graphics2")
        self.assertEqual(MODULE.member_category("a/gridtextures/b.chunk.nx"), "gridtextures")
        self.assertIsNone(MODULE.member_category("a/physics/b.chunk.nx"))

    def test_absolute_and_archive_relative_are_same_coordinate_space(self):
        self.assertEqual(MODULE.transform_value(0x1234, "absolute", 0x1000), 0x1234)
        self.assertEqual(MODULE.transform_value(0x1234, "archive_relative", 0x1000), 0x1234)

    def test_equivalent_alignments_collapse_to_one_mapping(self):
        a = MODULE.Candidate(
            4, 0x14, 0x4, 0x2, "absolute",
            ((0x10, 0x4000, 5, "graphics2"), (0x24, 0x5000, 9, "graphics2")),
        )
        b = MODULE.Candidate(
            4, 0x14, 0x0, 0x6, "absolute",
            ((0x14, 0x4000, 5, "graphics2"), (0x28, 0x5000, 9, "graphics2")),
        )
        groups = MODULE.collapse_equivalent([a, b])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0][1], 2)

    def test_monotonicity_uses_sidecar_line_order(self):
        monotonic = MODULE.Candidate(
            4, 0x14, 0, 0, "absolute",
            ((0, 0x100, 10, "graphics2"), (0x14, 0x200, 11, "graphics2")),
        )
        reversed_rows = MODULE.Candidate(
            4, 0x14, 0, 0, "absolute",
            ((0, 0x100, 11, "graphics2"), (0x14, 0x200, 10, "graphics2")),
        )
        self.assertTrue(monotonic.monotonic)
        self.assertFalse(reversed_rows.monotonic)
        self.assertEqual(monotonic.consecutive_transitions, 1)

    def test_synthetic_scan_finds_fixed_record_family(self):
        tail = bytearray(0x100)
        targets = {}
        for idx, target in enumerate((0x4000, 0x5000, 0x6000)):
            struct.pack_into("<I", tail, idx * 0x14 + 0x0C, target)
            targets[target] = (idx + 20, "graphics2")
        candidates = MODULE.scan_candidates(bytes(tail), 0x100000, targets, min_matches=3)
        groups = MODULE.collapse_equivalent(candidates)
        self.assertTrue(any(c.monotonic and c.unique_targets == 3 for c, _ in groups))

    def test_record_context_is_bounded_at_archive_edges(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(bytes(range(64)))
            stream.flush()
            start, data = MODULE.inspect_record_context(stream, 64, 4, 16, 8)
            self.assertEqual(start, 0)
            self.assertEqual(data, bytes(range(28)))
            start, data = MODULE.inspect_record_context(stream, 64, 60, 16, 8)
            self.assertEqual(start, 52)
            self.assertEqual(data, bytes(range(52, 64)))

    def test_record_context_rejects_invalid_arguments(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(b"0123456789")
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.inspect_record_context(stream, 10, 4, 0, 2)
            with self.assertRaises(ValueError):
                MODULE.inspect_record_context(stream, 10, 4, 4, -1)
            with self.assertRaises(ValueError):
                MODULE.inspect_record_context(stream, 10, 12, 4, 1)


if __name__ == "__main__":
    unittest.main()
