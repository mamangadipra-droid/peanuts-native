# Community-only game profile preservation checkpoint

Audit branch: `integration/community-main-custom-ui`.
Upstream reference: `igawa6/peanuts-native` tag `v0.2.2.1-1`.

This checkpoint inspects the three profile directories present in the community tree but absent from the upstream profile tree. It is a preservation decision, not a compatibility promotion.

## Status decision

| Title ID | Game | Repository status | Catalog/release status |
|---|---|---|---|
| 0100801011C3E000 | Persona 5 Strikers | Preserve its existing community profile and evidence; keep provisional runtime claims clearly marked. | Preserve according to existing local policy. |
| 0100830004FB6000 | L.A. Noire | **DRAFT / EXPERIMENTAL ONLY** | Exclude from supported-game catalog and release-title list. |
| 010032C00AC58000 | Dragon's Dogma: Dark Arisen | **DRAFT / EXPERIMENTAL ONLY** | Exclude from supported-game catalog and release-title list. |

L.A. Noire and Dragon's Dogma are research drafts, not supported profiles. They must not be represented as release-ready, launch-tested, or compatible. Keep their investigation notes and evidence in the repository, but do not promote them into the shipping game catalog or release manifest until a separate validation decision is made with reproducible evidence.

## 0100801011C3E000 — Persona 5 Strikers

- Community profile has `game.tsv` and `README.md`; preserve both.
- `game.tsv` identifies base v0 / 1.0.0 and module build IDs: main `c4df04f647bdc727926348bd9a9918c8`, subsdk0 `721b196b95fde7248f270bdbcad7ac53`, SDK `0444aea83c4abc8f12a7ac7ba5c0dd3a`.
- The TSV itself labels memory values and depth mode provisional. Do not convert these into verified runtime facts.
- README records the supplied ExeFS identity, a partial shader survey, and a concrete early-startup SIGSEGV at `main+0x4c3d40`; it narrows a likely null region-allocation chain but explicitly says the device log does not prove the allocation callback result or root allocation failure.
- Preserve the README's distinction between static evidence and unresolved runtime cause. Do not overwrite it with upstream catalog regeneration or claim the title is launch-compatible.
- Keep Persona 5 Strikers in the community-specific supported/release data only according to the existing local policy; any regenerated catalog must retain its profile and contributor/support evidence.

## 0100830004FB6000 — L.A. Noire (DRAFT / EXPERIMENTAL)

- Community tree has research `README.md`; no `game.tsv` was found.
- README explicitly states research-only, not supported or launch-tested.
- It records supplied ExeFS module/build identities, a RomFS inventory, and a survey-only report; it also records unresolved runtime/host compatibility questions.
- Preserve as a draft research workstream only. Do not create a release-title entry, catalog card, compatibility badge, or supported profile.
- Any future promotion requires a reviewed profile, matching build/package identity, reproducible pack and runtime evidence, and explicit maintainer approval.

## 010032C00AC58000 — Dragon's Dogma: Dark Arisen (DRAFT / EXPERIMENTAL)

- Community tree has research `README.md`; no `game.tsv` was found.
- README explicitly states research-only, not supported or launch-tested.
- It records a supplied ExeFS build ID, user-reported extraction with update 1.0.1 selected, archive/RomFS observations, and unresolved proof of the exact merged application version.
- The unchanged main build ID alone neither proves nor disproves update merge. The README correctly requires additional metadata/file comparison and device testing.
- Preserve as a draft research workstream only. Do not create a release-title entry, catalog card, compatibility badge, or supported profile.
- Any future promotion requires proof of exact merged application/update identity, a reviewed profile, reproducible pack and runtime evidence, and explicit maintainer approval.

## Migration rules

1. L.A. Noire and Dragon's Dogma remain **draft/experimental only**; no release or supported-game claim.
2. Upstream refresh/generator operations must not erase their local research notes, nor silently promote them.
3. Persona 5 Strikers is a separate community profile with provisional runtime evidence; do not conflate its status with the two research-only drafts.
4. Keep evidence provenance, build IDs, provisional status and open questions intact.
5. This checkpoint does not change any production profile, catalog, release list, Android/native source, or CI workflow.
