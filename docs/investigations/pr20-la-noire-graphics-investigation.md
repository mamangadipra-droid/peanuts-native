# PR20 — L.A. Noire Android Graphics Investigation Log

**Date:** 2026-12-17  
**Repository:** `mamangadipra-droid/peanuts-native`  
**Branch:** `research/la-noire-android-hook-validation`  
**Title ID:** `0100830004FB6000`  
**Inspected source commit:** `10d8dc1517e86b02682f434f20998b864eeb3159`

This is an append-only investigation checkpoint. Preserve earlier evidence; add later findings as dated sections.

## Objective

Investigate the L.A. Noire Android teal/green-blue screen while keeping the work focused on graphics. Do not modify source, shader archives, runtime configuration, or game data until a causal explanation is supported by evidence.

## Confirmed source-audit clarifications

1. In `keys_hash(sd, 0)`, `!sd->control` is the return-zero condition on the inspected path. If control exists but code is unavailable/invalid by the `code` predicate, the function hashes control-only and returns success. Therefore the `prog_key()` bit-setting issue is limited to the missing-control case; it is not a general negative-cache condition.
2. `nvn_prog_keys_set()` has a single repository caller in the frame-capture replay path. A null `k->owner` is intentional for keys set by frame capture. Normal gameplay program setup assigns `k->owner = o` in `nvnProgramSetShaders()`.
3. These are source-level findings for the inspected commit, not proof that either condition caused the visible graphics issue.

## BTCDBTCD archive identity

Four candidate package directories were compared on-device:
- `~/la-noire-pr20-research/dm/games/0100830004FB6000`
- `~/peanuts-native-pr20-investigation/dm/games/0100830004FB6000`
- `~/la-noire-pr20-crash-test/dm/games/0100830004FB6000`
- `~/la-noire-restore-test/peanuts-native/dm/games/0100830004FB6000`

All four directories reported identical size and SHA-256 for each of the four archive files:

| Archive | Size (bytes) | SHA-256 |
|---|---:|---|
| `vs_final.bin` | 5,624,592 | `e86189121033a2a4c3404691d6bda3d971b0397d6577cc775393a36a2e93d4c6` |
| `ps_final.bin` | 16,845,552 | `aa6e20eeebf2d184d25e4ac18770105a848bbe13737515158e2824af72113690` |
| `vs_main.bin` | 2,672 | `ac0328ab13639439a6b4208d3603cf2fba2451c770f5635a02a0ae11b651f8ca` |
| `ps_main.bin` | 26,160 | `2091645c98a9772c6ba1e086a10d045fd24ca057ec88e5ca72c17f9c2b86bdee` |

## BTCDBTCD structural scan

**Command executed (read-only):**
```bash
python3 compare_shader_dumps_btcd_audited.py --pkg-dir "$HOME/la-noire-pr20-research/dm/games/0100830004FB6000"
```

**Observed output:**
- `vs_final.bin`: 919 records seen, 919 valid non-empty, 0 errors, COMPLETE.
- `ps_final.bin`: 3,561 records seen, 3,561 valid non-empty, 0 errors, COMPLETE.
- `vs_main.bin`: 1 record seen, 1 valid non-empty, 0 errors, COMPLETE.
- `ps_main.bin`: 5 records seen, 5 valid non-empty, 0 errors, COMPLETE.
- Total: 4,486 records seen; 4,486 valid non-empty; 4,486 unique code hashes; 0 errors; all scans COMPLETE.

**Supported conclusion:** all four scanned archives were structurally traversed to completion by the audited parser, with no reported record-boundary or format errors. This does not establish whether the four runtime-missing shaders are present in the archives.

## Four runtime-missing shader keys

| Key | Stage reported in runtime log |
|---|---:|
| `c044d8759d2a5c7d` | 0 |
| `46a916b6c242e79e` | 0 |
| `17d6f46fab363d91` | 1 |
| `1149559205114c75` | 0 |

## Current status

- Archive identity across the four candidate directories: **confirmed identical** for the four named files.
- BTCDBTCD scan: **complete**, 4,486/4,486 valid non-empty records, zero reported errors.
- Runtime `.ctl` and `.code` dump comparison for the four keys: **not yet performed**.
- Root cause of the teal/green-blue screen: **not established**.
- No source, archive, or runtime configuration changes are authorized by this checkpoint.

## Next evidence required

1. Locate the four pairs of runtime dump files (`<key>.ctl` and `<key>.code`) if they exist.
2. Validate each dump's declared `ncode`, actual code length, and recomputed shader key.
3. Compare SHA-256(code) against the 4,486 indexed archive records.
4. Report each key as exact code match, same code with differing control/key, no code match, or malformed/insufficient data.
5. Treat an incomplete archive scan or no code match as inconclusive regarding runtime GLSLC; consider additional archives and load-time transformations before drawing conclusions.

## Evidence discipline

Keep observed output separate from interpretation. Do not infer that missing shader keys caused the teal screen without a demonstrated connection to the affected draw/render-target path. Do not patch or relaunch solely on the basis of this checkpoint.


## Checkpoint — runtime shader dump discovery (2026-12-17)

**User-provided Termux command (read-only):**
```bash
find "$HOME" /sdcard/Android/data/dev.nxnative.android.lanoire/files -type f \\( -name '*.ctl' -o -name '*.code' \\) -print 2>/dev/null | grep -E 'c044d8759d2a5c7d|46a916b6c242e79e|17d6f46fab363d91|1149559205114c75'
```

**Observed paths:** all four target keys have both `.ctl` and `.code` files in each of these two directories:
- `~/la-noire-pr20-evidence-20261217/shdump_app`
- `~/la-noire-pr20-restore-test/shdump_app`

**What this establishes:** eight expected dump files per directory (four control files and four code files) were found by filename. It does not yet establish that the two directory sets are byte-identical, that the dump contents are complete/valid, or that their computed keys match their filenames.

**Next step:** compare file sizes and SHA-256 across both dump directories without modifying them. If they are identical, run the audited matcher against one directory; if they differ, preserve and compare both results separately. No game relaunch, source edit, archive edit, or runtime configuration change is required at this stage.


## Checkpoint — four runtime shader dumps validated and compared (2026-12-17)

**Evidence input:** user-uploaded `pr20-shader-evidence-20261217.tar.gz` (5,849,305 bytes). The archive contained the four package shader files and both complete `shdump_app` directories.

### Dump set integrity

Both directories contain all eight expected files (four `.ctl`, four `.code`). Every corresponding file in the evidence and restore-test directories is byte-for-byte identical.

For all four keys, each `.ctl` is 2,104 bytes and each `.code` is 512 bytes. Recomputed `SHA256(ctl || code)[:8]` matches the runtime filename exactly:

| Runtime key | Recomputed key | .ctl bytes | .code bytes |
|---|---|---:|---:|
| `c044d8759d2a5c7d` | `c044d8759d2a5c7d` | 2,104 | 512 |
| `46a916b6c242e79e` | `46a916b6c242e79e` | 2,104 | 512 |
| `17d6f46fab363d91` | `17d6f46fab363d91` | 2,104 | 512 |
| `1149559205114c75` | `1149559205114c75` | 2,104 | 512 |

SHA-256 of the four `.code` payloads:
- `c044d8759d2a5c7d`: `99fe857aa3cc7ad0cc2d2e90adf3528e1e28e550a617f518f3f6d1ff67a7067f`
- `46a916b6c242e79e`: `eb0bab07d40e2932a3fee6d1d4a1b0a4a806880d905d7bf732191a03133bc885`
- `17d6f46fab363d91`: `996dc4c2e9fa9573364acdbbe2fe9558423a1ad5e27a01e0f2fd051de60e84eb`
- `1149559205114c75`: `a18baed71b0b29e5c6beccc185166d84efe6f5f354c0f956ad2468fbb10ca24e`

### Independent package record scan and comparison

Used the repository's documented BTCDBTCD record layout from `dm/gfx/tools/vk_android_build.py:record_key()` and `dm/gfx/tools/shader_split.py:package_record()`: record header `BTCDBTCD`, control length at +0x28, code length at +0x2c, then 0x38-byte header + code + control. Read-only parser validated every record boundary and recomputed the runtime-style key from control followed by code.

| Archive | Records parsed | Final byte offset | File size | Boundary errors |
|---|---:|---:|---:|---:|
| `vs_final.bin` | 919 | 5,624,592 | 5,624,592 | 0 |
| `ps_final.bin` | 3,561 | 16,845,552 | 16,845,552 | 0 |
| `vs_main.bin` | 1 | 2,672 | 2,672 | 0 |
| `ps_main.bin` | 5 | 26,160 | 26,160 | 0 |

For each of the four runtime code payload SHA-256 values, the scan found **zero exact code-byte matches** in all 4,486 package records. It also found zero records whose recomputed full runtime key matched any of the four keys.

### Supported conclusion and limits

- Both dump sets are byte-identical.
- All four runtime dump pairs are internally validated: their control+code hashes reproduce the reported runtime keys.
- All four supplied package archives were parsed completely to EOF with no record-boundary errors.
- None of the four runtime code payloads appears byte-for-byte in those 4,486 records.

This is evidence that the four captured code payloads are absent from the four supplied package archives as exact byte sequences. It does **not** prove runtime GLSLC is the source: another package/archive, a runtime transformation, or a different source path remains possible. It also does not prove these four shaders caused the teal screen; the render/draw relationship still needs evidence.

### Next investigation

1. Trace how these four code payloads are produced and whether any runtime transformation occurs before `nvnProgramSetShaders()`.
2. Identify additional package inputs/archives that may contain their code.
3. Correlate the repeatedly missing vertex key `1149559205114c75` and the other three keys with the affected draw/render-target sequence before proposing any graphics fix.
4. Keep source, archive, and runtime configuration unchanged until that causal link is established.
