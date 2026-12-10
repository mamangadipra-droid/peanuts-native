# BIG.NX reader format matrix — research-only

| Family | Confirmed identifier | Current outer-layout evidence | Current coverage | Unsupported conclusions |
|---|---|---|---|---|
| Candidate 0x14 footer table | Header family is not inferred from the table alone. `props.big.nx` begins `74 72 4d 23 01 00 00 00`; `cases.big.nx` has a different header. | LANoireNX-style trailer distance, 0x14-byte records, first u32 in 0x10-byte units, then packed/raw u32 fields. | User preflight: cases 73/73 and props 5,606/5,606 sidecar offsets. | Codec, RAW semantics, decompression, nested chunkpacks, extraction correctness; cannot call every passing archive `trM# v1`. |
| ptM# v7 | First bytes `70 74 4d 23 07 00 00 00` | Partial footer candidate: 3,613 records correlate with physics (2,141) + scenecell (1,472). | 4,109 sidecar entries remain unmatched: graphics_pvscell 3,760 + gridtextures 349. | Full table map, member boundaries, codec, decompression, extraction. |

The 0x14 footer-table convention is treated as a candidate outer-table layout. The parser does not assert a `trM#` header signature or version; header identity remains a separate observation.

## Decoder policy

- Keep the readers separate. A successful candidate 0x14 table result does not establish a ptM# layout.
- Treat sidecar offsets as identities for matching, not as proof of payload boundaries.
- Keep `packed_size` and `raw_size` as separate fields. Do not infer a codec or adjacent RAW extent from raw_size alone.
- Unknown codec means unsupported; never attempt speculative decompression.
- Metadata parser first; payload decoder only after format identification and bounded fixture tests.
- Source archives and sidecars remain read-only. No direct use of the legacy community unpacker/packer on originals.


## SGES payload lead (reference implementation; not yet validated on this Switch sample)

The external L.A. Noire LANExtractor project documents SGES v7 as a segmented container:
- Header: magic `sges`, version u16 = 7, chunk count u16, object count u32.
- Object IDs are u32 values.
- Each chunk descriptor is u16 size, u8 flags (documented values 0x00, 0x10, 0x11), u8 size coefficient.
- Stored chunk size is `size + coefficient * 0x10000`.
- Data region begins at 16-byte alignment after the header/object/chunk descriptors.
- The reference SGES implementation uses raw DEFLATE (`zlib.decompress(data, -15)`) for chunks whose 0x10 flag bit is set.

This is a strong game-specific lead, not yet a verified match for the sampled Switch props members. Do not decompress a member until its `sges` magic, version, descriptor table, chunk ranges and output cap all validate against the exact member packed extent. The original reference code is not safe to execute directly on user archives; only bounded logic may be adapted.


## TRM v1 cross-family investigation status (2026-12-10)

The current three real-member TRM v1 inspections are all from one related abandoned-vehicle normal texture family. They validate a repeatable 24-byte header interpretation but contain zero child table entries. They do not establish the semantics of `size2=181248`, a compression codec, or a decodable payload.

Next candidate must be selected from a separate path family (for example `print_graphics` or `vehicle_accessories`) using its exact path, sidecar index, archive offset, and packed_size. The earlier 16-candidate scan output only yielded its displayed 16 rows; do not invent a different-family index or offset from an unseen manifest. Re-run a small bounded scan with a narrow keyword filter and a fresh report destination if the previous JSON does not contain that candidate.

Decoder milestones:
1. Outer metadata + sidecar validation: demonstrated for cases (73 rows) and props (5,606 rows).
2. Bounded member marker identification: demonstrated for the selected 16 props candidates.
3. TRM v1 structural header validation: 8 synthetic tests pass; three real texture-family members parsed with empty entry tables.
4. Different-family member comparison: pending.
5. Codec/framing validation and bounded decompression fixture: pending.
6. Reproducible member extraction + byte/hash/structure validation: pending.
7. Integration into the L.A. Noire-only Android profile and gameplay validation: pending.

Unknown framing remains unsupported. Do not decompress arbitrary member bytes or treat `size2` as a decompressed byte count without independent evidence. Keep original ROMFS archives, sidecars, dumps, checkpoints, all earlier sample/report directories, main APK, Persona 5 Strikers, and known-good profiles untouched. All future implementation should be additive and never perform delete/cleanup/rename operations without explicit user approval.

| Cross-family TRM v1 prefix evidence | Complete | 2026-12-10 | 8/8 selected `props.big.nx` prefixes across `print_graphics` and `vehicle_accessories` start with `trM#`; 256 total bytes read under the explicit cap; no decode/extraction. Confirms family-spanning marker consistency only, not payload decoding or size semantics. Next: bounded inspector on idx 2639. |

| Cross-family TRM v1 structural inspection (idx 2639) | Complete | 2026-12-10 | Read-only 6,192-byte member accepted: `trM#` v1, padding 0, table end 0x18, 0 entries; member SHA-256 recorded in §156. Combined with three `location_01_abandoned_vehicle` samples, this is 4 empty-table members across two path families. No decode or extraction. Third-family sample pending. |

| Third-family TRM v1 structural inspection (idx 3226) | Complete | 2026-12-10 | Read-only 2,272-byte `vehicle_accessories` member accepted: `trM#` v1, padding 0, table end 0x18, 0 entries. Combined with prior samples, 5 real empty-table members across three path families. No decode/extraction. Next: bounded post-header data-region fingerprinting across families. |


## Raw-layout comparator milestone (2026-12-10)

Added \`scripts/la_noire_big_nx_trm_ptm_raw_layout_compare.py\` as a read-only evidence collector. It reports actual TRM v1 record bytes and PTM header-like bytes plus tag context, with strict file and aggregate caps. It does not use the external LANExtractor offset-resolution rule, follow pointers, infer payload boundaries, or decode codecs. Its tests and real-sample results remain pending Termux verification. Do not treat this tool as an extractor.

## Populated.bd family prefix evidence (2026-12-10)

| Candidate family | Observed prefix | Current interpretation |
|---|---|---|
| `graphics_pvscell` | `ptM#` v7; main offset 0x620 in one 0x100-byte window | PTM cursor family candidate |
| `scenecell` | `ptM#` v7; main offset 0x1110 in one 0x100-byte window | PTM cursor family candidate |
| `physics` | `03 c5 51 f1` followed by `TAG0`/`SDKV`/`DATA` | Separate physics/Havok candidate family |
| `gridtextures` | no recognized marker in 0x100-byte prefix | unresolved; byte trend alone is not an index/codec proof |

Only bounded prefixes were examined. No packed sizes or full member boundaries were validated by this survey. The `populated.bd.big.nx` candidate outer-table formula remains unresolved; do not treat these offsets as extractable extents or pass them to full-member extraction tools until packed sizes are grounded independently.