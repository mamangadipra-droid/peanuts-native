# Upstream v0.2.2.1 profile-directory reconciliation

Audit target: `igawa6/peanuts-native`, tag `v0.2.2.1-1`, commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.

Compared against local audit branch tree at `518de45ea87d82704e08830f935cf086d626e275`. This is a path/profile inventory only; no payload or device compatibility claim is made.

## Complete tree inventory

Both recursive Git trees returned `truncated=false`.

- Upstream profile directories under `dm/games/<16-hex-ID>/`: 282.
- Local profile directories: 221.
- Upstream-only profile directories: 62.
- Upstream-only profile directories with `game.tsv`: 62/62.
- Upstream-only profile directories with `README.md`: 62/62.
- Upstream-only directories already included in the 35-ID catalog intake: 34 catalog IDs plus the separately inventoried Sonic child program; see intake document for the catalog set and secondary-program caveats.
- Additional profile directories outside both upstream `peanuts/games.json` and `peanuts/release-titles.txt`: 28.

The 28 additional IDs are all present as profile directories with both `game.tsv` and `README.md` in the complete upstream tree, but are absent from the release list and catalog. They must not be added to the shipping game catalog merely because the profile folder exists.

## Additional upstream-only, non-catalog, non-release profiles

| Title ID | Tree evidence | Intake decision |
|---|---|---|
| 01001E9023920000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100210019428000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 0100254027E50000 | `game.tsv` + README; 9 files | Profile-only; inspect README/parent identity before any migration. |
| 010029200B6AA000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 01003B7023A12000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 01003F00163CE000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 010043B013C5C000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 01004B10157F2000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 01004BD017080000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 01005E9023A14000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 01006B1011B9E000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 01006C5012DCE000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 01006C5015E84000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 010075001CDAA000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 01008C8012920000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 010090C022978004 | `game.tsv` + README; 2 files | Program 4 candidate in the Kingdom Hearts collection family; parent and launch relationship require explicit verification. |
| 0100A0902789A000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100AA400A238000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100B0500FE4E000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100B1A00D8CE000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 0100BB8017F24000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 0100BD400DC52000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100CF401A98E000 | `game.tsv` + README; 10 files | Profile-only; inspect README/parent identity before any migration. |
| 0100D0E00E51E001 | `game.tsv` + README; 8 files | Multi-program/secondary identity candidate; do not flatten before owner-program analysis. |
| 0100D0E00E51E002 | `game.tsv` + README; 8 files | Multi-program/secondary identity candidate; do not flatten before owner-program analysis. |
| 0100E8B028B54000 | `game.tsv` + README; 8 files | Profile-only; inspect README/parent identity before any migration. |
| 0100ECB027316000 | `game.tsv` + README; 11 files | Profile-only; inspect README/parent identity before any migration. |
| 0100F3400332C000 | `game.tsv` + README; 9 files | Profile-only; inspect README/parent identity before any migration. |

## Interpretation

- The 28 IDs are not part of the current upstream release-title list and are not standalone entries in the current upstream games catalog.
- A profile directory plus README is meaningful source evidence, but it does not authorize a shipping catalog entry or prove that the matching game data is included in an APK/kit.
- Program-numbered IDs (including `010090C022978004` and the `0100D0E00E51E00x` pair) need parent application and importer/launcher mapping. The tree inventory alone cannot settle that.
- Do not delete these profiles during migration simply because they are not release-listed. Keep them in the profile-only inventory until ownership and intended distribution are established.
- Do not copy their README status into local compatibility claims without checking the referenced app commit, pack format, device, driver, game version and open issues.

## Required next pass

1. Read all 28 README and `game.tsv` pairs and classify title, program index, parent application, build IDs, tested status and dependencies.
2. Compare the 62 upstream-only directories against the 198-ID release list and 197-entry catalog, not just the 35 newly added catalog entries.
3. Audit community-only profiles and assets separately; preserve Persona 5 Strikers and the L.A. Noire experimental workstream.
4. Validate the generator's parent/child program logic and ensure profile-only IDs do not become release cards.
5. No production profile, catalog, Android, native, build, or CI file was changed by this checkpoint.
