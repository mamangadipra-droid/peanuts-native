# Upstream v0.2.2.1 Home and Build Boundary Audit

Date: 2026-12-17

## Scope and immutable references

- Target upstream tag: `igawa6/peanuts-native:v0.2.2.1-1`
- Target commit: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- PR #27: open, Draft, not merged.
- PR #27 head: `integration/community-0.2.0` at `a203797e5da2e0611588de49f4009a1671c871a0`.
- Audit branch: `integration/community-main-custom-ui` at checkpoint `0b77b02df0bf1e3728d0fa890f9fe6422373ec9e` before this document.
- No source code, PR #27, main, or PR #20 was modified by this audit.

## Verified version delta

- Upstream `peanuts/VERSION` at the target tag: `0.2.2.1` (blob `5b3e3458712af42ccf4bf2750b3ceacb84d9c8ab`).
- PR #27 `peanuts/VERSION`: `0.2.0` (blob `0ea3a944b399d25f7e1b8fe684d754eb8da9fe7f`).

This is a release-base migration, not a version-string-only change.

## Home/UI findings

### Upstream v0.2.2.1

- `android/app/src/main/java/dev/nxnative/android/MainActivity.java` is 1,792 lines (blob `9b8b6c330f515b60140f124d6f308f5e489326d2`).
- MainActivity owns Activity lifecycle and page/navigation flow. Verified call sites include `onCreate`, `onResumeViews`, `buildSettings`, `onActivityResult`, and `refresh`.
- `MainActivity.refresh()` delegates the game box to `dev.peanuts.ui.Library.fill(...)`, passing existing game-card, manage, and refresh callbacks. This is an integration seam, not proof that Library is presentation-only.
- `dev/peanuts/ui/HOOKS.md` is 101 lines (blob `086f692013b336ea3b9465ef7186e46403575a05`). It documents hooks for settings composition, settings picker results, Home refresh, Builds page routing, and lifecycle-related UI.
- Upstream `Library.java` blob: `1e334234e9b1ce6da34aff52b2af24688e1ff9fc`.
- Upstream `HomeViews.java` blob: `9ddc4ab1fe6220a0bc8b90cff877ba1a8707caf7`.
- HomeViews supplies layout/view arithmetic (Grid, Row, Compact, Carousel, Covers, docking, split layout, cover sizing and shelf motion). It is a better low-risk visual boundary than replacing the stateful Library.

### PR #27 local branch

- Local `Library.java` blob: `bb18a4a41b2c3c2612af54c72db94cad5267f45c`.
- Local `HomeViews.java` blob: `81d0d40d43ed86fdb9d4e4192139e4d559824894`.
- Local `Library.java` is not byte-identical to the v0.2.2.1 upstream file. Both versions contain substantial application behavior, not only rendering.
- Local Library owns/coordinates scanned-title state, upstream list handoff, mounted-volume/stale-file hiding, build progress and queue state, lifecycle refresh, and rendering. These are behavior contracts to preserve and test.
- Do not replace Library wholesale with a custom screen or treat its fields as a stable public API.

## Build-system findings

- Upstream `android/app/build.gradle`: 987 lines, blob `bcdc833d145bb0bfab446e41423f6c1be057958f`.
- Local `android/app/build.gradle`: 885 lines, blob `6078dea3c7bac3f78c09d69e8cf2b2a47f7f74b2`.
- Both have Peanuts release/signing controls, version-code derivation, generic-host selection, native/fake pack-engine selection, bundled/remote kits, and public build-kit key handling.
- Local has a distinct `nxLive` path and local Android 12 minimum-SDK policy (`nxMinSdk`, default 31). Upstream's file is longer and contains additional/expanded build and kit logic. These are not safe to reconcile by copying one file wholesale.
- Preserve release signing requirements (`NX_SIGN_STORE`, `NX_SIGN_ALIAS`, `NX_SIGN_PASS`), release non-debuggable behavior, generic-host/profile packaging, native pack-engine requirements, and signed build-kit verification.
- Never place private signing keys or game payloads in Git.

## Recommended migration sequence

1. Perform complete Git-level tree and commit comparison before any source integration; GitHub compare output may be capped and is not a substitute for a local full-history inventory.
2. Classify every upstream delta as native/runtime, Android launcher, build/release, profiles/catalogue, tests/CI, documentation, or UI.
3. Reconcile build.gradle and version/release behavior independently; explicitly decide whether local Android 12 support and `nxLive` remain supported and add tests for the chosen policy.
4. Keep MainActivity as lifecycle/navigation owner during initial UI work.
5. Add an immutable, read-only Home presentation adapter around the existing Library state and callback paths. Keep scan, build queue, game launch, manage, picker, and import actions in existing services.
6. Customize Home's visual shell and reusable design components first. Migrate game details only after action/focus/back/lifecycle parity tests; Settings last because it rearranges live Views and listeners.
7. Run Android tests, native tests, lint, full CI, release APK build/signing checks, install/upgrade checks, and device regression tests on the resulting integration head.
8. Keep PR #27 Draft and do not merge until all required checks and review gates pass.

## Explicit safety boundaries

- Do not modify `main` or PR #20.
- Do not force-push, bulk-merge, or cherry-pick upstream wholesale across the divergent histories.
- Do not weaken CI, signing, build-kit signature checks, release-seed gates, or profile validation.
- Do not claim build/test success without fresh logs for the exact candidate SHA.

## Audit conclusion

The upstream v0.2.2.1 Home code provides documented extension points, but its Library and MainActivity remain tightly connected to runtime behavior and lifecycle. The custom UI should be implemented as a presentation layer over preserved runtime contracts. The Gradle build system also contains meaningful local/upstream policy differences requiring explicit reconciliation. The next engineering step is complete source/history classification, followed by small, testable adapter slices—not a wholesale UI or build-file replacement.
