# PR #41 — P0 reverse-lock audit completion

**Reviewed source snapshot:** fork `main`, commit `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`.  
**Files reviewed:** `dm/gfx/nvn/hle_nvn.c`, `dm/gfx/vk_android/vka_tex.c`, `dm/gfx/nvn/nvn_mtl.h`, `dm/gfx/nvn/nvn_tex.c`, `dm/gfx/nvn/nvn_tex.h`, `dm/gfx/vk_android/vka.h`, and the Android texture-follow/helper headers listed below.  
**Method:** static call-site and lock-order review; no runtime instrumentation or code change.

## Lock owner and API boundary

- `g_ft_mu` is private to `hle_nvn.c`; all lock acquisitions for it in that translation unit are in `ft_add`, `ft_del`, `nvn_ft_written`, `nvn_ft_tracked`, `nvn_ft_poll`, `ft_flush`, and `nvn_ft_stats`.
- The Android image-table mutex `g_tmu` is private to `vka_tex.c`.
- The cross-translation-unit bridge from the flush registry to the Android image table is through `nvn_ft_tracked`, `nvn_ft_stats`, `mtl_tex_cpu_written`, `mtl_tex_flushed`, and `mtl_tex_gpu_owned`.

## Every relevant bridge call site found in Android texture source

1. `vka_tex_mirror_mip()` calls `nvn_ft_tracked()` at line 3555 **before** `pthread_mutex_lock(&g_tmu)` at line 3556. This is explicitly documented in source as “Take the flush registry lock before, not under, the image table lock.”
2. `vka_tex_follow_line()` calls `nvn_ft_stats()` at line 3454 **before** it acquires `g_tmu` at line 3455.
3. `mtl_tex_gpu_owned()` at lines 3441–3442 acquires `g_tmu` only to inspect the serial map; it does not call a flush-registry API.
4. `mtl_tex_cpu_written()` at lines 3494–3499 acquires `g_tmu` and calls image-table / texture-follow helpers. No `nvn_ft_*` call occurs inside this critical section or in the direct helper chain inspected.
5. `mtl_tex_flushed()` at lines 3578–3595 acquires `g_tmu` and calls image-table / texture-follow helpers, including `rw_fallback_whole_locked()`; no `nvn_ft_*` call occurs inside this critical section or in its direct helper chain inspected.
6. `nvn_ft_poll()` at lines 914–934 releases `g_ft_mu` at line 932 before calling `mtl_tex_gpu_owned()` / `mtl_tex_cpu_written()` at line 933.
7. `nvn_ft_written()` at lines 889–897 releases `g_ft_mu` at line 895 before calling `mtl_tex_cpu_written()` at line 896.

The Android implementation of the weak default `mtl_tex_flushed()` is overridden by the strong Android definition in `vka_tex.c`. The non-Android weak fallback in `hle_nvn.c` calls `mtl_tex_cpu_written()`, but it does not hold `g_ft_mu` at that point.

## Result and confidence boundary

- **`CONFIRMED_IN_CODE`:** forward nested order `g_ft_mu -> g_tmu` remains present in Android `ft_flush()` (lines 936–948), through `mtl_tex_cpu_written()` / `mtl_tex_flushed()`.
- **`CONFIRMED_IN_CODE`:** that forward path can reach `rw_fallback_whole_locked() -> redo_add_locked()`; when the redo queue is full, `realloc(g_redo, ...)` occurs under `g_tmu` while the caller still holds `g_ft_mu`. `rw_cancel_locked()` can free region-write buffers and unreference images under `g_tmu`.
- **`RULED_OUT` within the reviewed direct Android bridge call sites:** no direct `g_tmu -> nvn_ft_*` reverse acquisition was found. The two direct calls into the flush registry are both made before taking `g_tmu`; callbacks from the flush-registry side into image-table functions occur only after the registry mutex is released in `nvn_ft_poll()` / `nvn_ft_written()`.
- **`UNCONFIRMED` globally:** this is not a formal whole-program proof over every possible indirect function pointer, future callback, platform-specific compilation path, or uninspected external library callback. No global deadlock-free claim is made.
- **`UNCONFIRMED` runtime:** no lock wait/hold timing, frequency, thread ownership, or frame-time attribution is available. Static lock nesting alone does not establish a user-visible regression.

## Telemetry recommendation (unchanged; no code written)

The first and only initial instrumentation should be low-overhead per-frame aggregate **`ft_flush` call count + total/max duration**, with counters for candidate registrations visited, textures marked, fallback invocations, and redo-queue growth events. This gives an attributable measure of the already-confirmed path. It does not measure mutex wait time directly and cannot alone prove FPS causality. Add explicit lock wait/hold timing only if the aggregate shows the path is frequent or long.

## Guardrails

- PR #41 remains Draft.
- PR #20, PR #27, and `main` remain READ-ONLY.
- Documentation-only; no production-code edits, no build, no push to main, no merge.
