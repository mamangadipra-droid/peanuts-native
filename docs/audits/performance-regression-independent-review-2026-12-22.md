# PR #41 independent audit correction — scope, refs and metrics

**Audit date:** 2026-12-22  
**PR state at review:** Draft / Open  
**PR head before this addendum:** `7f56e09ef72e177c585c08060c7d4e9e83fdec50`  
**PR base:** `main` at `8d6e17cdef40c63bc30d33f0d8bb2ac61683ae4e`

## P1 — corrected comparison endpoints

The intended baseline is **v0.1.11**, not v0.1.1, per the user's confirmation and Obett's comparison.

- The public upstream release page identifies the release tag as `v0.1.11-1`, commit prefix `663e598` (full upstream SHA previously resolved as `663e598b3c9381410eae6ba66be1afe7dbf587ce`).
- The public upstream release page identifies `v0.2.2.1-1`, commit prefix `b208b0c` (full upstream SHA previously resolved as `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`). This is a release tag, **not** proof of the requested `v0.2.2.1-dev` endpoint.
- These upstream refs are not proven to exist as refs/commits in the fork's local Git object graph. The exact `v0.2.2.1-dev` ref/SHA is also not established.

**P1 status: `BLOCKED / UNCONFIRMED_REF`.** Do not force a commit diff, substitute `v0.2.2.1-1` for `v0.2.2.1-dev`, or treat upstream release metadata as a fork source snapshot. Limit P1 to verifiable release/build metadata and manifests until both exact source endpoints are available. No path-filtered historical source diff is claimed.

## #536 identity correction

In this audit, **#536 means the CI artifact/work item**, identified by APK SHA-256:

`d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031`

It does **not** refer to upstream issue `igawa6/peanuts-native#536` (“Save state”). The earlier PR comment that conflated these identifiers is superseded by this correction; remove that upstream-issue association from future audit notes.

## P0 — reverse-order lock-path check (static, bounded)

The nested forward order remains **`CONFIRMED_IN_CODE`**: `ft_flush()` holds `g_ft_mu` while calling Android texture hooks that acquire `g_tmu`.

Additional inspection of the Android `dm/gfx/vk_android/vka_tex.c` call sites found:

- `vka_tex_mirror_mip()` calls `nvn_ft_tracked()` **before** acquiring `g_tmu`; its comment explicitly says to take the flush-registry lock before, not under, the image-table lock.
- `vka_tex_follow_line()` calls `nvn_ft_stats()` before acquiring `g_tmu`.
- `nvn_ft_poll()` releases `g_ft_mu` before it calls `mtl_tex_gpu_owned()` / `mtl_tex_cpu_written()`.

**Bounded result: `RULED_OUT` for these inspected reverse-order candidates.** No direct `g_tmu -> nvn_ft_*` call was found in the inspected Android texture translation unit while `g_tmu` is held. This is not a whole-program proof: indirect calls and every cross-translation-unit callback reachable from all `g_tmu` critical sections still need review. Therefore global reverse-order status remains **`UNCONFIRMED`**, not “absent”.

The forward nested path can still reach `rw_fallback_whole_locked() -> redo_add_locked()`; queue growth can call `realloc(g_redo, ...)` under both locks. `rw_cancel_locked()` can free pending write buffers under `g_tmu`. These are **`CONFIRMED_IN_CODE`**. Runtime contention and frame-time impact remain **`UNCONFIRMED`**.

## PR/build metadata synchronization

At this audit snapshot, GitHub reports:

| Metric | Verified value |
|---|---:|
| PR commits | 2 |
| Changed files | 2 |
| Additions | 121 |
| Deletions | 0 |
| P5S shader build count | 23,092 |
| P5S build duration | 480 s (8 min) |
| #536 APK SHA-256 | `d9c3f697ce7876498eacdc89dc8f29531a82453516edae34d4ab58c2e2651031` |

The PR commit/file counts describe the **audit PR**, not the APK build. The shader count and 480-second duration describe the **P5S build**, not the total CI workflow duration. Keep these metric scopes separate. No benchmark FPS series, lock wait-time, or cache-hit metrics are available in this artifact snapshot.

## Telemetry decision — do not edit production code yet

The single most relevant first telemetry is **per-frame `ft_flush` duration and invocation count**, with a small set of counters for:
1. number of candidate registrations examined and number marked;
2. number of `rw_fallback_whole_locked()` invocations;
3. number of redo-queue growth events / `realloc(g_redo)` calls.

Why this first: it directly measures the hot path already confirmed to hold `g_ft_mu` across entry into `g_tmu`, and reveals whether fallback/heap growth is frequent. Keep timing low-overhead (aggregate counters or sampled duration; avoid per-call logging). It does **not** by itself measure lock wait time or prove causality for FPS. Add lock wait/hold timing only if the first capture shows this path is frequent or long.

**No production code changed.** Telemetry design only; implement only after the static review and a separate explicit go-ahead.
