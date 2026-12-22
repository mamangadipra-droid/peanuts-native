# Performance Regression Audit — P0 lock call-graph addendum

**Target inspected:** fork `main` source at audit base `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`.  
**Scope:** static source review only; no runtime contention claim.

## Confirmed nested path

1. `dm/gfx/nvn/hle_nvn.c:936-948`: `ft_flush()` acquires `g_ft_mu`, finds overlapping texture registrations, calls `mtl_tex_cpu_written()` or `mtl_tex_flushed()`, removes the registry entry, then releases `g_ft_mu`.
2. `dm/gfx/vk_android/vka_tex.c:3495-3500`: `mtl_tex_cpu_written()` acquires `g_tmu`.
3. `dm/gfx/vk_android/vka_tex.c:3578-3593`: `mtl_tex_flushed()` acquires `g_tmu`.

**Result: `CONFIRMED_IN_CODE` — `g_ft_mu -> g_tmu` is nested.**

## Heap work while both locks are held

- `mtl_tex_cpu_written()` can call `rw_fallback_whole_locked()` for an existing image.
- `mtl_tex_flushed()`, when the texture is eligible to follow guest storage, calls `rw_fallback_whole_locked()`.
- `rw_fallback_whole_locked()` calls `redo_add_locked()`; if the redo queue is full, `redo_add_locked()` calls `realloc(g_redo, ...)` while `g_tmu` is held. Since the caller remains inside `ft_flush()`, `g_ft_mu` is also held.
- `rw_cancel_locked()` can free pending region-write buffers and release image references while `g_tmu` is held.

**Result: `CONFIRMED_IN_CODE` — on the above branch, heap allocation/free and image bookkeeping can occur in the nested critical section.** No callback into a driver or user callback was identified in these inspected helpers; a full indirect-call audit remains open.

## Explicit non-nesting examples

- `nvn_ft_poll()` releases `g_ft_mu` before calling `mtl_tex_gpu_owned()` and `mtl_tex_cpu_written()`; the source comment explicitly says the ownership check takes the replay serial-table lock.
- `vka_tex_mirror_mip()` calls `nvn_ft_tracked()` before taking `g_tmu`; its source comment explicitly says to take the flush registry lock before, not under, the image-table lock.

**Result: `RULED_OUT` only for these two inspected paths:** they do not acquire `g_ft_mu` while holding `g_tmu`. This is not a global proof that no reverse nested path exists.

## Runtime status

**`UNCONFIRMED`** Whether this nested lock causes meaningful contention or frame-time regression. The #536 artifact has no `DM_NVN_TSV`, lock-wait timing, `g_ft` / `ft_flush` / `vka_tex_follow` / `nvn_ft_stats` telemetry, or `pr39-a0-nvn.tsv`. No wait duration, frequency, or FPS effect can be inferred.

## Next static check

Complete an exhaustive source call graph for every `g_tmu` critical section that may reach `nvn_ft_*`, every `g_ft_mu` caller and all indirect helper calls. Then compare the same paths at the exact pinned v0.1.1 and v0.2.2.1-dev (#536) SHAs.


## Superseding completion note (2026-12-22)

The bounded reverse-order call-site review is now recorded in `performance-regression-p0-reverse-lock-audit.md`. The earlier “Next static check” above is superseded: direct Android bridge call sites were enumerated, and no direct `g_tmu -> nvn_ft_*` acquisition was found in the reviewed Android texture implementation. Global absence remains `UNCONFIRMED` because arbitrary indirect callbacks and uninspected external-library paths are not formally proven absent. Runtime contention remains `UNCONFIRMED`.
