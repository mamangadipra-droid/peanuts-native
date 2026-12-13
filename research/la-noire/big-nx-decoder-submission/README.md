# Submitted BIG.NX decoder — research review only

## Source artifact

The accompanying `big_nx_decoder.py` is the standalone script submitted for review. It is preserved as received; no production reader, splitter, Android source, Gradle file, or build configuration is changed by this research note.

Source artifact SHA-256: `17b43fade01f34b8b6e838356209475919a69b759a330272692fb20a7e9663e3`

## Claimed design in the submission

- Python >= 3.10, standard-library-only.
- Assumes an EOF-4 little-endian u32 trailer distance, a 0x14-byte entry stride, a 0x10-byte offset unit, and fields for packed size plus optional raw size.
- Optional `.big.nx.offsets.txt` supplies path labels.
- Supports metadata inspection and raw entry copying, including a `.raw` companion when the raw-size field is nonzero.
- Uses a path containment check when writing named entries.

## Review findings / integration boundary

This is **not yet a validated decoder for the L.A. Noire Switch archives in this PR**.

The current PR20 evidence distinguishes at least two relevant archive families:

1. A candidate 0x14 footer-table reader already exists for a bounded subset of archives (for example cases/props), with separate matching-sidecar checks, member extents, overlap checks, and raw-byte extraction. Its matrix explicitly says codec/RAW semantics and decompression are unproven.
2. `populated.bd.big.nx` is a different `ptM# v7` candidate. The PR research ledger records a partial correlation of 3,613 records against physics and scenecell only, while 4,109 sidecar rows remain unmatched (graphics_pvscell and gridtextures). The existing candidate 0x14 formula must not be generalized to this file.

The submitted script has not been run against an original Switch `.big.nx` input. No original archive or matching sidecar was attached with this submission. Therefore no statement is made that its footer formula matches `0100830004FB6000` archives.

Specific implementation risks to resolve before any production use:

- `read_entries` derives the number of records from `(table_offset - 4) // 0x14` when no sidecar is supplied, but does not validate that the computed table start and every fixed-size read are fully within the file before calling `struct.unpack`.
- With a sidecar, its row count controls the loop; the code does not require it to match an independently established record count or enforce exact table extent.
- The table formula is not cross-checked against archive magic/family; a generic footer signature is not enough to identify which BIG.NX family is being parsed.
- Entry bounds are checked only in extraction; inspect mode can print entries whose payload points into the footer/table or overlaps another payload.
- The bound uses `byte_offset + size + sizeraw` against whole-file size, but does not prove `sizeraw` is physically adjacent data, a companion payload, or even the same field semantic for the target family.
- Reads during extraction are not checked for short reads before writing. `src.read(n)` may return fewer bytes than requested.
- `parse_offsets_txt` normalizes labels heuristically; the naming grammar is not demonstrated against the exact sidecars used by this PR.
- `safe_join` is a useful path containment check, but the parser should also reject absolute paths, empty/dot components, and symlink traversal races for hostile sidecar input.
- There is no archive SHA-256/sidecar SHA-256 in the entry manifest, no explicit member/output total cap, and no overlap/duplicate-range validation.
- The submitted synthetic tests mentioned in the handoff are not included here and have not been independently inspected or run in CI.

## Verification actually performed during review

- Python bytecode compilation: PASS.
- `--help` invocation: PASS.
- A minimal synthetic fixture using the script's own assumed one-entry footer arithmetic successfully listed and copied a four-byte payload: PASS, but this only verifies internal consistency of that synthetic assumption. It is not evidence for a real L.A. Noire archive format.
- Real L.A. Noire Switch archive inspection: NOT RUN (no original archive supplied).
- Matching sidecar reconciliation: NOT RUN.
- PR20 integration tests/CI for this submission: NOT RUN.

## Safe next gate

Keep this script as an isolated research candidate. Before integration, compare its proposed field offsets and table extent against exact, hash-identified archive/sidecar pairs for each archive family. Add malformed/truncated/overflow/overlap/short-read/path-traversal fixtures and require exact sidecar reconciliation. Do not add it to the production shader splitter, do not decompress unknown payloads, and do not claim shader coverage or Prepare success until device evidence exists.

PR20 remains experimental, open, and Draft. No release-support or compatibility claim is added.
