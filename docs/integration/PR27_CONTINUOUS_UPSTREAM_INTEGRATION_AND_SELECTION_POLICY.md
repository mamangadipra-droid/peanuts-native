# PR #27 Continuous Upstream Integration and Selection Policy

Date: 2026-12-17

## Purpose

PR #27 is the community's long-running **big-update integration and selection track**. It is not a one-time import of upstream 0.2.0 and is not a promise to copy every upstream change. It must continuously follow the latest official upstream state, then select, adapt, test, or explicitly defer each change while preserving validated community-only work.

## Current verified checkpoint

- Community repository: `mamangadipra-droid/peanuts-native`
- Official upstream: `igawa6/peanuts-native`
- Latest upstream main commit observed on 2026-12-17: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- Upstream `peanuts/VERSION` at main: `0.2.2.1` (blob `5b3e3458712af42ccf4bf2750b3ceacb84d9c8ab`)
- Latest upstream PSO source blob at main: `c6e0a8d83508978f28d7a54d17b821e4de57ffe0`
- PR #27 remains OPEN / DRAFT / not merged.
- PR #27 head: `integration/community-0.2.0` at `a203797e5da2e0611588de49f4009a1671c871a0`.
- PR #27 base: `main` at `6d21ab422f5c53a4e7c1a158a80be8ab19fbe8b1`.
- Separate investigation branch: `integration/community-main-custom-ui` at `8e42caf2a1fe4bd1b991b27258c9bd423bc14ecf`.
- No PSO audit commits have been applied to PR #27.

The upstream repository's latest commit search and current `main` file reads were consistent with the 0.2.2.1 checkpoint at the time of this audit. Recheck upstream before each integration batch; this is a timestamped observation, not a permanent version pin.

## Mandatory update cycle

Before each integration batch:

1. Read the official upstream default branch and release/tag state. Record commit SHA, version file, release tag/notes, and relevant artifact hashes where published.
2. Compare the new upstream checkpoint with the previous recorded checkpoint. Never assume the last release tag is still the latest source.
3. Generate a complete tree/path inventory and merge-base-aware commit/file comparison. If GitHub compare output is truncated or capped, do not call it complete; use a full local clone/worktree.
4. Classify every change into:
   - native engine / graphics / Vulkan / memory / networking;
   - Android app / lifecycle / UI / controllers / storage;
   - build, toolchain, signing, kits and trust boundaries;
   - game profiles, shader/PSO assets, game catalog and release-title metadata;
   - tests, CI, developer tools and documentation;
   - community-only changes and experimental work.
5. For each change, record one decision: **adopt**, **adapt**, **defer**, **reject**, or **needs evidence**. Include upstream commit/path, local counterpart, rationale, dependencies, regression tests and risk.
6. Preserve community-only functionality and provenance. Do not overwrite local fixes merely because upstream has a similarly named file.
7. Integrate in dependency-coherent slices, not blind cherry-picks or wholesale merges. Cross-cutting migrations (such as PSO record/parser/cache formats) must move as a unit.
8. Run relevant tests on the exact candidate SHA. Record command, environment/toolchain, exit status, skipped/cancelled jobs and artifact identity.
9. Keep PR #27 Draft until required CI, build, security, profile/catalog and runtime gates are satisfied. Never merge based only on mergeable=true.

## Game and profile selection rules

- Game support is evidence-driven, not inferred from a directory or catalog row.
- Preserve game Title IDs, program/parent relationships, build IDs, profile metadata, assets, contributor attribution and provenance.
- Preserve community-only profiles unless a specific incompatibility is proven and documented.
- Keep L.A. Noire (`0100830004FB6000`) and Dragon's Dogma: Dark Arisen (`010032C00AC58000`) experimental drafts only: no supported-catalog or release-title promotion without explicit new evidence and a separate decision.
- Keep Persona 5 Strikers (`0100801011C3E000`) and its existing community evidence/assets intact; do not convert provisional runtime evidence into a compatibility claim.
- Upstream-only profiles must be reviewed individually. Do not automatically promote all upstream catalog additions or treat profile presence as tested compatibility.
- For multi-program titles/collections, retain parent and child program semantics; do not turn program IDs into independent game cards without evidence.

## Safety and preservation invariants

- Do not change `main` as part of investigation.
- Do not rewrite, close, or merge PR #20.
- Do not force-push, blindly rebase, bulk cherry-pick or wholesale merge divergent histories.
- Do not weaken CI, sanitizer, protected-file, signing, private-seed, kit-signature, manifest or profile safety gates.
- Do not commit private keys, private seeds, proprietary game dumps or copyrighted game payloads.
- Do not copy upstream APKs into source control or claim them as locally built artifacts.
- Keep UI presentation work separated from game scanning, queue/build orchestration, storage mutation, profiles and native runtime ownership.

## Current PSO integration hold

The community PSO implementation is still legacy `prec` (64-byte) while upstream uses `lrec` (144-byte) with PNTPGRP3 plus legacy decoding. Community also drops eligible draw learning when texture-use/stage masks are nonzero. The audit branch contains a Gradle fail-closed containment and source-evidence documents only. This is **not** a complete native migration and has not been validated as a production fix. Do not cherry-pick it into PR #27 as a complete solution.

Required coordinated migration includes record representation, strict parser, hash/deduplication, profile inputs, learned sidecar, queue/worker, serialization/legacy upgrade, texture-mask and patch-control-point round-trip, Gradle parity, sanitizer-backed tests and Android validation.

## Reporting format for every batch

Report:
- upstream version/tag and exact commit SHA;
- PR #27 head SHA and whether it changed;
- paths and commits inspected;
- per-change selection decisions with evidence;
- community-only items preserved;
- tests actually run on exact candidate SHA, including skips/cancellations;
- unresolved blockers and next measurable validation step.

A change is not "done" merely because a patch or audit document exists. It is done only when the behavior is tested and the integration candidate is verified.

## Explicit priority: game preservation and selection comes first

PR #27's first acceptance priority is the complete community game portfolio and its evidence. Engine, Android, build, CI and UI work are essential enablers, but they must not cause game profiles, assets, metadata, supported-title relationships or contributor provenance to be lost.

For every upstream update batch, perform the game workstream before treating the batch as integration-ready:

1. Inventory every community game profile, catalog row, release-title entry, game-specific asset, profile input and test by stable Title ID.
2. Reconcile that inventory against the upstream checkpoint and classify each title/profile as preserve unchanged, adapt, adopt, defer/experimental, or reject—with evidence and rationale.
3. Preserve all community-only profiles and their provenance unless a specific incompatibility is demonstrated and documented.
4. Audit upstream-only games individually. A directory, catalog row, release-list entry or upstream compatibility claim is not by itself proof that the community build supports the game.
5. Validate parent/child program IDs, build IDs, profile metadata, shader/PSO inputs, Android inclusion and release-catalog generation as one coherent game record.
6. Require game-specific regression evidence for changed profiles and representative runtime validation before promoting a title's support status.

The game inventory and selection report is a required deliverable for every PR #27 big-update batch. A batch is not ready merely because the engine or APK builds while the game portfolio remains unaccounted for. Experimental titles remain clearly marked experimental and excluded from supported release claims until separately justified by evidence.
