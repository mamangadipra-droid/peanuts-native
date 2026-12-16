# PR27 game-profile reconciliation against upstream 0.2.2.1

Status: read-only inventory and generator analysis. No game profile, release-title list, catalog, or PR #27 source file was changed.

## Exact checkpoints

- Community PR #27 head: `a203797e5da2e0611588de49f4009a1671c871a0`.
- Upstream main: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.
- Community `peanuts/VERSION`: `0.2.0`.
- Upstream `peanuts/VERSION`: `0.2.2.1`.
- Both recursive Git trees were fetched completely (`truncated=false`): community tree `1c56118f1f7abb8642b4b8342a10855ac0e0d615`, upstream tree `f7c71985713b9222f81e669f52a747939fca70ac`.

## Corrected interpretation of the 35-game gap

The 35 IDs below are **not upstream-only release-title IDs**. All 35 are already present in both versions of `peanuts/release-titles.txt`. The gap is that all 35 have a `dm/games/<ID>/game.tsv` and README in upstream, but neither profile directory nor file exists at the community PR #27 head.

This distinction matters: the release intends to ship these titles in both branches, but the community tree lacks the profile inputs needed to represent them in the generated catalog.

| Title ID | Upstream game |
|---|---|
| `010047000E9AA000` | AO Tennis 2 |
| `0100E870163CA000` | Batman: Arkham Asylum |
| `0100D560102C8000` | BioShock Infinite: The Complete Edition |
| `01009970122E4000` | Borderlands 3 Ultimate Edition |
| `01002EF01A316000` | Brotato |
| `0100DBF01000A000` | Burnout Paradise Remastered |
| `010073401175E000` | Crash Bandicoot 4: It's About Time |
| `010073700E412000` | Doraemon Story of Seasons |
| `01009B50139A8000` | Doraemon Story of Seasons: Friends of the Great Kingdom |
| `010032B01C6F2000` | DreadOut 2 |
| `0100BC60099FE000` | Iconoclasts |
| `0100B36008F90000` | INAZUMA ELEVEN: Victory Road |
| `010027F017B12000` | Inscryption |
| `0100D2D009028000` | INSIDE |
| `0100B1F023E08000` | Is This Seat Taken? |
| `0100D7000C2C6000` | Katamari Damacy REROLL |
| `010090C022978001` | Kingdom Hearts Final Mix |
| `010090C022978003` | Kingdom Hearts II Final Mix |
| `0100BDE00862A000` | Mario Tennis Aces |
| `010012301932A000` | Melatonin |
| `0100E21011446000` | Monster Hunter Stories 2: Wings of Ruin |
| `0100CBF022E18000` | NBA 2K26 |
| `0100BDF0197C8000` | Once Upon a Katamari |
| `010061D00DB74000` | Ori and the Blind Forest: Definitive Edition |
| `01003DC0144B6000` | Outer Wilds |
| `01007E301AA90000` | Professor Layton and the New World of Steam |
| `01007820196A6000` | Red Dead Redemption |
| `01005EA01C0FC000` | SONIC X SHADOW GENERATIONS |
| `010008C00B2F2000` | Steven Universe: Save the Light |
| `0100599012F08000` | Steven Universe: Unleash the Light |
| `010076801929A000` | Story of Seasons: A Wonderful Life |
| `0100ED400EEC2000` | Story of Seasons: Friends of Mineral Town |
| `010006E0230AC000` | Tales of Eternia Remastered |
| `0100DA801624E000` | TUNIC |
| `010089D018D18000` | We Love Katamari REROLL + Royal Reverie |

For all 35 IDs:
- Community tree: no profile directory, no `game.tsv`, no profile README.
- Upstream tree: profile directory, `game.tsv`, and README all exist.
- Upstream `games.json` has a generated record for each, with build metadata.

## Release-title and catalog counts

| Input/output | Community PR #27 | Upstream 0.2.2.1 |
|---|---:|---:|
| `peanuts/release-titles.txt` IDs | 199 | 198 |
| `peanuts/games.json` records | 163 | 197 |
| `peanuts/games.tsv` data rows | 199 | 198 |
| `peanuts/VERSION` | 0.2.0 | 0.2.2.1 |

The only community-only release-title ID is Persona 5 Strikers `0100801011C3E000`; upstream has no release-title ID missing from community. Preserve this community-only title and its provenance.

The generated catalog difference is therefore not a release-title-set delta. It is primarily the result of missing community profile inputs: the community branch has the same 35 shipped IDs but lacks their profile files. The net catalog count difference is 34 because community also has its own Persona 5 Strikers entry.

## Generator root cause confirmed

The two branches' `peanuts/scripts/games_catalog.py` both document and implement the same source-of-truth model:
1. `peanuts/release-titles.txt` determines which games ship.
2. `dm/games/<Title ID>/game.tsv` provides profile name, build rows, Android build allow-list and package version.
3. `peanuts/games.tsv` provides display order/name, companion status, provenance/contributors and aliases.
4. The generator warns and **omits** a shipped title from `games.json` when its `game.tsv` profile is missing.

Relevant generator blobs:
- Community: `peanuts/scripts/games_catalog.py` `79bc71f604cd682e185e0cf061edd39c54ecbef3`.
- Upstream: `peanuts/scripts/games_catalog.py` `29f99d654a8785b7895ac55fefa40e89c9f5c9bf`.

Therefore, do not hand-edit `games.json`. The actual reconciliation work is to review and selectively port each missing profile directory (and any referenced assets/patches/evidence), then regenerate catalog outputs using the community generator after confirming its intended compatibility with the updated inputs.

## Selection and preservation rules

- Do not bulk-copy all 35 profiles solely because they exist upstream.
- Review each profile's `game.tsv`, README evidence, referenced assets/patches, build IDs and Android build allow-list; check profile-specific engine requirements and any parent/secondary-program relationship.
- For profiles selected for adoption, preserve attribution and provenance from `peanuts/games.tsv` / upstream README as appropriate.
- Keep the Sonic X Shadow Generations parent/child relationship intact: parent `01005EA01C0FC000`, child `01005EA01C0FC001`; do not treat the child as a standalone title card.
- Keep Kingdom Hearts program IDs `010090C022978001` and `010090C022978003` associated with the correct collection/parent semantics; inspect the full family before selecting.
- Continue to keep L.A. Noire `0100830004FB6000` and Dragon's Dogma `010032C00AC58000` experimental only, excluded from supported release claims.
- Preserve Persona 5 Strikers `0100801011C3E000` as community-only and do not drop it merely to match upstream.

## Next required validation

1. Read all 35 upstream `game.tsv` and README files; record build rows, Android allow-lists, package versions, parent/child semantics, patch/assets and evidence.
2. Classify each as adopt, adapt, defer, or reject with a per-title reason.
3. Inspect differences in the corresponding game profile directories that already exist in community, especially shared engine/profile conventions.
4. Port only selected complete profiles with required supporting assets and provenance.
5. Run the generator without `--refresh` in a controlled local checkout and review every diff; `--refresh` is network-backed and must not be run casually.
6. Run catalog `--check`, profile-specific tests, and Android build/tests on the exact candidate SHA.
7. Reconcile README and release catalog outputs, while keeping PR #27 Draft until all required CI gates pass.

## Non-actions

No files under `dm/games/`, `peanuts/games.json`, `peanuts/games.tsv`, `peanuts/release-titles.txt`, PR #27 head, PR #20, or `main` were modified by this audit. No profiles were promoted and no compatibility claim is made.
