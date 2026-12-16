# v0.2.2.1 Migration Risk Register: Kits, Profiles, Catalog, and Comparison Limits

Date: 2026-12-17

## Reference points

- Upstream target: `igawa6/peanuts-native:v0.2.2.1-1`, commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.
- PR #27: `integration/community-0.2.0`, head `a203797e5da2e0611588de49f4009a1671c871a0`; open, Draft, not merged.
- Merge base: `663e598b3c9381410eae6ba66be1afe7dbf587ce`.
- Upstream comparison: 1,103 commits ahead of PR27; PR27 contains 294 commits not in upstream; histories are diverged.
- PR27 itself changes 122 files (complete paginated PR filename listing retrieved).

## Important comparison limitation

The GitHub compare endpoint returned exactly 300 file records for merge-base-to-upstream, and those records were concentrated in the alphabetically earlier Android paths. It did not provide a complete source-tree inventory. This is not evidence that only Android files changed. A local full Git clone/tree comparison is still required before claiming a complete upstream migration inventory or planning bulk integration.

The 300 returned records include 275 Android paths, 16 CI/community paths, and 9 root-level paths. Because of the cap, this breakdown is only a partial sample, not the whole upstream delta.

## Confirmed high-risk migration areas

### 1. Build-kit and signed index contract — critical

At merge base, `android/app/src/main/java/dev/peanuts/build/Kits.java` is 858 lines (blob `376782e6659f0b7a62bcde809ffdb8ff5ac41972`). At upstream v0.2.2.1 it is 1,529 lines (blob `ad504c91457e48b37b550e3470d56a7c01dcca95`).

Upstream adds/extends behavior including:
- app-version-specific kit release line/tag selection;
- manifest rows with kit version, file, size, SHA-256, build digest, play digest, and minimum app version;
- signed fetched game-index overlays and controlled data-only game additions;
- explicit rules that unsigned index rows cannot introduce code-bearing profile columns or option patch code;
- kit history/known-issue metadata and version compatibility;
- remote kit selection and pinned kit behavior across builds;
- fallback and status reporting for unavailable newer kits.

The local base implementation has SHA-256 checked kits, pinned build kits, fetched manifests and cache behavior, but it predates several of these newer app-version/index semantics. This is a behavioral migration, not a safe file copy or line-count reconciliation.

**Gate:** port upstream semantics with tests. Preserve signature validation and the rule that executable/code-bearing profile behavior cannot be introduced by an unsigned kit/index. No default unsigned trust.

### 2. Generic profile runtime — high

Upstream `GenericProfile.java` (208 lines, blob `323ca1c1d93878201b14f523b5f0ebb735a74087`) constructs per-title environment files for profile, seed, pairs, programs, and recorded program manifest. It distinguishes:
- profile data shipped in APK assets;
- data supplied by a remote build kit;
- profile files kept inside an already-built pack;
- modded pack overrides;
- cached/generated files tied to installed APK identity.

It also handles profiles for games added by a signed data-only index/kit. This logic is coupled to `Kits`, `ProfilePairs`, the pack's retained kit, and native host environment variables. It must be validated end-to-end with a remote kit and a bundled-kit path.

### 3. Recorded pipeline manifest — high

Upstream adds `ProfileManifest.java` (112 lines, blob `62dfd7cd250ea6c5e8347233eda7a3dacf6f9103`). It reads the `pso_manifest.tsv` records from profile tools data and emits deduplicated 64-byte program records for the native host's preparing/pipeline path. This feeds `DM_PROFILE_MANIFEST`.

**Gate:** validate generated manifest bytes against source rows and test empty/malformed/duplicate/unsupported-stage cases; verify the native consumer contract before enabling it.

### 4. Game catalogue — high

Upstream `peanuts/games.json` is 4,587 lines, declares `app_version: 0.2.2.1`, and is generated from `peanuts/release-titles.txt`, `dm/games/<Title ID>/game.tsv`, and `peanuts/games.tsv`. Do not edit the generated JSON by hand.

The local PR27 catalogue and Persona 5 Strikers assets must be reconciled by stable 16-character Title ID. Preserve local Persona 5 Strikers evidence and assets unless a source-level comparison proves a safe replacement. L.A. Noire remains experimental and must not silently become a release claim.

**Gate:** regenerate using the upstream generator after reconciling source TSV/title inputs; run profile/catalogue validators and inspect the exact Title ID delta.

### 5. CI / tests — high

The compare sample shows new/expanded Android JVM tests for kits, profile manifests, saves, controllers, touch input, online/account features, and other runtime areas. Some upstream workflow files are also changed or removed in the sampled range. Since compare results are capped, workflow migration must be inspected from full source trees, not inferred from this sample.

**Gate:** preserve local CI protections while adopting relevant upstream test coverage. Do not delete workflows merely because upstream removed or reorganized them. Explain each workflow difference and retain required security/release gates.

## Suggested implementation order

1. Obtain a full local clone with both histories and all tags; record exact refs and clean worktree state.
2. Generate full path inventories for merge-base, PR27 head, and upstream target; classify every path and identify rename/delete/add cases.
3. Build a behavior matrix for `Kits`, `GenericProfile`, `ProfileManifest`, `ProfilePairs`, `Profile`, `BuildService`, native profile env readers, and kit tooling.
4. Port the kit/index contract and its JVM tests as a coherent slice; no UI changes in this slice.
5. Port profile manifest generation/consumption and add deterministic contract tests.
6. Reconcile game catalogue source files by Title ID, preserve verified local profiles, and regenerate generated catalogue artifacts.
7. Reconcile CI only after the source/test migration plan is explicit.
8. Run exact-SHA tests and release build checks before any PR27 head update or promotion.

## Safety and scope

- PR #27 remains Draft and unmerged.
- No changes to `main` or PR #20.
- No production code was changed in this audit.
- No force-push, wholesale merge, or bulk cherry-pick is authorized by this report.
- Do not relax signing, kit signature, profile-code trust, CI, or private-seed gates.
- Do not report tests/builds passing without fresh evidence for the exact candidate SHA.

## Conclusion

The largest confirmed compatibility risk is the build-kit/profile trust and data contract, not the custom Home visuals. The upstream target has materially expanded `Kits` and introduced a recorded pipeline manifest path. Those changes affect build reproducibility, trust boundaries, and native runtime preparation. They should be integrated and tested before custom UI work proceeds beyond its isolated audit branch.
