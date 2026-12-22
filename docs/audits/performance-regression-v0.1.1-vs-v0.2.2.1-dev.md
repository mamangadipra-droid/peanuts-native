# Performance Regression Audit — v0.1.11 vs v0.2.2.1-dev (#536 CI artifact)

**Audit branch:** `audit/perf-v0.1.1-vs-0.2.2.1-dev`  
**Current PR #41 head:** `01d3e819c47c426dbaa0748adaa7ee6028af7da6`  
**PR status:** Open / Draft / not merged  
**PR metadata at current head:** 9 commits, 4 changed files, +248 / -0 lines. These are PR-level totals, not build or artifact metrics.  
**Audit base:** `main` at `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e` (merge base after PR #39).

## File-path verification

The exact path `docs/audits/performance-regression-v0.1.1-vs-v0.2.2.1-dev.md` **exists in the recursive Git tree** at current head `01d3e819c47c426dbaa0748adaa7ee6028af7da6`. The tree is `6fc291791687bdd2219b0ccd50562b5bf84f014e`; the file is a blob with SHA `2d4b8b2ddb3b8759bd283f89316c3636b3fe6157`. Recursive tree response was not truncated (7,976 entries). Thus this is **not missing / not-in-branch** and there is no alternate subfolder path. The earlier 404 is isolated to the Contents API read route; Git Trees and Git Blob retrieval succeeded.

## Evidence labels

- `CONFIRMED_IN_CODE`: directly supported by inspected source or commit diff.
- `CONFIRMED_RUNTIME`: reproduced/measured on a device with attributable logs or benchmark data.
- `UNCONFIRMED`: plausible or reported, but not established by available evidence.
- `RULED_OUT`: checked and excluded only within an explicitly stated scope.

## P0 — lock contention and lock ordering

- **`CONFIRMED_IN_CODE`:** Android `ft_flush()` holds `g_ft_mu` while calling texture hooks that acquire `g_tmu`.
- **`CONFIRMED_IN_CODE`:** the forward nested path can reach `rw_fallback_whole_locked() -> redo_add_locked()`; when the redo queue is full, `realloc(g_redo, ...)` can execute while both locks are held. `rw_cancel_locked()` can free pending region-write buffers and unreference images while `g_tmu` is held.
- **`RULED_OUT`, bounded only to reviewed direct Android bridge call sites:** no direct `g_tmu -> nvn_ft_*` reverse acquisition was found in the inspected Android texture implementation.
- **`UNCONFIRMED` globally:** indirect callbacks, cross-translation-unit callback paths not directly enumerated, platform-specific paths and external-library callbacks are not proven absent.
- **`UNCONFIRMED` at runtime:** contention, lock wait/hold duration, latency/jitter magnitude and FPS/frame-time impact have not been measured.

The forward nested path and its possible `realloc(g_redo)` / `rw_cancel_locked()` work remain plausible latency/jitter candidates until measurement rules out material impact. This is not a causal finding.

## P1 — historical comparison

Baseline is **v0.1.11**, not v0.1.1. Upstream release metadata identifies `v0.1.11-1` at `663e598b3c9381410eae6ba66be1afe7dbf587ce`. The upstream `v0.2.2.1-1` ref at `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2` is not the requested `v0.2.2.1-dev` endpoint. Exact fork-local immutable source refs for both requested endpoints are not established.

**P1 status: `BLOCKED / UNCONFIRMED_REF`.** No forced source diff and no substitution of upstream `v0.2.2.1-1` for `v0.2.2.1-dev`.

## P2 — driver and shader cache

- Cold-install versus warm-cache performance delta: **`UNCONFIRMED`**; no paired controlled measurements attached.
- Driver pipeline-cache contribution versus application shader-cache contribution: **`UNCONFIRMED`**; not isolated.
- User-reported TOTK slowdown relative to 0.1.11 while the phone remains cool is qualitative context, not a benchmark and not proof of thermal or lock causality.

A controlled comparison must keep device, OS, GPU driver, game build/update, save/location, graphics settings, frame cap and ambient conditions constant; separately capture clean-install first launch, defined warm-up, and repeated warm runs. Capture frame-time distribution, dropped frames, CPU/replay/submit time, GPU time where available, cache hits/misses and cache size.

## #536 artifact identity and smoke-test boundary

Here **#536 means the CI artifact/work item**, identified by APK SHA-256:

`d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`

This is distinct from upstream issue `igawa6/peanuts-native#536` (“Save state”). The issue is not the CI artifact.

- P5S smoke test installed/launched/reached gameplay at approximately 30 FPS with no crash/freeze reported; this does not establish frame pacing or performance causality.
- P5S build: 23,092 shaders in 480 seconds (8 minutes). This is shader build duration, not total CI duration.
- Available build-logs artifact contains only the P5S log.
- `DM_NVN_TSV` was not generated; no `ft_flush` / lock-wait telemetry or FPS series may be inferred from its absence.
- Stub harness is structural/invariant-only, not runtime performance evidence.

## Per-frame telemetry contract — specification only

Emit one low-overhead aggregate per rendered frame, with no per-call logging:

- `ft_flush_count_frame`: number of `ft_flush()` invocations.
- `ft_flush_total_ns_frame`: sum of measured `ft_flush()` wall-clock durations.
- `ft_flush_max_ns_frame`: maximum single `ft_flush()` duration.
- `ft_candidates_frame`: candidate registrations examined.
- `ft_textures_marked_frame`: textures marked/processed.
- `ft_fallback_count_frame`: `rw_fallback_whole_locked()` invocations attributable to this path.
- `ft_redo_growth_frame`: redo-queue growth / `realloc(g_redo)` events attributable to this path.

Use monotonic timing, reset counters at frame boundary after emitting the aggregate, and define zero-call frames as zero count/total/max. This does not directly measure mutex wait or prove FPS causality. Add lock wait/hold timing only if the first aggregate justifies it.

**No production code changed.** This is documentation-only; implementation requires separate authorization.

## Current PR metadata and guardrails

- Current PR #41: **9 commits, 4 changed files, +248 / -0 lines**.
- PR #41 remains Open / Draft and must not be merged without runtime evidence and separate user direction.
- `main` (including PR #39 merge base), PR #20 and PR #27 remain READ-ONLY.
- No production-code edits, build or merge are authorized by this audit correction.
