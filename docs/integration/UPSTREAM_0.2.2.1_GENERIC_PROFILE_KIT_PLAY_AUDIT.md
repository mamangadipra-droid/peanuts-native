# Upstream v0.2.2.1 GenericProfile and Build-Kit Adoption Map

Status: source-level comparison only. No production code changed.

## Source identities

- Community tree: `mamangadipra-droid/peanuts-native`, `integration/community-0.2.0`
- Upstream: `igawa6/peanuts-native`, tag `v0.2.2.1-1`
- Local `GenericProfile.java`: `908a1e6ccb4ed36f4995b27a206d3f432312aed7`
- Upstream `GenericProfile.java`: `323ca1c1d93878201b14f523b5f0ebb735a74087`
- Local `Kits.java`: `cf9099a78a51b229a17b8f2ce307e55cc3e17365`
- Upstream `Kits.java`: `ad504c91457e48b37b550e3470d56a7c01dcca95`
- Upstream regression: `peanuts/tests/test_generic_profile_install.py`, blob `5af071a16bcff6c29df453c7b8056392acd78ab1`

## What the community tree already has

This is not a missing-entire-feature situation. The local `Kits.java` already contains:
- versioned kit manifest parsing and SHA-256 checking;
- signed manifest/history/index fetches using the configured releases key;
- per-title pinned kit selection and cached kit handling;
- kit retention into a pack, including pairs and play files;
- separate build/play digests and kit update classification;
- unsigned-kit restrictions, including protection of code-bearing patch tables;
- a game-index overlay path.

These existing safety rules must be preserved during adoption. In particular, unsigned kits must not gain authority to introduce code-bearing profile/patch data, and signature checks must not be weakened.

## Confirmed GenericProfile behavior delta

The upstream `GenericProfile.envLines()` adds a `kitPlay(c, titleId, dir)` selection before resolving the profile, seed, and program files.

Its purpose is narrow and important: a remote build kit may add a title that is absent from the installed APK's own `profiles/` assets. Before that pack has retained the kit's play files, the launcher/pack service still needs the kit-provided profile and seed (and optional programs) to build and launch the title.

Upstream `kitPlay()`:
1. Runs only for remote-kit builds.
2. Checks whether the APK already contains `profiles/<title>.profile.bin`; if so, normal APK assets remain authoritative.
3. Obtains the title's selected kit with `Kits.kit()`.
4. Extracts only the allowed play-file set via `Kits.playFiles()`.
5. Requires a kit profile before returning a usable result.
6. Installs available profile/seed/program bytes into title-specific cache files, then feeds those files into the existing environment variables.

The community `GenericProfile.java` has no `kitPlay()` equivalent. It chooses between a mod override, a pack-kept kit profile, or APK profile asset. For a kit-added title with no APK profile and before a pack has kept its kit, it falls through to the required APK asset lookup and reports the profile missing. This is a concrete source-level capability gap for kit-added titles; it is not evidence that existing APK titles are broken.

## Existing test coverage and missing parity

The community tree has substantial `KitsJvmTest.java`, `ModKitsJvmTest.java`, `ProfileManifestJvmTest.java`, and `ProfilePairsJvmTest.java`. Those tests mean it would be inaccurate to say the community has no kit or profile tests.

However, the upstream `test_generic_profile_install.py` compiles the actual Java production sources with small Android/BuildConfig stubs and exercises the integrated `GenericProfile` path. Its cases include:
- same-version APK replacement using `lastUpdateTime` to invalidate cached assets;
- tools.zip extraction through stored and compressed asset paths;
- absent tools.zip / fake pack-engine behavior;
- modded pack profile override;
- remote build's pack-kept play files;
- a newer remote host choosing its own compatible profile while retaining kept pairs;
- a kit-added title with no APK profile, obtaining profile/seed/program data from the kit;
- refusal when a title is absent from both APK and available kit;
- generic-host disabled behavior.

The community tree does not contain this integrated `test_generic_profile_install.py` parity test. Existing unit tests should be retained; the upstream harness needs adaptation to community APIs and test fixtures rather than blind copying.

## Safe adoption and regression requirements

1. Preserve the community's existing signed-kit, pinned-kit, cache, unsigned-kit and patch-table restrictions.
2. Port the upstream `kitPlay()` selection only after confirming the exact semantics of local `Kits.kit()`, `Kits.playFiles()`, and the local overlay/index contract.
3. Test precedence explicitly: mod override; compatible pack-kept kit; kit-added title play files; APK assets; missing-required-profile error.
4. Test optional seed/program absence independently; do not accidentally make optional files required.
5. Test cache refresh and invalidation when the selected kit changes, including stale cached extracted play files.
6. Test that an APK-owned title continues to use APK assets even if a kit is present.
7. Run the adapted Java integration harness and existing JVM tests on the exact candidate SHA.
8. Keep PSO format migration separate: `DM_PROFILE_PROGRAMS` format compatibility is a native/Gradle contract, not solved merely by selecting a kit's program file.

## Decision

The upstream GenericProfile change is a bounded candidate for adoption, but not a safe one-line copy: cache identity, selected-kit pinning, mod override precedence, and existing unsigned-kit policy need explicit tests. Do not alter PR27 or merge an isolated change before this integration contract is tested. PR27 remains Draft; this audit branch is documentation-only.
