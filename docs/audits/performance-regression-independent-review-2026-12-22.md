# PR #41 independent audit correction — scope, refs and metrics

**Audit date:** 2026-12-22  
**Final metadata reconciliation:** current PR snapshot below is the post-reconciliation state.  
**PR state:** Open / Draft / not merged  
**Current PR snapshot:** 16 commits, 4 changed files, +247 / -0 lines.  
**Earlier audit snapshot at `d0f061af4eb7660e8c82b6fbffae9c35e1de822d`:** 5 commits, 4 changed files, +232 / -0 lines. The earlier numbers are historical, not current.

## P1 — corrected comparison endpoints

The intended baseline is **v0.1.11**, not v0.1.1.

- Upstream release metadata identifies `v0.1.11-1` at `663e598b3c9381410eae6ba66be1afe7dbf587ce`.
- Upstream release metadata identifies `v0.2.2.1-1` at `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`; this is not the requested `v0.2.2.1-dev` endpoint.
- These upstream refs are not proven to exist as fork-local refs/commits. The exact fork-local `v0.2.2.1-dev` SHA is not established.

**P1: `BLOCKED / UNCONFIRMED_REF`.** Do not force a diff or substitute the upstream release tag for the requested dev endpoint. No historical source diff is claimed.

## #536 identity — keep artifact and issue distinct

For this audit, **#536 means the CI artifact/work item**, identified by APK SHA-256:

`d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`

This is distinct from upstream issue `igawa6/peanuts-native#536`, titled “Save state”. Never use the issue as the artifact identifier or conflate their evidence.

## P0 — bounded reverse-lock result and remaining risk

- **`CONFIRMED_IN_CODE`:** Android `ft_flush()` holds `g_ft_mu` while calling texture hooks that acquire `g_tmu`.
- **`RULED_OUT`, bounded only to the reviewed direct Android bridge call sites:** no direct `g_tmu -> nvn_ft_*` reverse acquisition was found in the inspected Android texture implementation.
- **`UNCONFIRMED`:** indirect callbacks, cross-translation-unit callback paths not directly enumerated, platform-specific paths, and global absence of reverse acquisition.
- **`UNCONFIRMED`:** runtime contention, lock wait/hold duration, latency/jitter magnitude, and FPS/frame-time impact.

The forward nested path remains a credible latency/jitter candidate: `g_ft_mu -> g_tmu` can reach `rw_fallback_whole_locked() -> redo_add_locked()`; redo-queue growth can execute `realloc(g_redo)` while both locks are held, and `rw_cancel_locked()` can free pending region-write buffers and unreference images while `g_tmu` is held. These code paths are confirmed; their runtime cost is not. They remain candidates until measurement disproves material impact.

## Evidence and metric scope

| Metric | Current verified value |
|---|---:|
| PR #41 commits | 16 |
| PR #41 changed files | 4 |
| PR #41 additions / deletions | +247 / -0 |
| P5S shader build count | 23,092 |
| P5S build duration | 480 s (8 min) |
| CI artifact APK SHA-256 | `d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031` |

The 480 seconds is the P5S shader build duration, not total CI workflow duration. P5S smoke test reached gameplay at approximately 30 FPS with no crash/freeze reported; this is not a controlled frame-time benchmark. No FPS series, lock-wait measurements, cache-hit metrics, or `DM_NVN_TSV` telemetry were generated.

## Telemetry contract — specification only, no production-code change

The initial instrumentation contract is **one aggregate record per rendered frame**, with no per-call logging:

- `ft_flush_count_frame`: number of `ft_flush()` invocations during the frame.
- `ft_flush_total_ns_frame`: sum of measured `ft_flush()` wall-clock durations during the frame.
- `ft_flush_max_ns_frame`: maximum single `ft_flush()` duration during the frame.
- `ft_candidates_frame`: total candidate registrations examined.
- `ft_textures_marked_frame`: total textures marked/processed by the flush pass.
- `ft_fallback_count_frame`: total `rw_fallback_whole_locked()` invocations attributable to this path.
- `ft_redo_growth_frame`: number of redo-queue growth events / `realloc(g_redo)` attempts attributable to this path.

Counters reset at frame boundary after the aggregate is emitted; use monotonic timing and bounded, low-overhead aggregation. Define behavior for frames with zero calls as zero count/total/max. This contract measures path frequency and duration plus fallback/heap-growth incidence. It does **not** directly measure mutex wait time and cannot alone prove FPS causality. Add lock wait/hold timing only if these aggregates justify it.

**No production code changed.** This is a documentation contract only; implementation requires separate authorization.

## Tree/path verification

At current head `01d3e819c47c426dbaa0748adaa7ee6028af7da6`, the recursive Git tree confirms that `docs/audits/performance-regression-v0.1.1-vs-0.2.2.1-dev.md` exists at that exact path. It is not missing and has no alternate path. Git Trees and Git Blob retrieval succeeded; the earlier 404 is specific to the Contents API read route.

## Repository guardrails

- `main` (including the PR #39 merge base), PR #20 and PR #27 remain READ-ONLY.
- PR #41 remains Open / Draft and must not be merged without runtime evidence and separate user direction.
- No production-code edits, builds, or merges are authorized by this correction.
