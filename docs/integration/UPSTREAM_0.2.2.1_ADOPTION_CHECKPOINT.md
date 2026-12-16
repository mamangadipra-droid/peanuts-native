# v0.2.2.1 upstream adoption checkpoint

Date: 2026-12-17

## Target identity (verified)

- Official upstream: https://github.com/igawa6/peanuts-native
- Release tag: `v0.2.2.1-1`
- Release commit / upstream main at audit: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- Upstream `peanuts/VERSION`: `0.2.2.1`
- Release asset: `PeanutsNative-0.2.2.1.apk`
- Asset size: `37,540,486` bytes
- Published SHA-256: `5ec4a38b2d1317318d00667762d9d70888897072b5a1ef4da35ae5714b8e0de5`
- Release page: https://github.com/igawa6/peanuts-native/releases/tag/v0.2.2.1-1

The upstream release notes describe this as an update for 0.2.1. The release includes engine/runtime fixes, Android app/build-kit changes and compatibility/profile changes. The release APK is a reference artifact only; it is not to be copied into this repository or treated as our build output.

## Local checkpoint (verified)

- PR #27 remains OPEN and DRAFT, not merged.
- PR #27 head branch: `integration/community-0.2.0`
- PR #27 head SHA: `a203797e5da2e0611588de49f4009a1671c871a0`
- PR #27 base: `main`, base SHA `6d21ab422f5c53a4e7c1a158a80be8ab19fbe8b1`
- Separate UI/audit branch: `integration/community-main-custom-ui`
- UI/audit branch SHA: `16fe80593530df461d022795bb1da4ac8cfb1969`
- That branch is exactly 2 commits ahead of PR #27 head; it contains only the two UI architecture/adapter audit documents.
- Local `peanuts/VERSION` on PR #27 head is `0.2.0`; upstream target is `0.2.2.1`.

## Critical ancestry result

Comparing local PR #27 head `a203797e5da2e0611588de49f4009a1671c871a0` to upstream target `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2` reports:

- `status=diverged`
- upstream target is 1,103 commits ahead of the local PR head
- local PR head is 294 commits ahead of the upstream target
- merge base: `663e598b3c9381410eae6ba66be1afe7dbf587ce`

This is not a fast-forward update. Do not merge the upstream branch wholesale, force-push, or rebase PR #27 blindly. The compare response is also too large for a complete trustworthy file inventory; a full local Git history/tree comparison is required before code integration.

## Build and kit contract that must be preserved

The upstream v0.2.2.1 Android build has explicit release controls in `android/app/build.gradle`:

- Peanuts release requires `-PnxApp=peanuts` and `-PnxRelease=true`.
- Release signing is provided by `NX_SIGN_STORE`, `NX_SIGN_ALIAS`, and `NX_SIGN_PASS`; no private key belongs in Git.
- Version comes from `peanuts/VERSION` unless explicitly overridden.
- `nxVersionCode` is derived from the four-part version (including hotfix component).
- Generic-host/profile and native pack-engine requirements apply to remote kits.
- `nxKits=remote` is valid only with generic host + native pack engine and requires the public kits signing key.
- Remote build kits, manifests, history and index are version-line scoped and signature-checked. The upstream docs say 0.2.x uses the `kits-0.2` line. Do not mix 0.1.x and 0.2.x kits or publish a remote-kit APK before its matching kit release is available.

The upstream `Kits.java` explicitly verifies signed metadata and checks the app version. Preserve these trust checks; do not weaken signature validation or allow unsigned kits by default.

## CI evidence on PR #27 head

The latest pull-request workflow runs found for the PR head SHA report:

- `lint-python`: success
- `protected-files`: success
- `Peanuts Native Universal Android APK`: success
- `peanuts`: success
- `tests`: aggregate failure, but the listed sanitizer/host/macOS jobs were cancelled and dependent jobs skipped
- `lint-c`: aggregate failure, with clang-tidy job cancelled

The two aggregate failures are not evidence of a code defect by themselves because the actual jobs were cancelled. They are also not passing evidence. Re-run/complete the required checks on the eventual new PR head and inspect logs for any true failures.

## Integration sequence

1. Obtain a complete local clone/worktree with both local PR history and upstream tag/target commit; record `git status`, refs and SHAs.
2. Generate full tree/file inventories and merge-base-based change sets. Classify native engine, Android runtime/build, profiles/catalogue, docs/CI, and local-only work.
3. Reconcile engine and Android runtime changes first, preserving PR20/L.A. Noire isolation, Persona 5 Strikers, private-seed gates, and local CI safeguards.
4. Port the custom UI only after the v0.2.2.1 Android API and lifecycle have been audited. Keep engine, scanner, build queue, kits and profile ownership in upstream services.
5. Update version/build metadata only after source and kit compatibility are validated. Do not claim an APK is upgrade-compatible until package ID, signing certificate, versionCode and install/update behavior are checked.
6. Run the complete relevant CI, Android APK build, install/update checks and regression tests. Keep PR #27 Draft and do not merge until every required check passes.

## Explicit safety constraints

- No changes to `main` or PR #20.
- No force push, blind merge, or bulk cherry-pick of upstream history.
- No release APK copied into source control.
- No private signing keys, game dumps, proprietary payloads or private seeds committed.
- No weakening of CI, signatures, build-kit validation, or profile guards.
- The custom UI remains a separate presentation layer; it must not own game scanning, build queues, profile data, storage mutation, or runtime lifecycle.
