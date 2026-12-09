import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_gridtextures_validation_probe.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_gridtextures_validation_probe", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GridtexturesValidationProbeTests(unittest.TestCase):
    def family_rows(self, count=349):
        return [
            (i * 0x100, "", f"intermediate/chunks/populated/gridtextures/{i:04x}/x.gridtextures.chunk.nx", i + 1)
            for i in range(count)
        ]

    def test_validation_partition_is_disjoint_from_prior_holdout(self):
        family, validation, baseline = MODULE.validation_rows(self.family_rows())
        self.assertEqual(len(family), 349)
        self.assertEqual(len(validation), 70)
        self.assertEqual(len(baseline), 70)
        self.assertFalse({r[3] for r in validation} & {r[3] for r in baseline})
        self.assertEqual(validation[:2], [family[0], family[5]])

    def test_stratified_selection_is_deterministic(self):
        headers = [
            {"tag": 4, "count": count, "table_bytes": count * 4, "line": count, "family_ordinal": count}
            for count in range(1, 21)
        ]
        one = MODULE.stratified_select(headers, 8)
        two = MODULE.stratified_select(headers, 8)
        self.assertEqual(one, two)
        self.assertEqual(len(one), 8)
        self.assertEqual(one[0]["count"], 1)
        self.assertEqual(one[-1]["count"], 20)

    def test_candidate_header_and_exact_read(self):
        row = (0, "", "x.gridtextures.chunk.nx", 1)
        raw_values = (0x10203040, 0x50607080)
        data = (4).to_bytes(2, "little") + (2).to_bytes(2, "little")
        data += b"".join(value.to_bytes(4, "little") for value in raw_values)
        with tempfile.TemporaryFile() as stream:
            stream.write(data)
            stream.flush()
            header = MODULE.read_header(stream, row, len(data))
            raw, values = MODULE.read_table(stream, header, len(data))
        self.assertEqual(header["table_bytes"], 8)
        self.assertEqual(values, list(raw_values))
        self.assertEqual(len(raw), 8)

    def test_table_read_enforces_hard_cap_and_eof(self):
        oversize = {"offset": 0, "table_bytes": MODULE.MAX_TABLE_BYTES + 4}
        with tempfile.TemporaryFile() as stream:
            with self.assertRaises(ValueError):
                MODULE.read_table(stream, oversize, MODULE.MAX_TABLE_BYTES + 16)
        short = {"offset": 0, "table_bytes": 8}
        with tempfile.TemporaryFile() as stream:
            stream.write(b"123456")
            stream.flush()
            with self.assertRaises(ValueError):
                MODULE.read_table(stream, short, 6)

    def test_rejects_bad_partition_and_wrong_family_census(self):
        rows = self.family_rows(10)
        with self.assertRaises(ValueError):
            MODULE.validation_rows(rows)


if __name__ == "__main__":
    unittest.main()
