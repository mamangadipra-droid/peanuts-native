# PSO learned-program format boundary: verified mismatch and containment

## Scope and immutable comparison points

- Community audit branch at the time of inspection: `integration/community-main-custom-ui`.
- Community native source: `dm/gfx/vk_android/vka_pso.c`, blob `552299c4ff54810957fdc572a5b38464c662ec28`.
- Community Android build logic before containment: `android/app/build.gradle`, blob `6078dea3c7bac3f78c09d69e8cf2b2a47f7f74b2`.
- Official upstream: `igawa6/peanuts-native`, tag `v0.2.2.1-1`, commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.
- Upstream native source: blob `c6e0a8d83508978f28d7a54d17b821e4de57ffe0`.
- Upstream regression test: `peanuts/tests/test_pso_learn_format.py`, blob `5b0788e6beac0c5861b41a06b6a6c59f99eab146`.

## Proven incompatibility

The community native implementation uses the legacy `prec` record, statically asserted to 64 bytes. Its profile-program loading path treats the input as legacy records. The community Gradle packaging code previously accepted any `vk_programs.bin` whose byte length was divisible by 64.

The upstream format adds:
- legacy: a sequence of 64-byte `prec` records;
- v3: `PNTPGRP3` magic, a 16-byte header, then 144-byte `lrec` records.

Upstream's test constructs a valid three-record v3 file of 448 bytes (16 + 3 * 144). Since 448 % 64 == 0, the old community Gradle check accepts it. The community native reader does not implement the v3 header/record parser and can therefore interpret those bytes as seven legacy records. This is a format-boundary defect, not a speculative performance concern.

The upstream parser validates the v3 magic, header size, record size, and record alignment. A malformed v3 file is rejected rather than falling back to legacy parsing. Upstream's regression test also exercises legacy records, v3 records, malformed v3 input, texture metadata/hash behavior, and build.gradle validation.

## Change applied: fail-closed containment

Commit `5cb4af1968c32188f6a6401024469d5cc7c48c85` updates `android/app/build.gradle`:
- reads the profile program bytes once;
- detects the `PNTPGRP3` magic;
- rejects v3 explicitly while this branch's native reader remains legacy-only;
- then validates legacy 64-byte alignment and packages only those bytes.

Commit `46ac5df6fd60892ad6b4abb33bbd076ece1eb92d` adds `peanuts/tests/test_program_format_boundary.py`:
- reproduces the 448-byte v3 alignment trap;
- preserves acceptance of 64-byte legacy records;
- rejects malformed v3 magic even when the file is 64 bytes;
- asserts the Gradle magic rejection occurs before the legacy alignment check.

## What this does and does not prove

This is a **fail-closed build-boundary mitigation**, not the full upstream format migration. It prevents a v3 profile file from being packaged by this legacy-only build path. It does not add native v3 support, migrate existing learned sidecars, or prove every runtime source of `DM_PROFILE_PROGRAMS` is constrained by this Gradle path.

The complete fix requires a coordinated migration of:
1. `prec` to the v3 `lrec` representation, including texture metadata and patch control-point state;
2. v3 parser and strict malformed-header behavior;
3. hashing, deduplication, learned-record persistence, and legacy-to-v3 upgrade behavior;
4. all consumers that currently assume `prec` rather than `lrec`;
5. Android build validation and tests for both accepted legacy and v3 formats;
6. runtime/sidecar compatibility and cache invalidation/versioning.

Do not cherry-pick only the parser from upstream: its callers, hashes, persistence, and record layout changed together. Do not claim v3 support until the complete migration and its sanitizer-backed regression tests pass on the exact candidate SHA.

## Validation status at this checkpoint

- GitHub confirms the two commits and file blobs on the audit branch.
- The added Python test has **not yet been executed in a local checkout** in this session.
- No CI runs or check-runs were reported for audit-branch head `46ac5df6fd60892ad6b4abb33bbd076ece1eb92d` at the time of inspection.
- PR #27 remains open, Draft, unmerged, and its head remains `a203797e5da2e0611588de49f4009a1671c871a0`. This audit branch change has not been applied to PR #27.
