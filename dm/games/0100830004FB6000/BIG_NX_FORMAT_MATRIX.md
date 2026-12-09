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
