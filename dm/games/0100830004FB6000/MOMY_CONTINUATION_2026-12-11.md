## Momy continuation — PTM v7 syntax repair (2026-12-11)

- PR #20 remains open and Draft. No merge to main; Persona 5 Strikers and the main APK remain untouched.
- Current branch head at time of repair: `3b0c19f5c6c2b56074493164963616166f2544f6`.
- Fixed a Python SyntaxError in `scripts/la_noire_ptm_v7_decoder.py`: escaped literal \\n sequences had been inserted into two Python source regions instead of actual line breaks.
- The repair is syntax-only; it does not change the PTM v7 cursor-table hypothesis or add extraction/decompression behavior.
- CI run `48657301656` on prior head `4d359789b582c6dd83795dfdbb96cc7b9c1cc4f9` failed at import of `test_la_noire_ptm_v7_decoder.py` with that SyntaxError. Native importer and separate VFP/WAD test step passed; the wider suite and later steps were skipped.
- Previous successful source-regression run `48654998360` on `f72c6a5c0d04b822da80f3708ba3bc1f46560971` predates the PTM reader addition and is not validation of the repaired head.
- Verify the next workflow run on the new commit; require all source regression steps to pass. The APK workflow is separate and is not decoder validation.
- PTM v7 still remains NOT DECODED / NOT VALIDATED: no proven member extents, nested chunkpack framing/codecs, extraction, or shader recovery from populated.bd.big.nx. Keep input archives, sidecar, marker, split parts, and checkpoints read-only and preserved.

