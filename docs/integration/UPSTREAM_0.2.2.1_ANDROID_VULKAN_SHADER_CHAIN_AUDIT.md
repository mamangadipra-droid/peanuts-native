# Upstream 0.2.2.1 Android Vulkan shader-chain audit

Status: read-only comparison; no shader code or generated version header changed by this audit.

## Compared checkpoints

- Community PR #27 head: `a203797e5da2e0611588de49f4009a1671c871a0`.
- Upstream `main` observed at: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.
- Upstream `peanuts/VERSION`: `0.2.2.1`.
- Community `peanuts/VERSION` at PR head: `0.2.0`.

## Verified generated version-header difference

The Android Vulkan generated header `dm/gfx/nvn/dmsh_chain_vk.h` differs:

| Field | PR #27 | Upstream main |
|---|---|---|
| `DMSH_VK_CHAIN` | `dce7356a36de` | `cbe3ef255d8a` |
| `DMSH_VK_ABI` | `288a138fa7d1` | `288a138fa7d1` |

The Apple/front-half generated header `dm/gfx/nvn/dmsh_chain.h` also differs:

| Field | PR #27 | Upstream main |
|---|---|---|
| `DMSH_CHAIN` | `a66e265f96d7` | `077302b21a05` |

The corresponding `dm/gfx/tools/vk_android_build.py` files have different Git blob identities:
- PR #27: `df5434aba97a15bce25d742613fc2b72d7b0e72c`
- Upstream: `53fed50182a7ba409e2210803a626040109e080a`

This proves the generated chain IDs and source snapshots differ. It does **not**, by itself, prove either branch has a stale header or that its build is broken. Each generated header must be regenerated/verified against its own complete tool inputs and versioning rules.

## Important upstream regression history

Upstream commit `c9a57f1a841cdb6f488b9bd0206d17531828bcfa` records that upstream 0.2.2 had stopped builds at “Making shaders for this phone” because the Vulkan tool digest moved to `06dc4c47d796` while the app header still expected `cbe3ef255d8a`. The upstream fix reverted the relevant tool change for the 0.2.2 line so the produced library version matched the version expected by the app and existing phone libraries/deltas.

This is a documented upstream build-stopping incident. It makes shader tool/header parity a mandatory integration gate for PR #27, not a cosmetic generated-file update.

## Selection decision

**Adopt the upstream lesson and validation discipline; do not copy the header or tool file in isolation.**

Before any shader-chain change is accepted into PR #27:

1. Compare the complete input set covered by the chain digest: `DMSH_CHAIN`, `vk_android_build.py`, `vk_android_spv.py`, `vk_android_delta.py`, `dmsh_abi_vk.h`, and native post-passes including `vk_android_spvn.py` and `vk_android_spv_native/spvn.c`.
2. Run the repository's own `vk_android_build.py --digest`, `--version`, and `--header` commands in a supported build environment; verify the generated header is reproducible from the exact candidate tree.
3. Verify the app-embedded `DMSH_VK_CHAIN` equals the library version produced by the same candidate tools, or is covered by an explicitly validated same-version mapping.
4. Run relevant shader translator/unit tests and validate representative generated libraries with the tool's `--check` path and `spirv-val`.
5. Build the Android APK from the exact candidate SHA and test shader-library creation/update on a device with known library state, including an existing library and a clean build.
6. Preserve community-specific Vulkan fixes unless an upstream change is shown to supersede them with equivalent or better tested behavior. In particular, audit `type2_sampler`, `type2_texture`, `ubo_tex_c2_sampler`, and their tests/docs by behavior—not merely by matching file hashes.

## Current limitations / no-go

- No local execution of the shader tools, `spirv-val`, Android build, or device test was performed in this read-only audit.
- No claim is made that PR #27's shader chain is currently broken or currently correct.
- Do not cherry-pick upstream's revert commit or copy `dmsh_chain_vk.h` alone.
- Do not alter `DMSH_CHAIN` / `DMSH_VK_CHAIN` manually to make versions appear equal.
- The mismatch is a required investigation item before integrating upstream shader changes; it is not authorization for an unvalidated fix.

## Evidence references

- Upstream incident/fix: https://github.com/igawa6/peanuts-native/commit/c9a57f1a841cdb6f488b9bd0206d17531828bcfa
- Upstream 0.2.2.1 checkpoint: https://github.com/igawa6/peanuts-native/commit/b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2
- PR #27: https://github.com/mamangadipra-droid/peanuts-native/pull/27
