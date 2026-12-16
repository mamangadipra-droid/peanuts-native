# Upstream 0.2.2.1 Kit Index Trust-Boundary Diff

Date: 2026-12-17

## Scope and immutable source identities

This is a source-level comparison only. No production code or test code is changed by this checkpoint.

- Community audit branch: `integration/community-main-custom-ui`
- Community `Kits.java` blob: `cf9099a78a51b229a17b8f2ce307e55cc3e17365` (869 lines)
- Upstream tag: `igawa6/peanuts-native:v0.2.2.1-1`
- Upstream `Kits.java` blob: `ad504c91457e48b37b550e3470d56a7c01dcca95` (1,529 lines)
- PR #27 remains a separate draft integration target; this branch is audit-only.

## What is already present locally

The community implementation already has:
- ECDSA/SHA-256 signature verification in `Kits.signed(...)`.
- A versioned fetched-index format check (`# build kit index`, `format 1`, matching app version).
- Overlay of fetched rows only onto Title IDs already present in the APK table.
- A column-count equality check before replacing an existing APK row.
- Signed build-kit manifest and SHA-256 checked kit download/cache behavior.
- Pinned kit selection and retained kit files for packs.

The local overlay implementation is deliberately restrictive: it preserves the APK's game set and order and cannot add a new Title ID from the fetched index.

## Upstream additions that are not present locally

### 1. Data-only game additions

Upstream changes `overlay` to preserve the existing APK-row replacement behavior, then consider additional index rows not already present in the APK. Each candidate must pass `addProblem(row, width)`:

- The row must have the same column width as the APK's profile table.
- It must contain the expected code-column position.
- The profile-code column must be empty; profiles requiring `patches.py` code are not introduced by a kit.

This is a constrained data-only extension, not unrestricted catalog injection. It is the upstream prerequisite behind `GenericProfile.kitPlay()` for kit-added titles.

### 2. Unsigned index rows are a separate trust tier

Upstream adds an explicit unsigned-kit path, gated by the player's setting and per-file acceptance. Unsigned rows are checked separately by `unsignedRowProblem`:

- Columns that write values into game code (`fpslocker_plan`, `fps_plan_120`, `aspect_plan`, `ue_malloc`, `drs_floor`) must be empty.
- Option rows may not carry option-patch code words.
- Signed index rows may carry these fields; unsigned rows may not.

The upstream source documents the distinction between data tables (including `patches.tsv`) and code-bearing `patches.py` / option patch words. This policy must not be weakened during a port.

### 3. Minimum app version in kit manifests

Upstream manifest parsing understands the optional minimum-app-version column. A kit requiring a newer app is excluded from the active manifest; for an APK-owned title the baked APK row is retained. This prevents an older host from selecting kit data its tools may not understand.

### 4. Broader kit lifecycle and update classification

Upstream extends kit fix classification beyond the community's two states (`play` / `build`) to include code/shader-specific rebuild decisions and a pending-kit state. This is a separate lifecycle feature and should not be pulled in as an incidental part of the index trust-boundary port.

## Relationship to GenericProfile

Upstream `GenericProfile.envLines` calls `kitPlay` only when the APK does not own the title and the pack is not already playing from retained kit files. `kitPlay`:
1. Returns immediately for bundled-kit builds.
2. Checks for the APK-owned profile asset; if present, APK assets remain authoritative.
3. Selects the kit through `Kits.kit`.
4. Extracts only the title's profile, seed, and programs play files.
5. Requires the profile file before returning a usable kit-play result.
6. Installs extracted files atomically into title-specific cache paths.

The community implementation has no equivalent `playFiles` extractor or `kitPlay` path in these source files. Its existing `plays` logic for pack-retained files remains distinct and must be preserved.

## Security and compatibility invariants for a future port

- Preserve ECDSA signature verification and SHA-256 checks.
- Preserve the community's existing signed-kit, pinned-kit, cache, and unsigned restrictions.
- Do not let an unsigned index add code-bearing profile columns or option patch code.
- Do not permit a kit to introduce `patches.py` behavior.
- Require exact index row width and valid app-version compatibility.
- Preserve APK-owned title precedence over downloaded kit play files.
- For a kit-added title, require a usable profile file; seed/program files remain optional.
- Keep catalog ordering deterministic and key all joins by stable 16-character Title ID.
- Do not equate successful index parsing with proof that a title can build or launch.

## Test evidence and gaps

Upstream tag includes:
- `peanuts/tests/test_kits.py` with tests for kit wiring, Gradle checks, consent-before-download, pending fixes, kit-first build ordering, and unsigned-kit wiring.
- `peanuts/tests/test_generic_profile_install.py` with an integrated Java harness for APK-owned and kit-added profile selection, pack-retained play files, mod override precedence, and missing-profile refusal.
- `peanuts/tests/test_profile_manifest.py` and `peanuts/tests/test_profile_pairs.py`.

The community branch has substantial JVM coverage for `Kits`, `ModKits`, `ProfileManifest`, and `ProfilePairs`, but no matching integrated `test_generic_profile_install.py` harness was found in the audited tree. This is a coverage gap, not evidence that current tests fail.

The integrated harness does not, by itself, establish cache invalidation when a selected kit changes between versions. That behavior needs a dedicated regression case if `kitPlay` is ported.

## Recommended implementation order

1. Port/adapt tests for `addProblem`, unsigned row restrictions, and minimum-app-version manifest behavior.
2. Port data-only index additions behind the exact upstream trust checks.
3. Adapt the integrated GenericProfile harness to community package/build APIs.
4. Add `kitPlay` with explicit precedence tests: mod override, compatible pack-kept kit, kit-added title kit files, APK assets, then missing-required-profile failure.
5. Add selected-kit-change cache replacement/invalidation tests and optional seed/program absence tests.
6. Run existing and new JVM tests plus full CI on the exact candidate SHA.
7. Keep PR #27 Draft until all required CI and review gates pass.

## Explicit non-actions

- No production source changes.
- No test source changes.
- No changes to `main` or PR #20.
- No PR #27 retarget, ready-for-review transition, merge, rebase, or force push.
