# PTM v7 metadata-only decoder audit — 2026-12-11

Status: **NOT DECODED / NOT VALIDATED**. This file audits existing tools and defines what evidence is still missing. It does not implement an extractor.

## Input identity available from prior user runs
- Archive: `populated.bd.big.nx`, 8,472,138,912 bytes; first bytes `70 74 4d 23 07 00 00 00` (observed `ptM#`, value 7 at +4).
- Previously reported archive SHA-256: `659cc79b683aa42fd218728c54562093735436bb623da078e9cb89b31044b225`.
- Sidecar: 1,068,058 bytes; 7,722 parsed rows, unique offsets 7,722, no duplicate; previously reported SHA-256: `454f6de20e0a8c567f4f7ef968c54889629f6848f9afb24b2773b25dac7a0eba`.
- These hashes/counts were reported from prior Termux runs; the matching source archive and sidecar bytes were not available in the current GitHub execution environment. Revalidate identity before any full scan.

## Existing tools and their evidence scope
| Tool | What it reads | What it proves | What it does not prove |
|---|---|---|---|
| `la_noire_big_nx_shader_scan.py` | Sidecar syntax + bounded raw signature windows | Sidecar parse and literal signature presence at sampled bytes | Member extents, outer table grammar, codecs or nested extraction |
| `la_noire_big_nx_family_prefix_sample.py` | One deterministic 0x100-byte prefix per selected family | Exact observed prefix bytes / signatures for selected paths | Physical extent or payload schema |
| `la_noire_big_nx_gridtextures_parameter_cohorts.py` | 4-byte candidate grid header + 0x60 bytes after candidate table for all 349 rows | Count-cohort descriptive byte statistics | That table values are offsets / pointers / sizes or physical bounds |
| `la_noire_big_nx_holdout_probe.py` | Deterministic one-fifth holdout, prefix window <=0x100 | Whether candidate grid tag/count/table fits fixed observation windows on holdout rows | Member end, codec or payload decode |
| `la_noire_big_nx_gridtextures_table_probe.py` | Holdout candidate headers and capped table bytes | Reproducible candidate counted-array byte sequence | Pointer meaning or a decoder |
| `la_noire_big_nx_parent_coverage_census.py` | Sidecar strings + bounded tail correlation | Parent-label distribution among candidate-correlated/unmatched rows | Actual nested physical containers |
| `la_noire_big_nx_family_record_audit.py` | Candidate tail words at stride 0x14 and sidecar offsets | Exact subset correlations | Global PTM table layout, packed-size semantics or extents |
| `la_noire_big_nx_index.py` | A 12-byte footer prefix + 20-byte records candidate | Synthetic fixture parser behavior for that candidate schema | Production PTM v7. The schema is not proven against this 7,722-row PTM sample and must not be advertised as its decoder |
| `la_noire_big_nx_trm_v1_inspect.py` | Embedded `trM#` v1 table using known 0x18 header and 0x0c entries | Structural validation for sampled TRM members | PTM v7 outer table / PTM nested member framing |

## Current reconciliations
- Sidecar family counts from prior audit: graphics PVScell 3,760; physics 2,141; generic chunk 1,821; gridtextures 349.
- Partial candidate tail correlation: 3,613 rows map to physics 2,141 + scenecell 1,472.
- 4,109 rows remain unaccounted by that candidate formula: graphics PVScell 3,760 + gridtextures 349.
- Family order is interleaved; do not assume sidecar family blocks correspond to archive physical order.
- Parent paths are descriptive strings. No exact physical parent range is inferred from the presence of `.chunkpack.nx` in a path.

## Do not do
- Do not use `la_noire_big_nx_index.py`'s synthetic-tested footer formula as the PTM production decoder.
- Do not infer member end from the next sidecar offset.
- Do not treat gridtextures counted-array values as file offsets, pointers, byte sizes, or table locations.
- Do not use the TRM v1 header parser or SGES v7 reference framing on PTM v7 members without exact magic/version/descriptor/bounds evidence.
- Do not attempt speculative zlib/DEFLATE/LZ4/Oodle decompression on arbitrary payload bytes.
- Do not extract or overwrite original archives, sidecars, marker, checkpoints, or the user's earlier sample directories.

## Next evidence-gated work
1. Bring the exact archive + sidecar + marker into one isolated read-only workspace and verify size, SHA-256, parsed rows, offsets in range, zero duplicates, and provenance association.
2. Produce a deterministic stratified fixed-window cohort report across graphics PVScell, physics, scenecell, generic chunk and gridtextures, reserving disjoint holdout rows.
3. Discover physical member starts/ends using independent repeated framing evidence, not sidecar neighbour gaps. Reject candidate extents that overlap or fail holdout samples.
4. Establish the outer PTM v7 index field meanings and complete family reconciliation (all 7,722 entries) before writing the first metadata parser.
5. Establish nested `.chunkpack.nx` / `.env.chunkpack.nx` / `.graphics.pvscell.chunk.nx` structure independently.
6. Identify codec only from a validated exact payload range and a stream that terminates cleanly at the bounded input end and produces an independently expected output length/hash.
7. Implement a family-scoped, read-only reader with malformed, truncation, overflow, overlap, unknown-codec, output-cap, and holdout tests.
8. Keep extracted outputs isolated and provenance-linked; only then feed decoded content into the shader inventory pipeline.

## Release gates
PR #20 remains Draft. Do not change release lists, main APK, Persona 5 Strikers, or known-good profiles. A completed PTM reader and extracted shader files do not by themselves prove Android Prepare or gameplay. Device Prepare, game launch, gameplay, and a validated runtime GLSLC capture remain separate acceptance checks.
