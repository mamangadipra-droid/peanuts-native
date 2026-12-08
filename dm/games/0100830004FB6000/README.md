# L.A. Noire — profile research notes

## Experimental shader table and package assets (2026-12-08)

The full native shader table supplied for experimental testing is stored as:
- `shader_map.tsv.gz` — compressed copy of the original 483,260-byte TSV.
- Decompressed SHA-256: `d2e73f95adb26dfe7e9457ddb39c4b22937d94fb44e32ae07bccf049954ce299`.
- Decompressed line count: 4,489 including the 3-line header; 4,486 shader entries.
- Stages: 920 vertex and 3,566 pixel.
- The original table and four package BINs were byte-level checked: every package/index key matches its native package record. This is internal consistency, not proof of exact RomFS build provenance.

The four package assets are tracked in this profile:
- `ps_final.bin`: 3,561 map rows; 16,845,552 bytes.
- `ps_main.bin`: 5 map rows; 26,160 bytes.
- `vs_final.bin`: 919 map rows; 5,624,592 bytes.
- `vs_main.bin`: 1 map row; 2,672 bytes.

The dedicated experimental APK workflow (run `48110682696`, 2026-12-08) verified all 4,486 map rows, all four non-empty package files and contiguous indexes; built the on-device packer stage; completed the Gradle APK build; verified the APK v2 signature; and uploaded artifact `la-noire-experimental-debug-apk` (artifact `16189554463`). This validates build/package assembly, not Prepare or game execution.

## Identity and runtime limitations

This profile remains experimental and not release-ready. Keep title `0100830004FB6000` excluded from `peanuts/release-titles.txt` and public supported-game claims. The six supplied v0 ExeFS Build IDs are recorded in `game.tsv`, but the exact RomFS provenance of the native shader inputs is not independently proven. Device Prepare, game launch, menu, gameplay, and real runtime GLSLC capture have not yet been demonstrated by this integration.

The two padding-pair rows and comment-only facts file are retained exactly as supplied; no shader facts or pipeline pairings are inferred.

## On-device Prepare result (2026-12-09)

The user supplied build log `build-log-0100830004FB6000-20261209-003547-7349f565f8da42fc8548628f383cfee1.zip` from experimental APK `0.1-bringup`, installed on vivo I2508 / Android 17 (API 37). The failure is at the shader stage (Prepare reached 92%; 80/80 RomFS files enumerated), not in rewrite:
- Rewrite completed all 1,000/1,000 code units with exit code 0.
- The splitter found only six shaders from ExeFS main (5 pixel, 1 vertex).
- No runtime GLSLC output was present at `base/glslc_capture`; the log explicitly reports that runtime-compiled shaders will have no translation.
- The full scan marked 11 large `.big.nx` files unreadable because this code path only performs a raw memory-mapped signature scan and does not decode archive members. The affected files include `audio.big.nx`, `cases_1_1.big.nx`, `da.big.nx`, `dlc.dlc1.big.nx`, `moviesfirstchunk.big.nx`, `populated.bd.big.nx`, `populated.lowlodenv.big.nx`, `populated.navmesh.dev.big.nx`, `props.big.nx`, `props.high.big.nx`, and `reftextures_populated.big.nx`.
- This message is a decoder-coverage limitation, not evidence that the dump bytes are damaged. Do not instruct the user to redump based only on this error.
- The retry repeated successful code rewrite and again failed at shader scan for the same archive-reader limitation.

Next engineering gates:
1. Implement and test a read-only decoder for the actual L.A. Noire BIG.NX/member/chunkpack formats, starting with the verified sidecar/offset evidence and maintaining strict bounds checks. A raw signature hit is not a validated shader record.
2. Connect the recovered archive shader sources to the 4,486-row map and four package assets; establish exact matching base v0 RomFS + ExeFS provenance.
3. Add a research-only/manual runtime GLSLC capture path or otherwise produce the required validated capture outputs; do not silently omit runtime shaders.
4. Re-run the dedicated Android APK workflow, then test Prepare, launch, menu and gameplay on device.

Keep the title experimental and PR #20 in draft. Do not claim compatibility or merge to main until archive shader coverage and device testing pass.
