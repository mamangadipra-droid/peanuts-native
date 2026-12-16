# Game catalog integration audit — generator and source boundaries

**Status:** read-only audit checkpoint; no production files changed.  
**Community audit branch:** `integration/community-main-custom-ui`  
**Audited community HEAD:** `9f977ca95283bf4538eff807e4e73365a8070f0b`  
**Upstream target:** `igawa6/peanuts-native` at `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2` (`v0.2.2.1-1`)

## 1. Generator comparison

The catalog generator is substantially identical between the two repositories:

- Community `peanuts/scripts/games_catalog.py` blob: `79bc71f604cd682e185e0cf061edd39c54ecbef3`
- Upstream `peanuts/scripts/games_catalog.py` blob: `29f99d654a8785b7895ac55fefa40e89c9f5c9bf`
- The only source difference found in the 274-line files is the second README target:
  - Community: `peanuts/docs/README.github.md`
  - Upstream: `peanuts-docs/project/README.github.md`

Do not overwrite this path mechanically. First settle which documentation tree is authoritative in the eventual integrated repository and confirm its workflow/checkout structure. The README marker mechanism and the generator's source-of-truth model are otherwise the same.

## 2. Source-of-truth and generated outputs

The generator derives game cards from three inputs:

1. `peanuts/release-titles.txt`: title IDs shipped by the app version.
2. `dm/games/<Title ID>/game.tsv`: profile identity, builds, Android-playable build subset, and package version.
3. `peanuts/games.tsv`: display name/order, update label, companion flag, first-shipped version, contributor attribution, and search aliases.

It writes `peanuts/games.json`, the Android raw-resource copy at `android/app/src/peanuts/res/raw/peanuts_games.json`, and the Supported games README tables. Generated JSON must not be hand-edited.

The generator warns (but does not fail) for a shipped ID without a profile or TSV row, and for a TSV row that is not shipped. This means migration validation must independently fail on unresolved cases rather than treating generator warnings as proof of readiness.

## 3. Test coverage gap

The community and upstream `peanuts/tests/test_catalog_version.py` are byte-identical (blob `db66f843243d7a9077626cfc38f49145b13114cd`). That test verifies only that the two generated JSON files' `app_version` matches `peanuts/VERSION`.

The upstream tree's catalog-related test inventory did not reveal a direct test suite for `games_catalog.py` generation semantics. Existing tests therefore do not establish that:
- every release title has a valid profile and intended catalog row;
- secondary program IDs are omitted from standalone cards correctly;
- the app copy and repository catalog are identical;
- README markers and both README destinations are updated safely;
- duplicate, malformed, or stale Title IDs are rejected;
- community-only profiles and attribution survive an upstream catalog refresh.

These are candidate regression tests to add before production catalog migration.

## 4. Inventory facts carried forward

Previously verified complete recursive trees and catalog inputs:

| Inventory | Community | Upstream v0.2.2.1 |
|---|---:|---:|
| `peanuts/games.json` game entries | 163 | 197 |
| `peanuts/release-titles.txt` IDs | 199 | 198 |
| `dm/games/<ID>/` profile directories | 221 | 282 |
| `peanuts/games.tsv` lines | 216 | 215 |

- The community catalog has one community-only game entry: Persona 5 Strikers (`0100801011C3E000`). Preserve it; do not let upstream replacement delete it.
- Community profile-only IDs include `010032C00AC58000` and `0100830004FB6000`; these need explicit classification, not automatic release inclusion.
- L.A. Noire (`0100830004FB6000`) remains experimental and is not to be represented as release-ready merely because a profile directory exists.
- The 35 upstream-only catalog IDs are not equivalent to 35 newly validated game profiles. The profile tree, release list, catalog list, and build assets are separate evidence sets.
- At least one upstream profile/catalog entry is a secondary program ID (`01005EA01C0FC001`, Sonic X Shadow Generations - Sonic Generations); secondary IDs must be interpreted with the generator's owner-title rule, not promoted blindly to separate cards.
- Profile directories may exist without a matching release-title/catalog entry; do not infer shipping support from directory presence.

## 5. Required migration gates

Before changing generated catalog or profile files:

1. Build a per-Title-ID matrix joining release list, TSV row, profile `game.tsv`, README, asset inventory, and existing tests.
2. Classify each ID as release-supported, profile-only, secondary program, experimental, missing evidence, or community-preserved.
3. Preserve community P5S name, metadata, attribution, profile and shader/PSO assets. Keep L.A. Noire explicitly experimental.
4. Resolve README target path and workflow behavior before porting the generator path.
5. Add generator-level tests for source/output consistency, missing and duplicate IDs, secondary program filtering, app-copy parity, and README marker safety.
6. Run `python3 peanuts/scripts/games_catalog.py --check` and the new tests on the exact candidate SHA. Do not claim success before execution.
7. Only then regenerate catalog outputs from the reconciled source files.

## 6. Scope and safety

This checkpoint is documentation only. It does not change `main`, PR20, PR27, game profiles, release lists, generated catalogs, runtime code, signing, or CI policy. PR27 remains Draft; this audit branch remains separate from the release path.
