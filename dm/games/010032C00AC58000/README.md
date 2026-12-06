# Dragon's Dogma: Dark Arisen — profile research notes

Status: research only; not yet a supported or launch-tested Peanuts Native profile.

## Identity from supplied ExeFS

- ACI0 program ID: `010032C00AC58000`
- Base game version shown by the extraction app: `1.0.0`; the app's `Merge update v1.0.1` option was enabled and `v1.0.1` was selected. The user reports extraction is now complete. This records the extraction UI state; the resulting merged ExeFS/RomFS build identity still needs verification.
- ExeFS files supplied: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`
- `main` format: NSO0
- Main NSO build ID: `2cdb9b9d70010e887bc8eab8ce61b025` (remaining bytes in the 32-byte field are zero)

## Still required before a real profile can be authored

- Confirm base-game version and intended update version from installed content metadata.
- RomFS inventory, to identify the correct marker, archive formats, shader data and required package assets.
- Runtime/build testing on device to determine memory settings, module list, shader behavior and launch stability.
- Generate and validate the profile package using the repository's normal profile tooling.

ExeFS alone identifies the executable build and modules; it does not establish RomFS paths, shader coverage, memory requirements, or successful runtime compatibility. Do not add this title to `peanuts/release-titles.txt` or the public supported-games catalog until a complete profile is available and tested.

## RomFS inventory observed from the supplied dump

The user supplied screenshots of the RomFS root and selected directories, plus the `game_main.arc`, `common.arc`, and `title.arc` archives for inspection.

Observed root directories: `movie` (3 items), `rom` (45 items), `sa` (1 item), `sound` (1 item), `system` (7 items), `usershader` (1 item), and `usertexture` (1 item).

Observed shader asset: `usershader/BbsShaderPackage.mfx` (1.69 MB). Observed system environment texture: `system/env/dummy.tex` (192.13 KB).

Observed system subdirectories: `env`, `filter`, `font`, `fullbodyik`, `GUI`, `TexDetail`, and `texture`. The `movie` directory contains `event` (4 items), `title` (2 items), and `fullscreen.rtex` (16 bytes).

The `rom` inventory includes directories such as `enemy`, `event`, `gui`, `h_enemy`, `item_b`, `map`, `npc`, `quest`, `stage`, `voice`, and `wp`; visible archives include `common.arc` (~142.39 MB), `game_main.arc` (~37.70 MB), and `title.arc` (~24.12 MB). The `sound/stream` directory includes `bgm`, `event_bgm`, `event_vo_se`, `npc_base_talk` (285 items), `npc_quest_talk` (68 items), `pwn`, and `quest`.

Archive inspection reported ARC headers and internal asset paths in the supplied `game_main.arc`, `common.arc`, and `title.arc` files. This inventory is evidence of the supplied dump's structure only; it does not establish complete dump integrity or runtime compatibility.

## Remaining validation

- Verify the post-merge extracted ExeFS and RomFS actually correspond to update `1.0.1` (compare the extracted `main` build ID and relevant RomFS metadata against the pre-merge dump).
- Confirm whether this RomFS corresponds to the same application/update build as the supplied ExeFS.
- Run the title on the target Peanuts Native build and record launch/menu/gameplay behavior, crashes, and logs.
- Determine memory/runtime settings empirically; do not infer them from the archive inventory.
- Generate and validate a profile with repository tooling only after the build identity and runtime results are established.

## Post-merge ExeFS check

After the user selected the extraction app's `Merge update v1.0.1` option and reported extraction complete, the newly supplied `main` was inspected. It is an NSO0 file of 16,207,900 bytes with build ID `2cdb9b9d70010e887bc8eab8ce61b025`, identical to the previously supplied `main` build ID. This match alone does not prove or disprove that the update was merged; the executable may be unchanged between base and update. Confirm the resulting update metadata or compare additional extracted files before claiming the merged package is verified.

## User confirmation of post-merge dump

The user confirmed that the currently shown `exefs` and `romfs` folders are from the extraction completed with the extraction app's `Merge update v1.0.1` option enabled. No `version.txt` was present in the shown Dragon's Dogma RomFS `system` directory. The newly supplied `main` still has the same NSO build ID as the earlier file. Therefore the update selection and post-merge extraction are user-confirmed, but the exact merged application version is not independently proven by a version file or changed executable build ID.

## Repository profile workflow discovered

The repository's documented new-title path is the automated survey in `scripts/build_ipa_from_nsp.py`. For a title without a registered `dm/games/<title ID>/game.tsv`, it surveys the user's dump and writes a `<title ID>_survey/survey.md` report (including module build IDs, SDK/engine/API markers, RomFS file manifest, imports, instruction census, and provisional key guesses). It does not create a shipped game profile merely from research notes.

The dump format expected by the tool is a structured folder with `base/` and optional `updates/<decimal version>/`, each containing `exefs/`, `romfs/`, and when available `control/control.nacp`. An update directory's RomFS is expected to be the patched tree as the game sees it. The flattened `exefs/` + `romfs/` folders shown during the phone extraction are useful for inspection, but do not by themselves supply the versioned dump/control metadata needed for a reproducible survey.

## Next reproducible step

Produce or organize the user's own dump into the repository's expected versioned structure, preserving base and update as separate packages where available, then run the survey-only path. Do not add guessed memory constants, shader tables, patch offsets, or a supported-catalog entry from screenshots alone. After survey, follow the repository's bring-up and device-test process before promoting the profile.

## Profile status and next work (2026-12-06)

This directory is research documentation only. No runnable game profile is present yet: this directory currently contains this README, not `game.tsv`, shader tables, or a validated `vk_prewarm.bin`.

The repository's actual profile format is `game.tsv` plus the game's shader tables and, when required, `patches.py` (see `dm/games/game.py`). Do not create guessed profile constants by copying another title's memory or shader settings. Keep this title out of the supported/release catalog until a profile generated from the actual game files passes the repository's validation and device testing.

Next work is to obtain machine-readable metadata from the actual extracted ExeFS/RomFS, establish the exact game build, generate a provisional profile using the repository's profile tooling on its supported development host, then validate shader data and runtime behavior. Screenshots and directory inventories are useful evidence but are not enough to produce a reliable profile. Existing working game profiles, including Persona 5, must remain unchanged.
