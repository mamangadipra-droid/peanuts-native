# 3decker-NX game-profile integration study

Branch: `research/3decker-nx-integration` (based on fork main; isolated, no merge to main).

Upstream: https://github.com/3decker/3decker-NX
Upstream commit inspected: main snapshot 2026-12-26.

## Scope

Research-only comparison of two profiles already present in the Peanuts Native fork and in 3decker-NX. This is not a release-enablement or compatibility claim.

| Game | Title ID | Fork main profile | Upstream profile | Key difference |
|---|---|---|---|---|
| Persona 5 Strikers | `0100801011C3E000` | Existing, v0 / 1.0.0 | Existing, v0 / 1.0.0 | Upstream uses a different RomFS marker path; upstream has profile and shader data, patches, and detailed Mac validation notes. Must diff whole profile/support files before port. |
| L.A. Noire | `0100830004FB6000` | Existing experimental base-only v0 | Existing update 1.2 / v131072 | Not interchangeable: fork profile is tied to base-only dump and module IDs; upstream profile targets update 1.2 with different main Build ID. Keep fork base profile and upstream 1.2 evidence separate. |

## Validation gates

- Do not copy a profile across versions unless every registered module Build ID and RomFS identity match the user's dump.
- Persona 5 Strikers: compare the fork's current profile, patches and FPS settings against upstream. Inspect matching game build before considering any port. Preserve local 60-FPS work only as evidence; do not assume upstream patch tables are drop-in.
- L.A. Noire: do not replace the fork's v0 experimental profile with upstream v131072. Obtain/update evidence for the exact build first, then separately evaluate upstream's shader map, WAD/VFP handling, runtime GLSLC flow, memory, and host fixes.
- Verify shader inputs and generated maps, profile tests, APK packaging, Android runtime, save integrity, and performance before any release catalogue change.
- Keep `peanuts/release-titles.txt`, `android/app/gradle.properties`, and supported-game claims unchanged during this study.

## Licensing and provenance

3decker-NX is a fork of Peanuts Native. Review upstream LICENSE and every imported file's headers/notices before copying code or data. Preserve attribution, copyright notices, and applicable GPL terms. This document itself records provenance only; it does not copy upstream source files.

## Evidence captured

- Upstream P5S `game.tsv` SHA: `4e9f2dcddb0b31574a5a8b27c1dd29feea035df9`.
- Upstream L.A. Noire `game.tsv` SHA: `26a3163bb9d7f68d1de4c108b16bdc36a8d6d3c8`.
- Fork P5S `game.tsv` SHA: `935115945240ce9740a17caccc134da7cb4a7392`.
- Fork L.A. Noire `game.tsv` SHA: `82f2e11fb208f40c4f24bcfd2d7cb7669a9b6ee2`.

