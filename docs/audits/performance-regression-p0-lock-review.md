# Performance Regression Audit — P0 lock call-graph addendum

**Target inspected:** fork `main` at `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`.  
**Scope:** static source review only. No runtime contention or FPS claim.

## Confirmed nested path

1. `dm/gfx/nvn/hle_nvn.c:936-948`: `ft_flush()` acquires `g_ft_mu`, walks registered-texture candidates and calls `mtl_tex_cpu_written()` or `mtl_tex_flushed()` before releasing `g_ft_mu`.
2. `dm/gfx/vk_android/vka_tex.c:3495-3500`: `mtl_tex_cpu_written()` acquires `g_tmu`.
3. `dm/gfx/vk_android/vka_tex.c:3578-3593`: `mtl_tex_flushed()` acquires `g_tmu`.

**Result: `CONFIRMED_IN_CODE` — nested order `g_ft_mu -> g_tmu`.**

## Heap work and cancellation under the nested critical section

- The Android texture hooks can reach `rw_fallback_whole_locked() -> redo_add_locked()`.
- If the redo queue is full, `redo_add_locked()` calls `realloc(g_redo, ...)` while `g_tmu` is held and the caller remains inside `ft_flush()` holding `g_ft_mu`.
- `rw_cancel_locked()` can free pending region-write buffers and release image references while `g_tmu` is held.

**Result: `CONFIRMED_IN_CODE` — allocation/free and image bookkeeping are reachable in the nested critical section.** This remains a plausible latency/jitter candidate until runtime measurement rules out material cost. No measured duration or user-visible impact is asserted.

## Bounded reverse-order result

- `nvn_ft_poll()` releases `g_ft_mu` before calling `mtl_tex_gpu_owned()` / `mtl_tex_cpu_written()`.
- `vka_tex_mirror_mip()` calls `nvn_ft_tracked()` before acquiring `g_tmu`.
- The bounded review also checked `vka_tex_follow_line()`, `mtl_tex_gpu_owned()`, `mtl_tex_cpu_written()`, `mtl_tex_flushed()`, and `nvn_ft_written()`.

**`RULED_OUT` only for the direct Android reverse-order call sites inspected:** no direct `g_tmu -> nvn_ft_*` acquisition was found within that bounded scope.

**`UNCONFIRMED` globally:** indirect callbacks, cross-translation-unit callback paths, platform-specific paths, and uninspected external-library callbacks are not proven absent. No whole-program deadlock-free claim is made.

## Runtime status

**`UNCONFIRMED`:** lock wait/hold duration, contention frequency, latency/jitter magnitude, and frame-time/FPS impact. The #536 CI artifact (APK SHA-256 `d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`) is not upstream issue `igawa6/peanuts-native#536` (“Save state”). It contains no `DM_NVN_TSV`, lock-wait timing, or relevant `ft_flush` telemetry.

## Telemetry contract

See the complete per-frame aggregation contract in `performance-regression-independent-review-2026-12-22.md`: `ft_flush` count/total/max duration, candidates examined, textures marked, fallback invocations, and redo-queue growth events. This is specification only; no production code was changed. It does not measure mutex wait directly or prove FPS causality.

## PR metadata and guardrails

Current PR #41 head: `01d3e819c47c426dbaa0748adaa7ee6028af7da6`; 9 commits, 4 changed files, +248 / -0 lines. PR #41 remains Open / Draft / not merged; do not merge without runtime evidence and separate user direction. `main`, PR #20 and PR #27 remain READ-ONLY.
