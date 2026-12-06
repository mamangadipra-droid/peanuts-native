# L.A. Noire — profile research notes

Status: research only; not yet a supported or launch-tested Peanuts Native profile.

## Identity from supplied ExeFS

- ACI0 program ID: `0100830004FB6000`
- ExeFS files visible in the user's screenshots: `main` (13.60 MB), `main.npdm` (1.44 KB), `rtld` (12.73 KB), `sdk` (2.89 MB), `subsdk0` (5.78 MB), `subsdk1` (769.24 KB), `subsdk2` (66.25 KB)
- `main` format: NSO0
- Main NSO build ID recorded from the supplied dump: `ea92897a5be7ae42838b00eeb7a63415` (remaining bytes in the 32-byte field are zero)

The screenshots confirm the presence and displayed sizes of these seven files. They do not independently verify the binary contents or that all files belong to a particular installed package version.

## Base-only dump confirmed by user

The user confirmed that the available L.A. Noire extraction is the base game only and that no separate update dump is available.

The visible folder structure is:

```text
0100830004FB6000/
  exefs/
    main
    main.npdm
    rtld
    sdk
    subsdk0
    subsdk1
    subsdk2
  romfs/
    final/
      nx/
      version.txt
```

The `romfs/final` directory contains `nx` (shown as 79 items) and `version.txt` (71 bytes). The visible `version.txt` contents are:

```
Date=20170916
Branch=LAN_NX_Stable
Code=ac981736
Data=13819
Patch=0
```

This text is RomFS build metadata; it does not by itself establish the installed application version or prove the absence of separately installed updates. The user's statement confirms that no separate update extraction is currently available.

## RomFS archive inventory observed from screenshots

The visible `nx` entries include:

- `animationsets.big.nx` (61.23 MB)
- `audio.big.nx` (339.32 MB)
- `cases.big.nx` (31.55 MB)
- `cases_1_1.big.nx` (897.27 MB)
- `characters.big.nx` (218.98 MB)
- `da.big.nx` (1.37 GB)
- `dlc.*.big.nx` archive family (several DLC archive names are visible)
- `moviesfirstchunk.big.nx` (285.14 MB)
- `out.wad.nx` (232.26 MB)
- `populated.bd.big.nx` (7.89 GB)
- `populated.lowlodenv.big.nx` (561.49 MB)
- `populated.metasection.bd.big.nx` (3.19 MB)
- `populated.navmesh.dev.big.nx` (398.32 MB)
- `populated.roads.uber.dev.big.nx` (7.82 MB)
- `populated.streamingattrib...big.nx` (partially obscured in the screenshot)
- `props.big.nx` (467.64 MB)
- `props.high.big.nx` (259.02 MB)
- `reftextures_characters.big.nx` (28.25 MB)
- `reftextures_populated.big.nx` (386.04 MB)
- `shopfronts.big.nx` (41.15 MB)
- `ui_streamed_textures.big.nx` (102.79 MB)
- `vehicles.big.nx` (197.73 MB)

Screenshots also show `.marker` and `.offsets.txt` companion files for a number of archives. Some filenames and sizes are partly obscured by the screen edge or floating control; this is a partial visual inventory, not a complete machine-generated manifest. The previously recorded marker byte strings and offset-file details remain observations from the earlier supplied dump notes, not a substitute for a full archive inspection.

## Still required before a real profile can be authored

- Obtain package/application metadata for the base dump to confirm its installed application version and verify that ExeFS and RomFS belong to the same build.
- Generate a complete machine-readable RomFS manifest and module survey from the actual extracted files.
- Inspect module imports/exports, NPDM system-resource flags, SDK/engine/API markers and shader-related assets.
- Run build and runtime testing on the target Peanuts Native build to determine memory settings, module load behavior, shader behavior and launch stability.
- Generate and validate the profile package using the repository's normal profile tooling.

ExeFS and screenshot-based RomFS inventory identify useful inputs for research; they do not establish shader-cache coverage, memory requirements, successful execution, or runtime compatibility. Do not add this title to `peanuts/release-titles.txt` or the public supported-games catalog until a complete profile is available and tested.

## Repository profile workflow discovered

The repository's documented new-title path is the automated survey in `scripts/build_ipa_from_nsp.py`. For a title without a registered `dm/games/<title ID>/game.tsv`, it writes a `<title ID>_survey/survey.md` report rather than building a supported pack. That report is intended to record module build IDs, SDK/engine/API markers, a RomFS file manifest, imports, instruction census, and provisional profile-key guesses.

The survey expects a structured dump with `base/` and optional `updates/<decimal version>/`, each containing `exefs/` and `romfs/` (and, in the console layout, `control/control.nacp`). For this title, only the base extraction is currently available. Do not invent an update version or create an empty update directory as if update data had been supplied.

## Next reproducible step

Preserve the base extraction and place its existing contents under the documented `base/` layout when preparing it for the survey. Run the survey-only path on the supported development Mac:

```sh
python3 scripts/build_ipa_from_nsp.py "<DUMP_ROOT>/0100830004FB6000" --survey-only
```

The expected output is `<DUMP_ROOT>/0100830004FB6000_survey/survey.md`. The current phone screenshots are useful evidence for the README, but cannot replace the full module and file survey. The survey requires access to the actual extracted files in the supported development environment; it cannot be run from screenshots alone.

Do not infer shader tables, memory constants, fixed patch addresses, update versions, or supported status from the partial inventory. Continue to profile bring-up and actual device testing only after the survey report and package identity are available.

## Profile status and next work (2026-12-06)

This directory is research documentation only. No runnable game profile is present yet: this directory currently contains this README, not `game.tsv`, shader tables, or a validated `vk_prewarm.bin`.

The repository's actual profile format is `game.tsv` plus the game's shader tables and, when required, `patches.py` (see `dm/games/game.py`). Do not create guessed profile constants by copying another title's memory or shader settings. Keep this title out of the supported/release catalog until a profile generated from the actual game files passes the repository's validation and device testing.

Next work is to obtain machine-readable metadata from the actual extracted ExeFS/RomFS, establish the exact game build, generate a provisional profile using the repository's profile tooling on its supported development host, then validate shader data and runtime behavior. Screenshots and directory inventories are useful evidence but are not enough to produce a reliable profile. Existing working game profiles, including Persona 5, must remain unchanged.
