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

    def test_nonstandard_path_is_explicitly_unknown_category(self):
        self.assertEqual(MODULE.member_groups("physics/member.chunk.nx"), ("physics", "unknown"))


if __name__ == "__main__":
    unittest.main()
