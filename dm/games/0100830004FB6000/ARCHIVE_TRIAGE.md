# L.A. Noire archive triage and Prepare blocker

## Latest device evidence — 2026-12-09

The user-supplied build log from APK `0.1-bringup` shows:
- Code rewrite succeeded: 1,000/1,000; all five modules (main, subsdk0, subsdk1, subsdk2, sdk) reported done.
- Prepare reached 92% and failed at the shader stage after enumerating 80/80 RomFS files.
- Full scan found 6 shaders in ExeFS main only (5 pixel, 1 vertex).
- No captured files existed in `base/glslc_capture`, so runtime GLSLC shaders had no translation.
- 11 large BIG.NX archives were classified as unreadable because the current splitter performs only a raw mmap signature scan and does not decode archive members. This is a known decoder-coverage gap, not proof of dump corruption. Do not recommend a redump based only on this diagnostic.

Affected archives:
`audio.big.nx`, `cases_1_1.big.nx`, `da.big.nx`, `dlc.dlc1.big.nx`, `moviesfirstchunk.big.nx`, `populated.bd.big.nx`, `populated.lowlodenv.big.nx`, `populated.navmesh.dev.big.nx`, `props.big.nx`, `props.high.big.nx`, `reftextures_populated.big.nx`.

## Existing evidence to reuse

- The native profile shader map has 4,486 rows and decompressed SHA-256 `d2e73f95adb26dfe7e9457ddb39c4b22937d94fb44e32ae07bccf049954ce299`.
- Four tracked package BINs have passed byte-level map-key/index consistency checks and the dedicated APK workflow's presence/non-empty/contiguous-index checks.
- The full map's sources point into `/final/nx/out.wad.nx/out/graphicsdata/programs.vfp.nx#VFP@...`; the user's inventory has confirmed the outer `out.wad.nx` exists. This does not itself decode the other BIG.NX containers.
- Earlier `populated.bd.big.nx.offsets.txt` sidecar has 7,722 parsed rows and no malformed non-empty lines; inner paths include nested `.chunkpack.nx` / `.chunk.nx`. Preserve and reuse the original archive, sidecars, survey and checkpoints.

## Work plan

1. Do not retry unchanged Prepare: it deterministically repeats the same unsupported-archive scan.
2. Implement a read-only, bounds-checked BIG.NX decoder based on verified archive metadata and sidecar structure. Keep unknown/compressed member payloads explicitly unsupported until their codec/container is established.
3. Add synthetic unit fixtures for table bounds, duplicate offsets, invalid lengths, compressed/uncompressed member paths and malformed/truncated archives.
4. Connect supported decoded shader records to the retained full map and package assets; validate every row/key/index against the matching v0 source.
5. Separately capture actual runtime GLSLC outputs through a research-only/manual capture route; the absence of `base/glslc_capture` is a distinct coverage gap.
6. Rebuild APK and repeat on-device Prepare only after decoder and capture validation pass.

## Safety and release status

Keep this workflow read-only with respect to the original dump. Do not label archive parse failures as dump corruption without independent integrity evidence. Keep title `0100830004FB6000` out of release support and PR #20 draft until device Prepare, launch, menu and gameplay are demonstrated.

The standard shader splitter currently treats large `.big.nx` archives as raw mmap signature scans only; this note records the actual blocker, not a claim that the format has already been decoded.

## Decoder implementation status — 2026-12-09

A code change now distinguishes a raw-only large BIG.NX scan from a real file read/parse error:
- `scan_file_in()` returns the extra status tag `unsupported` for large `.big.nx` files handled by raw mmap signature scanning.
- `split_tables()` collects these messages separately from genuine `unreadable` records.
- `write_outputs()` emits a yellow incomplete-coverage warning instead of the red unreadable-file message for this case.
- A regression test asserts unsupported BIG.NX coverage is not counted as unreadable.

This corrects the diagnostic classification only. It does NOT decode any BIG.NX member and does NOT prove the 4,486-row profile map is reconstructed from the user's current dump. Shader completeness remains blocked until the format-specific decoder and actual runtime GLSLC capture are implemented and validated.
