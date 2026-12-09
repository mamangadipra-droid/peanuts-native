#!/usr/bin/env python3
"""Regression tests for independent BIG.NX path-family boundary grouping."""
from __future__ import annotations

import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "scripts" / "la_noire_big_nx_record_profile.py"
SPEC = importlib.util.spec_from_file_location("la_noire_big_nx_record_profile", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {SCRIPT}")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class MemberGroupTests(unittest.TestCase):
    def test_container_and_member_category_are_independent(self):
        self.assertEqual(
            MODULE.member_groups(
                "intermediate/chunks/populated/graphics2/0019/abc.graphics.pvscell.chunk.nx"
            ),
            ("populated", "graphics2"),
        )
        self.assertEqual(
            MODULE.member_groups(
                "intermediate/chunks/populated/physics/001a/xyz.physics.chunk.nx"
            ),
            ("populated", "physics"),
        )


    def test_word4_summary_reads_all_span_fields(self):
        span = MODULE.Word4Span(
            "populated", "physics", 0x100, True,
            True, False, 0x1000, 0x1100, 0x1200,
            True, False, 0x1300,
            True, True, 0x1100,
        )
        self.assertEqual(
            MODULE.summarize_word4_spans([span]),
            {
                "archive_bounded": 1,
                "before_global": 1,
                "exact_global": 0,
                "before_container_class": 1,
                "exact_container_class": 0,
                "before_member_category": 1,
                "exact_member_category": 1,
            },
        )

    def test_empty_word4_summary_is_zeroed(self):
        self.assertEqual(
            MODULE.summarize_word4_spans([]),
            {
                "archive_bounded": 0,
                "before_global": 0,
                "exact_global": 0,
                "before_container_class": 0,
                "exact_container_class": 0,
                "before_member_category": 0,
                "exact_member_category": 0,
            },
        )

    def test_nonstandard_path_is_explicitly_unknown_category(self):
        self.assertEqual(MODULE.member_groups("physics/member.chunk.nx"), ("physics", "unknown"))


if __name__ == "__main__":
    unittest.main()
