# Upstream v0.2.2.1 game-profile intake: 35 catalog additions

Audit target: `igawa6/peanuts-native`, tag `v0.2.2.1-1`, commit `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`.

Local audit branch at checkpoint: `integration/community-main-custom-ui`, parent HEAD `518de45ea87d82704e08830f935cf086d626e275`.

## Scope and method

This checkpoint inspects the 35 upstream-only Title IDs previously identified in `peanuts/games.json`. For each ID, the upstream `dm/games/<ID>/game.tsv` was fetched directly at the release tag. The upstream `peanuts/games.tsv` and `peanuts/release-titles.txt` were also fetched and compared. This is a profile-input audit, not a full dump/asset or device-validation audit.

All 35 profile TSV files exist at the tag. Their existence does not prove that a user's local dump contains the matching ExeFS/RomFS or that the profile works on the user's device.

## Per-ID intake

| Title ID | Game | Profile evidence / special handling |
|---|---|---|
| 010008C00B2F2000 | Steven Universe: Save the Light | Unity 2017.4 profile; device-play notes in TSV; provisional shader note. |
| 0100599012F08000 | Steven Universe: Unleash the Light | Unity 2020.3 profile; measured memory behavior described; crash boundary and safer pool documented. |
| 010012301932A000 | Melatonin | Unity 2021.3 profile; explicitly provisional and survey-derived; memory failure behavior documented. |
| 010032B01C6F2000 | DreadOut 2 | UE4 profile; memory values described as survey-derived, not device measured. |
| 01003DC0144B6000 | Outer Wilds | Unity 2019.4; two build versions and version-specific FPS locks; rendering recommendation tied to a documented pipeline issue. |
| 010073700E412000 | Doraemon Story of Seasons | Profile TSV gives build, modules, memory charge and shader split; no device-validation claim in TSV. |
| 01009B50139A8000 | Doraemon Story of Seasons: Friends of the Great Kingdom | Profile TSV gives build, 39-bit address-space settings and 30/60 pacing; no device-validation claim in TSV. |
| 0100ED400EEC2000 | Story of Seasons: Friends of Mineral Town | Profile TSV gives build, modules and memory settings; no device-validation claim in TSV. |
| 0100D7000C2C6000 | Katamari Damacy REROLL | Profile TSV includes measured module charge and memory settings. |
| 010089D018D18000 | We Love Katamari REROLL + Royal Reverie | Two build versions; larger alias region justified in profile comments. |
| 0100BDF0197C8000 | Once Upon a Katamari | Profile TSV provides update/build and memory configuration. |
| 0100D2D009028000 | INSIDE | Two builds; memory is explicitly survey-estimated; depth mode documented. |
| 0100DA801624E000 | TUNIC | Profile comments describe Mac/Android play and measured memory/pacing observations; standard allocator cap and depth mode are material. |
| 0100DBF01000A000 | Burnout Paradise Remastered | Base build profile; memory settings and broad shader archive mapping. |
| 0100B36008F90000 | INAZUMA ELEVEN: Victory Road | Update 7.0.0 profile; explicit base-game limitation; UE/engine-specific memory and FPSLocker rows; code-bearing row must retain trust boundary. |
| 01005EA01C0FC000 | SONIC X SHADOW GENERATIONS | Program 0 profile; game selection launches a second program. Profile contains FPSLocker memory target row. |
| 01007E301AA90000 | Professor Layton and the New World of Steam | Unreal Engine 5.8.1 profile; survey-derived memory layout; 30 fps default and 60 offered, with measured limitations noted. |
| 0100D560102C8000 | BioShock Infinite: The Complete Edition | UE3 profile; memory charge and shader-cache split. |
| 01007820196A6000 | Red Dead Redemption | RAGE profile; memory values described as guesses pending measurement; Qualcomm old-driver push-descriptor workaround. |
| 0100CBF022E18000 | NBA 2K26 | Two builds; extensive frame-lock rows and multiple `option_patch` code edits for offline MyCAREER. Must be treated as signed/trusted code-bearing content, never as ordinary unsigned kit data. |
| 010006E0230AC000 | Tales of Eternia Remastered | Unity 6 profile; plugin NRO is loaded by the game and packer must collect/rewrite it; driver-specific rendering workaround. |
| 01009970122E4000 | Borderlands 3 Ultimate Edition | UE4.20 profile; UE allocator/region rewrite assumptions and texture-pool setting are material. |
| 010090C022978001 | Kingdom Hearts Final Mix | Program 1 of collection 010090C022978000; guest Vulkan/SPIR-V path, not NVN; README records device play on both drivers, but program 0 RomFS is also required. |
| 010090C022978003 | Kingdom Hearts II Final Mix | Program 3 of collection 010090C022978000; guest Vulkan/SPIR-V path, not NVN; README records device play on both drivers, but program 0 RomFS is also required. |
| 01002EF01A316000 | Brotato | Godot 3.6.1/NVN; profile says survey-derived then checked on device. |
| 0100BC60099FE000 | Iconoclasts | Own engine; Android-specific keys; profile comments describe measured heap/memory behavior. |
| 010027F017B12000 | Inscryption | Unity 2019.4 profile; survey/profile_guess-derived. |
| 0100B1F023E08000 | Is This Seat Taken? | Unity 2022.3 profile; survey/profile_guess-derived. |
| 010073401175E000 | Crash Bandicoot 4: It's About Time | UE4 profile explicitly marked provisional. |
| 010076801929A000 | Story of Seasons - A Wonderful Life | Android runtime/shader profile for tested update 1.0.2; memory settings included. |
| 010061D00DB74000 | Ori and the Blind Forest: Definitive Edition | Unity 2018.4; profile comments include long device sessions and memory observations. |
| 0100BDE00862A000 | Mario Tennis Aces | Peanuts-native profile; shader inventory and memory layout described; contributor attribution in games.tsv. |
| 0100E870163CA000 | Batman: Arkham Asylum | UE3 profile; measured boot/memory and FPS behavior described in TSV. |
| 010047000E9AA000 | AO Tennis 2 | Big Ant engine; profile comments give measured peak PSS on AYN Thor. |
| 0100E21011446000 | Monster Hunter Stories 2: Wings of Ruin | Two update builds; measured PSS on both driver families and baseline flag; memory charge adjusted for module size. |

## Secondary-program identities: do not flatten into independent games

- `01005EA01C0FC001` is Sonic Generations, program 1 of the parent application `01005EA01C0FC000` (SONIC X SHADOW GENERATIONS). Its own `game.tsv` explicitly says program 0 launches program 1 and the importer represents it as application Title ID + 1. The release list includes both IDs; the catalog has a distinct secondary-program row. Preserve the parent/child relationship in catalog generation and launch/import logic.
- `010090C022978001` and `010090C022978003` are Kingdom Hearts programs 1 and 3 in collection `010090C022978000`. Their READMEs say the collection menu is program 0, has a different main build, and its RomFS is required beside each member. Both members use guest Vulkan/SPIR-V, not the NVN shader pipeline. The release list/catalog include the member IDs; do not invent a standalone parent profile where no parent `game.tsv` exists at the inspected path.

## Release/catalog evidence

- Upstream `peanuts/games.tsv` has 35 newly added catalog rows at release marker `0.2.0`; contributor attribution is present for many rows and must be retained.
- `peanuts/release-titles.txt` includes the 35 catalog IDs plus the Sonic secondary program ID `01005EA01C0FC001`. The release list also includes other community catalog IDs not in this 35-ID intake.
- `01005EA01C0FC001` is a separate program row after its parent in `games.tsv`, but its profile must remain associated with the parent application.
- Kingdom Hearts program IDs `010090C022978001` and `...003` are separate program profiles with parent collection dependency documented in their READMEs.
- The source TSV comments explicitly state that `games_catalog.py` combines release list, profile TSV, and games.tsv; generated JSON/README are outputs, not independent sources of truth.

## Migration risks / required gates

1. Do not equate “profile TSV exists” with “tested/compatible”. Retain provisional, survey-derived, device-tested, and open-issue status distinctly.
2. Preserve exact build IDs and update/package version rows. A profile update may require matching game dump content; do not silently substitute a base build.
3. Treat `option_patch`, `fpslocker`, `fps_lock`, and other code-address rows as executable/code-bearing metadata. They require the established signed/trusted profile boundary and build-ID matching. In particular NBA 2K26 contains 23 code-word patch rows per build for offline MyCAREER; this cannot enter an unsigned data-only kit path.
4. Keep engine-specific paths intact: UE allocator/region transforms, plugin NRO collection, guest Vulkan/SPIR-V, Godot NVN, Unity shader extraction, and per-driver workarounds are not interchangeable.
5. Preserve contributor attribution from `peanuts/games.tsv`.
6. Before enabling any profile locally, verify the matching dump's Title ID/program ID, module build IDs, package/update, required companion program/RomFS, generated pack, and runtime logs on supported Android drivers.
7. Next audit step: classify the remaining upstream-only profile directories (including profile-only/non-catalog directories) against the release list and complete tree inventory; then reconcile community-only profiles and validate generator invariants with fixtures.

## Explicit non-claims

- This checkpoint does not establish that all required game payloads/assets are present in a local checkout.
- It does not establish runtime compatibility for all 35 profiles.
- It does not approve unsigned code-bearing kit content.
- No production catalog, game profile, Android source, native source, or CI workflow was changed by this checkpoint.
