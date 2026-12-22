# Performance Regression Audit — v0.1.1 vs v0.2.2.1-dev (#536)

**Status:** Initial static audit; investigation remains open.  
**Audit branch base:** `main` at `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e` (2026-12-22; merge commit for PR #39).  
**Scope:** Read-only code inspection and evidence ledger. No production-code changes, no runtime performance claim.

## Evidence labels

- `CONFIRMED_IN_CODE`: directly supported by inspected source or commit diff.
- `CONFIRMED_RUNTIME`: reproduced/measured on a device with attributable logs or benchmark data.
- `UNCONFIRMED`: plausible or reported, but not established by the evidence currently available.
- `RULED_OUT`: specifically checked and excluded within a stated scope.

## P0 — Lock contention and lock ordering

### Current finding

- **`CONFIRMED_IN_CODE` — nested order `g_ft_mu -> g_tmu` exists.** In `dm/gfx/nvn/hle_nvn.c`, `ft_flush()` acquires `g_ft_mu`, walks the indexed registered-texture candidates, and calls either `mtl_tex_cpu_written()` or `mtl_tex_flushed()` before releasing `g_ft_mu`.
- **`CONFIRMED_IN_CODE` — both callees acquire `g_tmu`.** In Android `dm/gfx/vk_android/vka_tex.c`, `mtl_tex_cpu_written()` and `mtl_tex_flushed()` each acquire and release `g_tmu`. Therefore this is an actual nested lock path, not an inference from declaration order.
- **`CONFIRMED_IN_CODE` — a nearby path explicitly avoids the reverse nesting.** The mip-storage mirror path calls `nvn_ft_tracked()` before taking `g_tmu`; its source comment says to take the flush-registry lock before, not under, the image-table lock because `ft_flush()` calls into the image-table side while holding the registry lock.
- **`UNCONFIRMED` — runtime contention or frame-time impact.** Source establishes the nested acquisition but does not establish how often both locks are contended, wait duration, owner thread, or whether it explains the reported slowdown.
- **`UNCONFIRMED` — global absence of reverse `g_tmu -> g_ft_mu`.** The inspected call path avoids that order, but this audit has not yet exhaustively enumerated every caller and all indirect calls in the complete target revision. No deadlock conclusion is made.

### Critical-section characteristics to quantify

- `ft_flush()` performs an index query and candidate walk while holding `g_ft_mu`; matching entries call into the image-table path while the registry lock remains held.
- The callee then takes `g_tmu` and performs serial-map / texture-follow decisions. Exact worst-case duration, allocation behavior on every branch, and callback behavior still require a complete call-graph pass.
- No lock-wait telemetry or device trace has been supplied for this audit. Treat P0 runtime severity as **UNCONFIRMED**, despite the code-confirmed nested path.

## P1 — Base/integration diff

**`UNCONFIRMED` — full comparison not yet established.** The intended comparison endpoints are described as v0.1.1 and v0.2.2.1-dev (#536), but the exact immutable base/head commit SHAs for those endpoints have not yet been established from this fork's refs. A fetch attempt for a literal `v0.1.1` ref returned “no commit found”; do not silently substitute a nearby tag or the current upstream release.

Areas to compare once the exact endpoints are pinned:

1. NVN command recording, submit/replay, queue synchronization and texture lifecycle.
2. Android Vulkan image/texture upload, dirty tracking, texture-follow and write-back paths.
3. Shader translation, shader/pipeline cache lookup, creation, persistence and warm-up behavior.
4. Thread scheduling, worker pools, submit/replay handoff, waits and frame pacing.

### Confirmed current-main context (not a substitute for the requested historical diff)

- **`CONFIRMED_IN_CODE`** Current fork `main` is at `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`, a merge of PR #39, “Fix Android texture-follow lifecycle performance regression.”
- **`CONFIRMED_IN_CODE`** The merge diff changes `dm/gfx/nvn/hle_nvn.c` in `nvnTextureInitialize()`: when reinitializing a still-live texture serial, it now calls `ft_del(o->serial)` before `nvn_gl_tex_release()` and `mtl_tex_release()`. The diff itself proves this one-line lifecycle change landed; it does not by itself prove a frame-time improvement.
- **`UNCONFIRMED`** Whether this #39 fix fully resolves the user's TOTK regression or whether it is related to the specific v0.1.1 → v0.2.2.1-dev regression.

## P2 — Driver and shader cache

- **`UNCONFIRMED`** Cold-install versus warm-cache performance delta: no paired, controlled measurements have been attached.
- **`UNCONFIRMED`** Driver pipeline-cache contribution versus application shader-cache contribution: not isolated yet.
- **User observation (not a runtime benchmark):** Obett reports TOTK still drops compared with 0.1.11, while the phone remains cool. Preserve this as a qualitative symptom only; it does not identify the cause or establish a thermal conclusion.

### Required controlled comparison

Record separate runs for:
- Clean install / clean app shader cache / first launch.
- Same install after a defined warm-up sequence.
- Repeated warm runs after process restart.
- Same device, OS, GPU driver build, game build/update, save/location, graphics settings, frame cap and ambient conditions.

For each run capture frame-time distribution (median, p95/p99 and dropped frames), CPU/replay/submit time, GPU time where available, shader/pipeline cache hits/misses and cache size. Keep clean-install and warm-up results separate; do not compare unlike cache states.

## #536 artifact and smoke-test boundary

- **`CONFIRMED_RUNTIME`** Artifact `peanuts-native-universal-apk` SHA-256: `d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`.
- **`CONFIRMED_RUNTIME`** P5S smoke test passed: installed, launched and reached gameplay; approximately 30 FPS; no crash or freeze reported.
- **Scope limitation:** This smoke test does **not** establish frame pacing, a lock-contention fix, or correctness of the production lifecycle under representative sustained workloads.
- **`CONFIRMED_RUNTIME`** P5S build record: 23,092 shaders; 480 seconds (8 minutes).
- **`CONFIRMED_RUNTIME`** The available `build-logs` artifact contains only the P5S log.
- **`UNCONFIRMED`** Stub harness is structural/invariant-only; it is not runtime performance evidence and does not exercise the production lifecycle sufficiently to confirm contention behavior.
- **`UNCONFIRMED`** `DM_NVN_TSV` was not generated in the #536 artifact. Consequently `g_ft`, `ft_flush`, `vka_tex_follow`, `nvn_ft_stats`, and `pr39-a0-nvn.tsv` telemetry were **NOT GENERATED**; no timing or contention values may be inferred from their absence.

## Guardrails

- PR #20 and PR #27 remain READ-ONLY.
- This audit branch is based on `main`; do not modify production code during the initial audit.
- Do not merge this audit PR until at least one finding is independently verified and the user gives the next instruction.
- No claim that the regression is fixed, explained, or ruled out is made in this initial report.

## Next audit work

1. Pin immutable SHAs for the exact v0.1.1 and v0.2.2.1-dev (#536) source endpoints; do not substitute tags.
2. Complete the P0 call graph: every `g_ft_mu` acquisition, every nested `g_tmu` acquisition, reverse-order candidates, critical-section allocation/callback paths and all release points.
3. Produce a path-filtered diff for NVN, Android Vulkan, texture upload, shader/pipeline cache and scheduling.
4. Design the clean-install / warm-cache device comparison and obtain telemetry before assigning runtime causality.
