import importlib.util
import pathlib
import struct
import tempfile
import sys
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts/la_noire_big_nx_member_prefix_scan.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_member_prefix_scan", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def fixture(root):
    archive=root/"a.big.nx"
    sidecar=root/"a.big.nx.offsets.txt"
    data=bytearray(0x180)
    data[0x20:0x30]=b"sges"+b"\x07\x00"+b"\x00"*10
    data[0x40:0x50]=b"DATA"+b"\x00"*12
    struct.pack_into("<III",data,0x134,2,16,0)
    struct.pack_into("<III",data,0x148,4,16,0)
    struct.pack_into("<I",data,0x17c,0x58)
    archive.write_bytes(data)
    sidecar.write_text("32 : : intermediate/chunks/props/mesh.sges.chunk.nx\n64 : : intermediate/chunks/props/texture.chunk.nx\n",encoding="utf-8")
    return archive,sidecar


class PrefixScanTests(unittest.TestCase):
    def test_finds_sges_in_keyword_selected_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            archive,sidecar=fixture(root)
            out=MODULE.scan(archive,sidecar,max_candidates=1,prefix_bytes=16,total_read_cap=16)
            self.assertEqual(out["candidate_count"],1)
            self.assertEqual(out["results"][0]["markers"][0]["marker"],"sges")

    def test_respects_total_read_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            archive,sidecar=fixture(root)
            with self.assertRaises(MODULE.ScanError):
                MODULE.scan(archive,sidecar,max_candidates=2,prefix_bytes=64,total_read_cap=1)

    def test_rejects_no_matching_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            archive,sidecar=fixture(root)
            with self.assertRaises(MODULE.ScanError):
                MODULE.scan(archive,sidecar,keywords=("audio",))

    def test_exclude_keywords_skips_recently_tested_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            archive,sidecar=fixture(root)
            out=MODULE.scan(
                archive,sidecar,keywords=("props",),
                exclude_keywords=("texture",),max_candidates=4,
                prefix_bytes=8,total_read_cap=32
            )
            self.assertEqual(out["candidate_count"],1)
            self.assertEqual(out["results"][0]["path"],
                             ": intermediate/chunks/props/mesh.sges.chunk.nx")
            self.assertEqual(out["exclude_keywords"],["texture"])

    def test_rejects_invalid_prefix_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            archive,sidecar=fixture(root)
            with self.assertRaises(MODULE.ScanError):
                MODULE.scan(archive,sidecar,prefix_bytes=1)


if __name__=="__main__":
    unittest.main()
