# PR #41 — P0 reverse-lock audit completion

**Reviewed source snapshot:** fork `main`, commit `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`.  
**Correction target head:** `d0f061af4eb7660e8c82b6fbffae9c35e1de822d`.  
**Method:** static call-site and lock-order review; no runtime instrumentation or production-code change.

## Lock owner and API boundary

- `g_ft_mu` is private to `hle_nvn.c`; acquisitions in that translation unit are in `ft_add`, `ft_del`, `nvn_ft_written`, `nvn_ft_tracked`, `nvn_ft_poll`, `ft_flush`, and `nvn_ft_stats`.
- Android image-table mutex `g_tmu` is private to `vka_tex.c`.
- The cross-TU bridge includes `nvn_ft_tracked`, `nvn_ft_stats`, `mtl_tex_cpu_written`, `mtl_tex_flushed`, and `mtl_tex_gpu_owned`.

## Reviewed direct Android bridge call sites

1. `vka_tex_mirror_mip()` calls `nvn_ft_tracked()` before acquiring `g_tmu`.
2. `vka_tex_follow_line()` calls `nvn_ft_stats()` before acquiring `g_tmu`.
3. `mtl_tex_gpu_owned()` holds `g_tmu` only for serial-map inspection; no flush-registry API is called there.
4. `mtl_tex_cpu_written()` acquires `g_tmu` and calls image-table / texture-follow helpers; no direct `nvn_ft_*` call was found in the inspected critical section or direct helper chain.
5. `mtl_tex_flushed()` acquires `g_tmu` and can reach `rw_fallback_whole_locked()`; no direct `nvn_ft_*` call was found in the inspected critical section or direct helper chain.
6. `nvn_ft_poll()` releases `g_ft_mu` before calls into `mtl_tex_gpu_owned()` / `mtl_tex_cpu_written()`.
7. `nvn_ft_written()` releases `g_ft_mu` before calling `mtl_tex_cpu_written()`.

## Result and confidence boundary

- **`CONFIRMED_IN_CODE`:** Android forward nested order `g_ft_mu -> g_tmu` remains present in `ft_flush()`.
- **`CONFIRMED_IN_CODE`:** the forward path can reach `rw_fallback_whole_locked() -> redo_add_locked()`; a full redo queue can cause `realloc(g_redo, ...)` under both locks. `rw_cancel_locked()` can free pending region-write buffers and unreference images under `g_tmu`.
- **`RULED_OUT` within the reviewed direct Android call-site scope only:** no direct `g_tmu -> nvn_ft_*` reverse acquisition was found.
- **`UNCONFIRMED` globally:** indirect callbacks, unreviewed cross-translation-unit call paths, platform-specific compilation paths and external-library callbacks are not proven absent.
- **`UNCONFIRMED` at runtime:** contention, lock wait/hold duration, frequency, latency/jitter and FPS/frame-time impact have not been measured.

The confirmed forward nested path plus possible `realloc(g_redo)` and `rw_cancel_locked()` work remain plausible latency/jitter candidates until measurements rule out material impact. This is not a claim that a regression has been caused by these paths.

## Per-frame telemetry contract — design only

Emit one low-overhead aggregate per frame, without per-call logging:

- `ft_flush_count_frame`: invocation count.
- `ft_flush_total_ns_frame`: sum of `ft_flush()` durations.
- `ft_flush_max_ns_frame`: maximum single invocation duration.
- `ft_candidates_frame`: candidate registrations examined.
- `ft_textures_marked_frame`: textures marked/processed.
- `ft_fallback_count_frame`: `rw_fallback_whole_locked()` invocations attributable to this path.
- `ft_redo_growth_frame`: redo-queue growth / `realloc(g_redo)` events attributable to this path.

Use monotonic timing, reset counters at frame boundary after emitting the aggregate, and define zero-call frames as zero count/total/max. These aggregates do not directly measure mutex wait or establish FPS causality. No implementation is authorized here.

## #536 artifact identity

In this audit, #536 denotes the CI artifact/work item, identified by APK SHA-256 `d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`. It is distinct from upstream issue `igawa6/peanuts-native#536` (“Save state”); the issue is not the CI artifact.

## PR metadata and guardrails

At target head `d0f061af4eb7660e8c82b6fbffae9c35e1de822d`, PR #41 had 5 commits, 4 changed files, +232 / -0 lines. PR #41 remains Open / Draft and must not be merged without runtime evidence and separate user direction. `main`, PR #20 and PR #27 remain READ-ONLY.
