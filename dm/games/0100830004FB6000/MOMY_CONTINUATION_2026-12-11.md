# Momy continuation handoff — 2026-12-11

This is the current continuation record for PR #20. It is intentionally additive and records verified source facts and next steps; it does not claim a decoder or runtime fix.

## Non-negotiable release gates
- L.A. Noire is **not successful / not proven**.
- Keep PR #20 open, Draft, and unmerged. Do not change `main`, release claims, the main APK, Persona 5 Strikers, or known-good profiles.
- Preserve source ROMFS/ExeFS, BIG.NX archive, sidecar, marker, uploaded split parts, checkpoints, backups, and previous reports. No destructive cleanup, reset, force push, or history rewrite.
- Required success evidence: validated BIG.NX member grammar + nested chunkpack framing/codec; real shaders extracted with provenance and byte/hash/pair validation; on-device Prepare; launch/menu/gameplay; inspectable runtime GLSLC capture files.

## Current GitHub source facts verified in this continuation
- PR #20 head: `978e2c077cd6f5cd3f5541aa92dff1ad3f171b29`; branch `research/la-noire-android-hook-validation`.
- Last head change adds `dm/tools/tests/test_la_noire_big_nx_index.py` to `.github/workflows/la-noire-android-hook.yml`.
- Workflow run `48610293342` succeeded on parent commit `122f2de108473ff1207829490a1566be3a31fdf1`; its job verified map/package presence, ran packer/Gradle build, and uploaded the experimental APK. It proves build/signing/artifact upload only.
- `protected-files` run `48610308710` is `startup_failure` with zero jobs; do not label it a source test failure or protected-path violation without job diagnostics.
- Last source workflow has not yet been confirmed on current PR head via run listing. Run a fresh source/CI check after a real source change.

## Shader blocker — independently confirmed
- `shader_split.py` WAD path at lines around 4368–4385 opens `out.wad.nx` and correctly finds `out/graphicsdata/programs.vfp.nx`.
- The VFP branch currently calls `glslc_shaders(data, label, need=False)`, then rewrites `#GLSLC@` to `#VFP@`. This is a format mismatch: device log reports exact WAD/member fingerprint but `records=0 unique_keys=0`.
- Device log reports WAD SHA-256 `56582429c819e3f7a4976893e2d42dde4f42842cbfb4c6a014cd17a8ab6e847d`, 689 members; VFP member index 170, ID `0x1a09464a`, offset `0x7655c80`, size `0x176e2b4`, SHA-256 `25afef81125f7c0640e3d546e2763998a519f1fb78c7115fef32b731e74f230f`.
- Prior evidence says the exact VFP yielded 4,480 structured records in an earlier desktop/manual parser and 4,480 map keys (3,561 pixel + 919 vertex), with package BIN bytes matching stage/control/code. However, this continuation could not find that parser in current branch source/history through file search. Do **not** invent a VFP record grammar.
- Next shader work: locate the original parser/commit/reference implementation, document its grammar, port a pure bounded parser, and test exact offsets + stage + control bytes + code bytes + 4,480 unique keys. Keep the six ExeFS-main shaders separate; full gate remains 4,486. Never lower gate or create placeholder rows.

## BIG.NX blocker — evidence scope
- Target `populated.bd.big.nx` is observed as `ptM#` / version field 7; size 8,472,138,912 bytes. Prior archive SHA-256 reported as `659cc79b683aa42fd218728c54562093735436bb623da078e9cb89b31044b225`.
- Supplied sidecar was previously reported as 1,068,058 bytes, 7,722 rows, 7,722 unique offsets, zero duplicates; SHA-256 `454f6de20e0a8c567f4f7ef968c54889629f6848f9afb24b2773b25dac7a0eba`. Confirm exact archive/sidecar association before treating it as authoritative.
- Sidecar family census: graphics_pvscell 3,760; physics 2,141; generic_chunk 1,821; gridtextures 349. Separate prior partial tail correlation: 3,613 rows map physics 2,141 + scenecell 1,472; 4,109 remain unexplained. These are correlations only.
- Generic `trM#` 0x14 footer schema is rejected for this ptM# archive; `scripts/la_noire_big_nx_index.py` currently embodies this candidate footer schema and extracts RAW bytes from it. Do not use its parser/extractor as authoritative PTM decoder despite synthetic tests. Keep its applicability scoped to fixtures/other proven archive families.
- Eight physics samples showed a candidate Havok TAG0 structure; it does not establish the enclosing PTM grammar or codec.
- Sidecar parent/container strings do not establish physical container ranges. Do not treat next sidecar offset as member end.
- No full PTM outer index, complete member boundaries, packed/raw semantics, chunkpack framing or codec is proven.

## Next engineering work
1. Search commit/tree history for the earlier VFP parser and/or desktop analysis script; the latest recursive tree search found only `dm/gfx/tools/la_noire_wad.py`, related tests, and BIG.NX scan tools, not a dedicated VFP parser file.
2. Implement VFP parser only after source grammar located; keep a separate helper module and tests if possible. Test on the exact VFP fixture/hash or a verified extracted payload; verify every record key/stage/control/code against map and package BINs.
3. For PTM, perform a metadata-only, read-only cohort census at the 7,722 sidecar offsets. Validate archive identity and sidecar exact association, then sample physics/scenecell/graphics_pvscell/gridtextures independently with deterministic training/holdout split. Report bounded byte windows and fingerprints; do not follow guessed pointers or decode guessed codecs.
4. Establish physical starts/ends and non-overlap independently; only then add a read-only family-specific member parser with strict bounds/overflow/output caps and malformed/truncated/overlap tests.
5. Keep source tests and APK build as separate CI jobs; do not rerun unchanged Prepare. Rebuild and ask user to test only after the 4,486-shader fail-closed gate is genuinely satisfied.
6. After any change, inspect diff, run all affected tests, recheck branch head and PR state, and record exact run ID/commit/artifact.

## Last action
This handoff is being added as an additive documentation file to PR20's existing research branch. No production/source-code behavior is changed by this file.


## VFP source repair update (2026-12-11, PR20 continuation)
- Located the original VFP parser in the merged PR #6 source history (the implementation had been removed from the current PR20 splitter during later restructuring).
- Restored an explicit WAD -> VFP scan route in `dm/gfx/tools/shader_split.py`. It no longer feeds `programs.vfp.nx` into generic `glslc_shaders()`.
- Restored parser grammar: four u64 header fields; VFP header records of 0x120 bytes; separate control and code arrays; each header carries sequential control/code offsets and lengths at +0xc0; each control/code pair passes the existing stage and `check()` validation.
- WAD member ranges and names are validated before calling the VFP parser. This currently reads the WAD as one byte string; assess memory impact on the Android device and refactor to a bounded/streamed implementation if real-device memory evidence requires it.
- Added `dm/tools/tests/test_la_noire_vfp.py` with six synthetic tests and included it in the L.A. Noire source regression workflow.
- Fixed the source workflow to run on pushes to the PR20 research branch, not only pull_request/workflow_dispatch. Latest run at handoff: 48653037740 (queued at last check) on head 521185a4fcf7e9e85feab364c1c88aa6d51b3122.
- The six synthetic tests are not yet reported passing by CI. No replay of the exact 2.4 MiB device VFP member against 4,480 map rows has been executed in this environment. Therefore this is an implementation restoration / candidate fix, not yet a verified runtime repair.

## PTM v7 / BIG.NX remains blocked
- Do not route `populated.bd.big.nx` through the legacy generic `la_noire_big_nx_index.py` 12-byte footer prefix + 20-byte row hypothesis as a production decoder. It only has synthetic fixtures and a partial correlation; it is not complete PTM v7 proof.
- Continue read-only fixed-window cohort sampling across physics, scenecell, graphics_pvscell and gridtextures, including holdout offsets and exact archive/sidecar provenance. Establish all member physical extents and codecs independently before extraction or decompression.
- Until that happens, BIG.NX decoder status remains NOT IMPLEMENTED / NOT VALIDATED.


## CI verification checkpoint — 2026-12-11
- Latest source regression workflow run: **48654998360**, commit `f72c6a5c0d04b822da80f3708ba3bc1f46560971`, conclusion **success**.
- Verified job steps:
  - native NSP importer regression: success
  - isolated VFP + WAD regression: success (14 total VFP/WAD tests)
  - combined GLSLC / L.A. Noire source regression: success (179 tests in the Python suite)
  - low-memory split spill regression: success
  - release guard confirming L.A. Noire remains out of supported title lists: success
- Prior source-suite fixture failures were corrected: VFP test magic/stage/control/code fixture bytes, malformed-WAD test now exercises shared `wad_members()`, and legacy BIG.NX synthetic fixture now has three distinct sidecar offsets and expected raw bytes at its actual member start.
- Experimental APK workflow run `48654998335` on the same commit was still `pending` at the last inspection. No artifact ID/hash is available yet.
- These CI passes prove source regression coverage only. They do **not** prove that the real 24.6 MB VFP member replays all 4,480 records, that 4,486 shaders are available to Pack, or that device Prepare / Pack / launch / gameplay succeeds.
- PTM v7 BIG.NX remains **not decoded**: the exact 30 split parts are not all available in the Library results found so far (only .001 and .003 were visible in the initial listing); the 1,068,058-byte sidecar is available in Library. Do not start physical-boundary inference from the sidecar alone. First recover and verify every archive part or locate the extracted exact 8,472,138,912-byte archive, then hash and verify it against the sidecar's source association.


## Original VFP payload replay — direct byte validation completed (2026-12-11)
- The original Library attachment `programs.vfp.nx` was materialized and its SHA-256 is `25afef81125f7c0640e3d546e2763998a519f1fb78c7115fef32b731e74f230f`, matching the exact device-log VFP member hash.
- The companion `la-noire-vfp-package-verification.tsv` contains 4,480 rows: 919 vertex + 3,561 pixel. All 4,480 rows say PASS for key, stage, control bytes and code bytes.
- The restored VFP reader's grammar was replayed independently on the original 24,568,500-byte payload: 4,480 headers of 0x120 bytes; headers start 0x1028b4, controls start 0x23d8b4, code start 0xb3acb4; declared header/control/code arrays were consumed exactly.
- Direct replay confirmed 4,480/4,480 header offsets, control offsets, code offsets, control sizes, code sizes, header magic, control magic, code magic and stage assignments against the verification TSV; zero structural errors.
- Machine-readable result is in `dm/games/0100830004FB6000/VFP_ORIGINAL_REPLAY_VALIDATION_2026-12-11.json` (commit `533acd13a88b9d848940916dd339a1d0d8ca4829`).
- This validates the restored parser's actual data layout and exact mapping on the original VFP file, not only synthetic fixtures. It does **not** independently recreate each `dm_ctl_sha16` from package BINs in this replay, does not prove the six ExeFS-main shader records, and does not mean Android Prepare/Pack/gameplay succeeded. Current evidence is 4,480 VFP source records, plus six previously observed ExeFS-main candidates; keep the 4,486 gate fail-closed until actual package/Prepare evidence is complete.
