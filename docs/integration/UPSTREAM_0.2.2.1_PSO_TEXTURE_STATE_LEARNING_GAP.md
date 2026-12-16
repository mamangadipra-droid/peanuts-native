# PSO Texture-State Learning Gap: Community vs Upstream v0.2.2.1

Status: source-level behavior gap verified; no production code changed.

## Source identities

- Community audit branch: `integration/community-main-custom-ui`
- Community PR27 source file `dm/gfx/vk_android/vka_pso.c`: blob `552299c4ff54810957fdc572a5b38464c662ec28`
- Upstream tag: `igawa6/peanuts-native:v0.2.2.1-1`
- Upstream source file `dm/gfx/vk_android/vka_pso.c`: blob `c6e0a8d83508978f28d7a54d17b821e4de57ffe0`

## Concrete source evidence

### Community behavior

In the community source, `pf_learn_draw()` at approximately lines 2218-2225:

1. Rejects draws with `k->fs_variant >= VKA_FS_RETYPE` or `k->gs_fx`.
2. Iterates over five texture slots and returns immediately if any `k->tex_u[i]` or `k->tex_s[i]` is nonzero.
3. Otherwise builds a 64-byte `prec` record and queues it through `pf_push()`.

The community record has only `prec` fields; it has no texture-use or texture-stage masks. The corresponding `prog_parts(const prec *)` restores shader keys and other state but cannot restore those texture masks.

### Upstream behavior

Upstream adds:

- `lrec = { prec p; uint64_t tex_u[5], tex_s[5]; }`, statically asserted to 144 bytes.
- `lrec_hash()`, which incorporates texture masks when any are nonzero.
- `prog_parts(const lrec *)`, which restores both masks to `vka_gkey`.
- `pf_learn_draw()`, which copies `k->tex_u` and `k->tex_s` into the learned record instead of rejecting every draw that has texture metadata.

Thus, for a draw whose texture masks are nonzero but which is otherwise eligible for learning, the community path records nothing; upstream preserves the texture state and can prepare the matching shader parts on a later start.

## Impact boundary

This is a verified loss of PSO learning/preparation coverage for that class of draw. The source evidence does **not** establish a rendering correctness failure, crash, or guaranteed visible stutter. The safe claim is limited to the learned/prepared shader-parts path.

The existing PNTPGRP3 format containment does not fix this behavior. It only prevents a v3 profile file from being packaged into a native reader that understands legacy 64-byte records.

## Required root fix

Do not remove the community early-return alone. That would create records that cannot represent or restore the texture state.

The coherent fix is the coordinated `prec` to `lrec` migration:

1. Add the 144-byte record and strict PNTPGRP3/legacy parser.
2. Migrate profile programs, learned sidecar, hashes, deduplication, queue jobs, preparation worker, and serialization together.
3. Restore texture masks in `prog_parts()` and preserve patch-control-point state.
4. Keep the Gradle validator byte-for-byte consistent with native format discrimination.
5. Adapt the upstream sanitizer-backed harness to the community tree; include texture-mask hash distinction and draw-learn-to-prepare round-trip tests.
6. Run the test on the exact candidate SHA and validate Android build/runtime behavior before proposing adoption.

## Validation status

- Source comparison: verified against the exact blobs above.
- Runtime reproduction: not performed.
- Regression test on the community tree: not yet run.
- Production fix: not implemented.
- PR27: remains Draft and untouched.
