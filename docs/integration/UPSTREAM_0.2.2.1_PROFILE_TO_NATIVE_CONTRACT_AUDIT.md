# Upstream 0.2.2.1 Profile-to-Native Contract Audit

Date: 2026-12-17

## Scope and immutable references

This is a read-only comparison. No production source, PR27, PR20, or `main` was modified.

- Community PR: `integration/community-0.2.0`, head `a203797e5da2e0611588de49f4009a1671c871a0`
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
4. Native Vulkan `vka_pso.c` reads that path in its shader-part preparation setup and appends the manifest records to the preparation list.

PR27 already has the `DM_PROFILE_MANIFEST` producer and consumer. Its `ProfileManifest.java` blob is byte-for-byte identical to upstream. The manifest path is therefore not missing from PR27.

## Confirmed incompatibility candidate: learned program file format

PR27 native code reads `DM_PROFILE_PROGRAMS` as a flat array:

```c
size_t qn = 0;
uint8_t *qd = prep_full() ? pl_slurp(getenv("DM_PROFILE_PROGRAMS"), &qn) : NULL;
size_t nq = qn / sizeof(prec);
...
memcpy(g_pairs + g_npairs, qd, nq * sizeof(prec));
```

Upstream v0.2.2.1 instead uses `plearn_parse(qd, qn, ...)` to decode both:
- `PNTPGRP3`: 16-byte header plus 144-byte records;
- legacy 64-byte records.

Upstream `GenericProfile` also selects a kit-provided program list in a path where PR27 currently selects only the kept-kit file or APK asset. The exact source selection and cache invalidation semantics must be reconciled with the newer Kits contract.

**Impact:** A v0.2.2.1 kit/program asset in `PNTPGRP3` form is not safely consumable by PR27's fixed-width 64-byte interpretation. The byte count can be divided into the wrong number of records and the header can be treated as record data. This is a source-level format incompatibility; a runtime failure or visible game symptom has not been demonstrated here.

## Additional native deltas requiring a coordinated port

Upstream `vka_pso.c` also:
- parses learned program records with `plearn_parse` and handles legacy records;
- validates/normalizes the parsed record representation;
- changes pipeline-list hashing and record access through the newer `.p` member;
- handles manifest records as the same 64-byte native `prec` payload;
- adds pipeline preparation behavior and cache/stamp handling beyond the PR27 implementation.

Do not transplant only the Java producer or only the C parser. These changes form one serialization and cache-identity contract.

## Required regression matrix before enabling the new kit path

1. JVM tests for `ProfileManifest` and `GenericProfile`: bundled APK assets, remote kit, missing kit, stale cached manifest, APK update with unchanged version code, and title with no manifest.
2. Native parser fixtures: valid `PNTPGRP3` with zero/multiple records; valid legacy 64-byte records; truncated header; truncated record; invalid stage count; empty file.
3. Cross-language golden fixture: Java/kit-produced bytes must parse into the exact expected native records.
4. Cache identity: the same logical list yields deterministic stamp/hash; changed program data invalidates the prepared-list stamp; unchanged shader parts remain reusable only under the upstream cache rules.
5. Build/runtime: exact candidate SHA Android build, native tests, CI, then device launch with logs proving the expected program and manifest counts.

## Decision

**Do not enable the upstream v0.2.2.1 kit/program format on PR27 yet.** The native `DM_PROFILE_PROGRAMS` consumer is demonstrably behind the upstream serialization contract. First port the parser and its tests together with the Android source-selection/cache semantics; then reconcile the wider native pipeline-cache changes. Keep PR27 Draft and do not merge until all required checks pass.

## Evidence links

- [PR27 native vka_pso.c](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/dm/gfx/vk_android/vka_pso.c)
- [Upstream v0.2.2.1 native vka_pso.c](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/dm/gfx/vk_android/vka_pso.c)
- [PR27 GenericProfile.java](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/android/app/src/main/java/dev/peanuts/build/GenericProfile.java)
- [Upstream GenericProfile.java](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/android/app/src/main/java/dev/peanuts/build/GenericProfile.java)
- [Identical ProfileManifest.java blob on PR27](https://github.com/mamangadipra-droid/peanuts-native/blob/integration/community-0.2.0/android/app/src/main/java/dev/peanuts/build/ProfileManifest.java)
- [Upstream profile-manifest tests](https://github.com/igawa6/peanuts-native/blob/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2/peanuts/tests/test_profile_manifest.py)
