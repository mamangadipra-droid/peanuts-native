# Community-only game profile preservation checkpoint

Audit branch: `integration/community-main-custom-ui`.
Upstream reference: `igawa6/peanuts-native` tag `v0.2.2.1-1`.

This checkpoint inspects the three profile directories present in the community tree but absent from the upstream profile tree. It is a preservation decision, not a compatibility promotion.

## 0100801011C3E000 — Persona 5 Strikers

- Community profile has `game.tsv` and `README.md`; preserve both.
- `game.tsv` identifies base v0 / 1.0.0 and module build IDs: main `c4df04f647bdc727926348bd9a9918c8`, subsdk0 `721b196b95fde7248f270bdbcad7ac53`, SDK `0444aea83c4abc8f12a7ac7ba5c0dd3a`.
- The TSV itself labels memory values and depth mode provisional. Do not convert these into verified runtime facts.
- README records the supplied ExeFS identity, a partial shader survey, and a concrete early-startup SIGSEGV at `main+0x4c3d40`; it narrows a likely null region-allocation chain but explicitly says the device log does not prove the allocation callback result or root allocation failure.
- Preserve the README's distinction between static evidence and unresolved runtime cause. Do not overwrite it with upstream catalog regeneration or claim the title is launch-compatible.
- Keep Persona 5 Strikers in the community-specific supported/release data only according to the existing local policy; any regenerated catalog must retain its profile and contributor/support evidence.

## 0100830004FB6000 — L.A. Noire

- Community tree has research `README.md`; no `game.tsv` was found.
- README explicitly states research-only, not supported or launch-tested.
- It records supplied ExeFS module/build identities, a RomFS inventory, and a survey-only report; it also records unresolved runtime/host compatibility questions.
- No profile promotion, release-title entry, or public compatibility claim is justified by this evidence.
- Preserve as the separate L.A. Noire investigation workstream; do not delete or fold it into a generic profile migration.

## 010032C00AC58000 — Dragon's Dogma: Dark Arisen

- Community tree has research `README.md`; no `game.tsv` was found.
- README explicitly states research-only, not supported or launch-tested.
- It records a supplied ExeFS build ID, user-reported extraction with update 1.0.1 selected, archive/RomFS observations, and unresolved proof of the exact merged application version.
- The unchanged main build ID alone neither proves nor disproves update merge. The README correctly requires additional metadata/file comparison and device testing.
- Preserve the research notes without adding a catalog/release entry or guessing memory/shader values.

## Migration rules

1. These three local-only directories are not interchangeable: Persona 5 Strikers has a provisional game profile plus substantial investigation; L.A. Noire and Dragon's Dogma are research-only and lack `game.tsv`.
2. Upstream refresh/generator operations must not erase local-only research or silently remove Persona 5 Strikers.
3. Do not promote any of the three based only on directory presence or screenshots. Keep evidence provenance, build IDs, provisional status and open questions intact.
4. This checkpoint does not change any production profile, catalog, release list, Android/native source, or CI workflow.
