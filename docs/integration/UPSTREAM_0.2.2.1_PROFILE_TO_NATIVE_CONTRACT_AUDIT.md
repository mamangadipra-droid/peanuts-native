# Upstream 0.2.2.1 Profile-to-Native Contract Audit

Date: 2026-12-17

## Scope and immutable references

Read-only source comparison. No production source, PR27, PR20, or `main` was modified.

- Community PR branch: `integration/community-0.2.0`, audited head `a203797e5da2e0611588de49f4009a1671c871a0`
- Upstream target: `igawa6/peanuts-native` commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- PR27 remains Draft and unmerged.

## Verified source identities

| File | PR27 blob | Upstream blob | Result |
|---|---|---|---|
| `android/app/src/main/java/dev/peanuts/build/ProfileManifest.java` | `62dfd7cd250ea6c5e8347233eda7a3dacf6f9103` | `62dfd7cd250ea6c5e8347233eda7a3dacf6f9103` | Identical |
| `android/app/src/main/java/dev/peanuts/build/GenericProfile.java` | `908a1e6ccb4ed36f4995b27a206d3f432312aed7` | `323ca1c1d93878201b14f523b5f0ebb735a74087` | Different |
| `dm/gfx/vk_android/vka_pso.c` | `552299c4ff54810957fdc572a5b38464c662ec28` | `c6e0a8d83508978f28d7a54d17b821e4de57ffe0` | Different |

## Confirmed data path

1. Android `GenericProfile.envLines()` emits `DM_PROFILE_PATH`, `DM_PROFILE_SEED`, `DM_PROFILE_PAIRS`, `DM_PROFILE_PROGRAMS`, and `DM_PROFILE_MANIFEST`.
2. `ProfileManifest` converts distinct `R` rows from `pso_manifest.tsv` into 64-byte native `prec` records.
3. Android passes the resulting manifest file path as `DM_PROFILE_MANIFEST`.
4. Native Vulkan `vka_pso.c` reads that path and appends the 64-byte manifest records to the shader-part preparation list.

PR27 already has the manifest producer and consumer. The Java `ProfileManifest.java` blob is byte-for-byte identical to upstream. The manifest path is not missing.

## Confirmed native format mismatch: DM_PROFILE_PROGRAMS

PR27 reads `DM_PROFILE_PROGRAMS` as a flat array of 64-byte `prec` records:

```c
size_t qn = 0;
uint8_t *qd = prep_full() ? pl_slurp(getenv("DM_PROFILE_PROGRAMS"), &qn) : NULL;
size_t nq = qn / sizeof(prec);
...
memcpy(g_pairs + g_npairs, qd, nq * sizeof(prec));
```

Upstream v0.2.2.1 explicitly documents `DM_PROFILE_PROGRAMS` as `vk_programs.bin`, accepting:
- `PNTPGRP3`: 16-byte header plus 144-byte `lrec` records;
- legacy flat 64-byte `prec` records.

Upstream uses `plearn_parse(qd, qn, ...)` for the profile's `DM_PROFILE_PROGRAMS` list. The same parser is also used for the native learned-programs sidecar (`<prewarm list>.programs2`). Those are related but distinct inputs; do not conflate the profile asset with the learned sidecar.

**Impact:** A profile/kit `DM_PROFILE_PROGRAMS` asset encoded as `PNTPGRP3` is not interpreted according to its format by PR27. PR27 divides the complete byte length by 64 and copies from byte zero, so the 16-byte header and 144-byte records are misinterpreted as 64-byte records. This is a source-level format incompatibility. A runtime crash or user-visible symptom has not been demonstrated.

The upstream parser checks the magic, header length, record size, and record alignment before accepting PNTPGRP3; malformed data carrying the PNTPGRP3 magic is rejected rather than reinterpreted as legacy. Legacy 64-byte records are converted into the newer internal `lrec` representation. Porting only the parser declaration is insufficient: all accesses and hashes must consistently use the `lrec.p` member and preserve texture metadata semantics for PNTPGRP3.

The packaging/build boundary confirms this is not hypothetical format drift: upstream `android/app/build.gradle` accepts either PNTPGRP3 (header + 144-byte records) or legacy 64-byte records for `dm/games/<id>/vk_programs.bin`; PR27's Gradle task accepts only lengths divisible by 64. Thus a valid 144-byte record list can be rejected by PR27's build gate, while a PNTPGRP3 file whose total length happens to be divisible by 64 can pass the old length-only gate and then be misread by its native consumer. The upstream Python test `peanuts/tests/test_pso_learn_format.py` covers both parser semantics and build.gradle format validation.

## Android producer / kit selection delta

The upstream `GenericProfile.java` is longer and adds kit-aware paths for games supplied by a remote build kit, including extraction of kit play files and selection of kept or cached kit program data. PR27's `GenericProfile.java` has no equivalent `kitPlay()` path. This must be reviewed alongside the upstream `Kits.java` manifest, pinning, overlay, and retained-kit rules.

The manifest Java class itself is identical, but that does not establish parity of its inputs: upstream remote-kit flow can derive manifest records from the cached kit, while the APK's tools archive path is used for bundled assets. Cache reuse, kit changes, and stale destination handling require dedicated JVM tests.

## Other native pipeline-cache changes coupled to the format

Upstream `vka_pso.c` additionally changes learned-program storage and cache identity:
- introduces `lrec` (144 bytes) containing a `prec` plus texture-use/texture-stage metadata;
- adds the `PNTPGRP3` header and parser, while retaining legacy 64-byte support;
- hashes learned records with `lrec_hash`, including texture metadata when present;
- changes the learned-program sidecar and cache/stamp accounting, including a delta/fold path and a `learn_main` stamp field;
- changes list membership/hash calculations and record access to the nested `.p` field.

These are not safe as isolated textual substitutions. The parser, in-memory representation, learned-file writer/reader, list identity, and cache stamp must be treated as one migration.

## Test inventory delta

Repository directory listings confirm PR27 has `test_profile_manifest.py` and `ProfileManifestJvmTest.java`, but does not have upstream's `test_pso_learn_format.py` or `test_generic_profile_install.py`. The local JVM test directory likewise has `ProfileManifestJvmTest.java` but no `GenericProfileInstall` test. Upstream's PSO format test compiles extracted native functions under ASan/UBSan and checks legacy parsing, PNTPGRP3 parsing (including a 3-record file whose total byte length is divisible by 64), malformed-magic rejection, texture metadata hashing, and build.gradle validation. Upstream's GenericProfile install test exercises asset refresh, kit play files, manifest/program selection, modded profiles, and kit-added titles. These are concrete test coverage gaps in the PR27 branch, not evidence that existing tests fail.

## Required regression matrix before enabling upstream kit/program data

1. Port upstream `peanuts/tests/test_pso_learn_format.py` behavior into PR27's test layout: native parser fixtures for PNTPGRP3 zero/multiple records, wrong record size, truncated header/record, trailing bytes, and invalid stage count; valid legacy records; plus build.gradle acceptance/rejection fixtures.
2. Cross-language golden fixture: bytes produced/packaged by the Java/kit path must parse into exact expected native records.
3. Legacy compatibility: existing 64-byte `DM_PROFILE_PROGRAMS` and old `.programs2` data remain readable and are upgraded/written safely where applicable.
4. Texture metadata: PNTPGRP3 texture-use/stage values survive parse, hash, deduplication, save, reload, and preparation.
5. Cache identity: changed program data invalidates the list stamp; unchanged shader parts remain reusable only under upstream's validated cache rules.
6. JVM tests for GenericProfile/Kits: bundled APK assets, remote kit, kit-added title, missing kit, pinned/kept kit, damaged kit, stale manifest cache, APK update with reused version code, and no-manifest title.
7. Exact candidate SHA Android build, native tests, required CI, and device launch with logs proving the selected kit/program source and preparation counts.

## Decision

**Do not feed PNTPGRP3 program assets to PR27's current build/runtime path.** Both ends are behind: PR27 Gradle validates only 64-byte multiples, and PR27 native code consumes only flat 64-byte records. Port the upstream format validator and parser plus `lrec`/cache semantics with tests, then reconcile Android kit selection and cache behavior. Keep PR27 Draft and do not merge until exact-candidate CI and runtime checks pass.

## Evidence links

- [PR27 native vka_pso.c](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/dm/gfx/vk_android/vka_pso.c)
- [Upstream v0.2.2.1 native vka_pso.c](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/dm/gfx/vk_android/vka_pso.c)
- [PR27 GenericProfile.java](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/android/app/src/main/java/dev/peanuts/build/GenericProfile.java)
- [Upstream GenericProfile.java](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/android/app/src/main/java/dev/peanuts/build/GenericProfile.java)
- [Upstream Kits.java](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/android/app/src/main/java/dev/peanuts/build/Kits.java)
- [PR27 android/app/build.gradle](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/android/app/build.gradle)
- [Upstream android/app/build.gradle](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/android/app/build.gradle)
- [Upstream PNTPGRP3 parser/build-gate regression test](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/peanuts/tests/test_pso_learn_format.py)
- [Upstream GenericProfile install/kit regression test](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/peanuts/tests/test_generic_profile_install.py)
- [Upstream profile-manifest tests](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/peanuts/tests/test_profile_manifest.py)
