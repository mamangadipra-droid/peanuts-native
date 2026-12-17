# Upstream Peanuts Native 0.2.0 integration inventory

Generated from official upstream tag `igawa6/peanuts-native:v0.2.0-1` (commit `24f42e1b109dde7fd6c86c4fa5b66fec12379739`) compared with this repository's `main` base `6d21ab422f5c53a4e7c1a158a80be8ab19fbe8b1`.

## Verified upstream release
- Version: Peanuts Native 0.2.0 - Peanut Butter
- Tag: `v0.2.0-1`
- Official APK: `PeanutsNative-0.2.0.apk`
- APK size: 37,265,482 bytes
- APK SHA-256: `0d88ad5e852a26c72d2798a5d37b14fc879c9a7003f163b79badbfd724dc8497`
- Official build-kit release: `kits-0.2` (pre-release channel), 207 assets, total 94,061,173 bytes, including 203? individual/game artifacts and signed manifests. Use the signed official kit index/manifest and preserve signatures; do not take unsigned ZIPs or mix 0.1.x and 0.2.x kits.
- Release says 44 new games, 197 total. New cross-game changes include graphics fixes, data-driven profiles, new controls/UI, online/PC-link features, build and shader cache improvements.

## Repository comparison
The upstream tag and local main have diverged: upstream is 644 commits ahead and 22 commits behind by merge-base comparison. Compare API returned 300 path entries:
- Status counts: {"removed":5,"modified":191,"added":104}
- Area counts: {"other":8,".github":15,"android":277}
This is not a safe fast-forward. Directly replacing local main would risk erasing local work.

## Local integration checkpoint
A separate integration branch `integration/community-0.2.0` was created from local main at `6d21ab422f5c53a4e7c1a158a80be8ab19fbe8b1`. No files were changed and main / PR #20 / Persona 5 Strikers / APK assets were not touched.

## Required integration plan
1. Import upstream 0.2.0 base into the isolated branch with a merge preserving both histories; resolve and review conflicts, don't force-push.
2. Reapply/reconcile all 22 local-only commits, including L.A. Noire research, experimental shader profile/assets, diagnostics and guardrails. Keep PR #20 draft and separate from release support.
3. Reconcile Persona 5 Strikers profile/catalog entry explicitly; confirm it remains in the shipping catalogue and its existing profile/assets don't regress.
4. Reconcile private build seeds, catalog generation and local workflows. Do not copy private secrets/seed binaries from upstream or commit keys.
5. Validate signed 0.2.x build kits and manifest/index signatures; retain the 0.1.x path or explicitly migrate version gating. Do not mix kit channels.
6. Run full upstream and local CI/test matrices; build an experimental APK and compare signing/application identity before installation.
7. Inspect title/profile changes by stable Title ID; import the 44 new game profiles only after profile manifests, package provenance, build IDs, patch tables, frame-cap settings and required assets validate. Copy only legitimate profile data/assets and metadata; never game ROMs or copyrighted payloads.
8. Merge integration into main only after CI, catalog tests, APK build/signature and protected-game checks pass. No merge has been done by this inventory commit.

## Source
- Upstream release: https://github.com/igawa6/peanuts-native/releases/tag/v0.2.0-1
- Upstream tag: https://github.com/igawa6/peanuts-native/tree/v0.2.0-1
- Build kits: https://github.com/igawa6/peanuts-native/releases/tag/kits-0.2


## Tree reconciliation checkpoint (2026-12-11)

A recursive tree comparison was performed between upstream tag `v0.2.0-1` (commit `24f42e1b109dde7fd6c86c4fa5b66fec12379739`) and local `main` snapshot `6d21ab422f5c53a4e7c1a158a80be8ab19fbe8b1`. It reports 7,616 upstream entries and 6,716 local entries: 4,689 identical paths/blobs, 1,469 same-path entries with different blob SHAs, 1,458 upstream-only entries, and 558 local-only entries. The profile inventory based on `dm/games/<16-hex-title-id>/game.tsv` is 259 upstream and 219 local. This is a substantial divergence; a blanket tree replacement is rejected.

### Persona 5 Strikers preservation finding

The upstream 0.2.0 source explicitly documents a rewriter case for Persona 5 Strikers 1.0.0 at `main+0x496f20`: the table base register is copied with a 64-bit `mov` between `ldrsw` and `add`. Upstream includes a regression test that accepts the copied-base sequence and refuses cases where either the copied or original base is clobbered.

The local `dm/tools/patch_nso.py` is materially different from the upstream file: local code contains additional guarded base-register provenance checks and local game-specific logic. Do **not** replace the local file with upstream wholesale. The local `dm/tools/tests/test_jump_copies.py` also differs from the upstream test file. No Persona 5 Strikers title-ID profile was identified by path/name during this audit, so no guessed profile path or Title ID is being modified.

### Safe next action

- Preserve local `dm/tools/patch_nso.py` and all local `dm/games/*` profiles as the baseline.
- Port the narrowly-scoped upstream copied-table-base recognition only after reconciling it with local control-flow/provenance checks; keep it as a separate commit on this integration branch.
- Port the corresponding regression test into the local test class without replacing the test file.
- Run focused jump-copy tests and the repository's full relevant Python/Android CI.
- Before merging, explicitly resolve the Persona 5 Strikers Title ID from local game metadata and compare its profile/assets by blob SHA before and after integration.
- L.A. Noire remains isolated in PR #20 and must not be included in the 0.2.0 release catalogue.
