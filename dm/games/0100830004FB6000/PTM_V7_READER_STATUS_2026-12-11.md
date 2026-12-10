# PTM v7 reader status — 2026-12-11

## Implementation added

- `scripts/la_noire_ptm_v7_decoder.py`: first-stage, evidence-gated PTM v7 reader.
- `dm/tools/tests/test_la_noire_ptm_v7_decoder.py`: synthetic safety and cursor-layout tests.

## What it does

1. Parses a bounded `ptM#` v7 sample using the already-observed cursor/count/width/alignment/footer candidate model.
2. Strictly parses sidecar rows and rejects duplicates, malformed non-empty rows, unsorted offsets, and offsets outside the archive.
3. Can read a fixed-size prefix at every indexed row and classify literal signatures (`ptM#`, separate physics-header candidate, or unclassified).
4. Writes only an explicitly requested JSON report, refuses to overwrite an existing report, and never writes into the input archive.

## What it does NOT do

It is not yet a full populated.bd BIG.NX extractor. It does not derive member extents, assert the outer PTM index layout, follow pointer targets, unpack nested chunkpacks, decode gridtextures, parse physics DATA payloads, infer a compression codec, decompress, or extract shaders.

The existing PTM table cursor model is an inspection hypothesis, not yet validated as the production grammar across every PTM member. Even a successful parse is labelled `CURSOR_MODEL_ACCEPTED_NOT_A_MEMBER_EXTENT`.

## Why extraction remains disabled

The populated.bd corpus has a 7,722-row sidecar, but the outer index currently reconciles only a subset under the 0x14 candidate formula. The remaining rows/families are unresolved, and no independent physical end/packed-size framing has been validated. Guessing member sizes from adjacent offsets or table fields could silently read into another member or archive metadata.

## Next required validation

Run the fixed-window probe against the exact archive and matching sidecar, verify source identity, then select disjoint representative and holdout samples. Only after a framing rule proves non-overlapping member extents and independently validates codec termination/output size should a separate family-specific extraction mode be added.

## Safety policy

Inputs remain read-only; no deletion, cleanup, overwrite, speculative decompression, or release-profile changes. PR #20 remains Draft and the main APK / Persona 5 Strikers profile remains untouched.
