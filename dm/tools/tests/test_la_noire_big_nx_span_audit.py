import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_span_audit.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_span_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class SpanAuditTests(unittest.TestCase):
    def test_classify_known_categories(self):
        self.assertEqual(MODULE.classify("intermediate/chunks/populated/physics/a.chunk.nx")[1], "physics")
        self.assertEqual(MODULE.classify("intermediate/chunks/populated/scenecell/a.chunk.nx")[1], "scenecell")
        self.assertEqual(MODULE.classify("x/graphics2/a.chunk.nx")[1], "graphics2")

    def test_edge_sample_reads_exact_candidate_span_edges(self):
        with tempfile.TemporaryFile() as stream:
            payload = bytes(range(100))
            stream.write(payload)
            stream.flush()
            first, last = MODULE.edge_sample(stream, 100, 10, 50, 8)
            self.assertEqual(first, payload[10:18])
            self.assertEqual(last, payload[52:60])

    def test_edge_sample_rejects_out_of_bounds_span(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(bytes(range(32)))
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.edge_sample(stream, 32, 20, 20, 8)

    def test_gap_sample_reads_exact_gap_bytes(self):
        with tempfile.TemporaryFile() as stream:
            payload = bytes(range(64))
            stream.write(payload)
            stream.flush()
            self.assertEqual(MODULE.gap_sample(stream, 64, 10, 8, 8), payload[10:18])

    def test_gap_sample_accepts_zero_length(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(b"abc")
            stream.flush()
            self.assertEqual(MODULE.gap_sample(stream, 3, 3, 0, 0), b"")

    def test_gap_sample_rejects_out_of_bounds(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(bytes(range(32)))
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.gap_sample(stream, 32, 28, 8, 8)

    def test_gap_sample_rejects_oversized_gap(self):
        with tempfile.TemporaryFile() as stream:
            stream.write(bytes(range(64)))
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.gap_sample(stream, 64, 0, 17, 16)

    def test_histogram_keeps_exact_gap_values(self):
        self.assertIn("(0, 2)", MODULE.histogram([0, 0, 16, 32]))
        self.assertIn("(16, 1)", MODULE.histogram([0, 0, 16, 32]))

    def test_select_gap_examples_uses_distinct_members_per_exact_size(self):
        Span = MODULE.Span
        spans = [
            Span(0x100, "", "physics", "physics/a.chunk.nx", 1, 10, 0x10a, 0x10e, 4, False, True),
            Span(0x200, "", "physics", "physics/a.chunk.nx", 2, 10, 0x20a, 0x20e, 4, False, True),
            Span(0x300, "", "physics", "physics/b.chunk.nx", 3, 10, 0x30a, 0x30e, 4, False, True),
            Span(0x400, "", "physics", "physics/c.chunk.nx", 4, 10, 0x40a, 0x40e, 4, False, True),
            Span(0x500, "", "physics", "physics/d.chunk.nx", 5, 10, 0x50a, 0x50e, 4, False, True),
            Span(0x600, "", "physics", "physics/e.chunk.nx", 6, 10, 0x60a, 0x60e, 8, False, True),
        ]
        selected = MODULE.select_gap_examples(spans, exact_sizes=(4, 8), per_gap=3)
        four_byte_members = [item.member for item in selected if item.gap == 4]
        self.assertEqual(four_byte_members, [
            "physics/a.chunk.nx", "physics/b.chunk.nx", "physics/c.chunk.nx"
        ])
        self.assertEqual(sum(item.gap == 8 for item in selected), 1)

    def test_select_gap_examples_rejects_nonpositive_per_gap(self):
        with self.assertRaises(ValueError):
            MODULE.select_gap_examples([], per_gap=0)


if __name__ == "__main__":
    unittest.main()
