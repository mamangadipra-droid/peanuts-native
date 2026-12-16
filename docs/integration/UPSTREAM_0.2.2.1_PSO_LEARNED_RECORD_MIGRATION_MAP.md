# Upstream v0.2.2.1 PSO Learned-Record Migration Map

Status: source-level audit; no production code changed.
Compared repositories:
- Community PR27: `mamangadipra-droid/peanuts-native`, ref `integration/community-0.2.0`
- Upstream target: `igawa6/peanuts-native`, tag `v0.2.2.1-1`, commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- Audit branch: `integration/community-main-custom-ui`

## 1. Evidence and source identities

| Source | PR27 | Upstream v0.2.2.1 |
|---|---|---|
| `dm/gfx/vk_android/vka_pso.c` | blob `552299c4ff54810957fdc572a5b38464c662ec28` | blob `c6e0a8d83508978f28d7a54d17b821e4de57ffe0` |
| `android/app/build.gradle` | blob `6078dea3c7bac3f78c09d69e8cf2b2a47f7f74b2` | blob `bcdc833d145bb0bfab446e41423f6c1be057958f` |
| `peanuts/tests/test_pso_learn_format.py` | absent | blob `5b0788e6beac0c5861b41a06b6a6c59f99eab146` |
| `GenericProfile.java` | blob `908a1e6ccb4ed36f4995b27a206d3f432312aed7` | blob `323ca1c1d93878201b14f523b5f0ebb735a74087` |

## 2. Two distinct binary inputs — do not conflate them

### A. Profile asset: `DM_PROFILE_PROGRAMS`

Upstream documents this as `dm/games/<title-id>/vk_programs.bin`. Its accepted formats are:
- PNTPGRP3: 16-byte header followed by 144-byte `lrec` records.
- Legacy: flat 64-byte `prec` records.

The upstream parser `plearn_parse()` checks the PNTPGRP3 magic first. If that magic is present but the header, record size, or payload alignment is invalid, it returns zero; it does not reinterpret the malformed v3 file as legacy data. Valid legacy records are expanded into zero-initialized `lrec` values.

PR27 instead calculates `nq = qn / sizeof(prec)` and copies that many 64-byte chunks directly into its profile-program list. This is incompatible with PNTPGRP3. A three-record PNTPGRP3 file is 16 + 3*144 = 448 bytes, which is also divisible by 64; therefore a length-modulo-64-only check cannot detect this format confusion. This establishes a source-level contract defect, not a demonstrated runtime crash.

### B. Runtime learned sidecar: `<prewarm-list>.programs2`

This is a separate input read by `pcl_open()`. Upstream parses it with the same `plearn_parse()` routine and tracks whether legacy data was upgraded. Do not use this sidecar's historical compatibility comment as evidence that the profile asset may safely be read as flat 64-byte chunks.

## 3. Record migration is cross-cutting

PR27's learned-program representation is `prec` (64 bytes). Upstream introduces:
- `lrec`: `prec p` plus five `tex_u` and five `tex_s` 64-bit masks; asserted size 144 bytes.
- `plearn_hdr`: two 64-bit fields; asserted size 16 bytes.
- `PLEARN_MAGIC`: PNTPGRP3.
- `lrec_hash()`: starts with `prec_hash(&r->p)`, then includes the texture-use/stage masks when any are nonzero.
- `prog_parts(const lrec *)`: restores `patch_cp` from `p.pad` and the texture masks into the graphics key before shader-part preparation.
- `pf_learn_draw()`: captures the complete `lrec`, including patch control points and texture masks, before queueing it.

This means the port is not just a file parser. The in-memory type, hashing/deduplication, profile-list assembly, learned-list storage, preparation worker record access, draw-time learning, and serialization/cache upgrade behavior must move together. Any retained `prec`-only path must be intentional and explicitly limited to the legacy/manifest contract.

## 4. Build-time validation parity

Upstream `android/app/build.gradle`:
- Detects the PNTPGRP3 magic.
- Validates the 16-byte header, little-endian record-size field equal to 144, and payload multiple of 144.
- Accepts legacy only when the v3 magic is absent and total length is a multiple of 64.
- Copies the validated bytes to the generated `.programs` asset.

PR27 only checks `vk_programs.bin.length() % 64 == 0`. This both rejects some valid v3 lengths and accepts malformed/misaligned v3 payloads whose total happens to be divisible by 64. The native parser and Gradle validator must implement the same discriminator and malformed-magic policy.

## 5. Upstream regression test contract

The upstream `peanuts/tests/test_pso_learn_format.py` extracts selected functions from `vka_pso.c`, compiles a C harness with `-Wall -Wextra -Werror -fsanitize=address,undefined`, and exercises:
1. `prec_hash` compatibility over state combinations and the patch-control-point field.
2. `lrec_hash` equivalence when texture masks are zero and distinctness when masks are nonzero.
3. Legacy 64-byte records expanding to zeroed `lrec` metadata.
4. PNTPGRP3 zero-, one-, and three-record payloads (including the 448-byte alignment trap).
5. Malformed PNTPGRP3 inputs, including a 64-byte total length, never falling back to legacy.
6. Round-trip of texture masks and patch control points through draw learning and `prog_parts`.
7. Gradle acceptance/rejection cases for both formats.

PR27 has no equivalent test file. The upstream test's source extraction markers are tied to upstream function boundaries and cannot simply be copied unchanged; the harness must be adapted to the community tree and expanded to cover the community's retained behavior.

## 6. Required migration sequence

1. Port and test the record definitions and parser as one isolated native slice; preserve legacy 64-byte decoding.
2. Migrate all `prec`-typed profile/learned list storage and preparation call sites to `lrec`, including nested `.p` access.
3. Preserve texture masks and patch-control-point state across learn, deduplication, cache load/save, and preparation.
4. Port the PNTPGRP3-aware Gradle validator with exact parity to native format discrimination.
5. Add/adapt the sanitizer-backed native harness and Gradle validator tests; include malformed magic, truncated header, wrong record size, trailing bytes, empty v3 payload, legacy payloads, and the 448-byte case.
6. Separately test Android profile/kit source selection and cache invalidation. The PSO format test does not prove the kit-aware `GenericProfile` behavior.

## 7. Decision

Do not merge or cherry-pick an isolated parser into PR27 yet. The safe unit is the coordinated native record/parser/cache migration plus Gradle validation and regression coverage. Keep PR27 Draft and do not claim build/CI success until tests run on the exact integration candidate SHA. This document is an evidence map, not an implementation or runtime validation.
