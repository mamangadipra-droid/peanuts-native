# New-game profile survey handoff

This checklist records the reproducible next step for the two research-only Switch 1 titles. It does not claim either game is supported or launch-tested.

## Titles

| Game | Base title ID | Main NSO build ID currently recorded | Current evidence |
|---|---|---|---|
| L.A. Noire | `0100830004FB6000` | `ea92897a5be7ae42838b00eeb7a63415` | User-confirmed base-only extraction; seven ExeFS files and partial RomFS screenshot inventory documented in `dm/games/0100830004FB6000/README.md`; no separate update dump available |
| Dragon's Dogma: Dark Arisen | `010032C00AC58000` | `2cdb9b9d70010e887bc8eab8ce61b025` | ExeFS module names/build ID and partial RomFS inventory in `dm/games/010032C00AC58000/README.md`; supplied game-information page shows version label 1.0.1 |

## Why a complete survey is still needed

The repository's profile generator needs the actual extracted NSO modules, `main.npdm`, and a complete RomFS tree or manifest. Screenshots and selected archive-marker/offset files cannot reproduce module imports/exports, NPDM system-resource flags, a full file manifest, shader coverage, or the measured heap/region behavior. Do not invent `game.tsv` rows for those facts.

## Prepare each user-owned dump

Keep the base game and update separate rather than flattening them:

```text
<DUMP_ROOT>/
  <TITLE_ID>/
    base/
      exefs/
        main
        main.npdm
        rtld
        sdk
        subsdk0
        ...
      romfs/
        ...
    updates/
      <DECIMAL_UPDATE_VERSION>/
        exefs/
          ...
        romfs/
          ...
```

Use the title ID directory matching the game. Keep all modules emitted by the user's own extraction, including modules not yet understood. For Dragon's Dogma, the screenshot's 1.0.1 label is a useful target-version clue; verify the actual update version from the extracted package metadata rather than assuming the screenshot proves the merged dump. For L.A. Noire, the user has confirmed that only the base extraction is currently available and no separate update dump is available. The RomFS `version.txt` fields (`Date=20170916`, `Branch=LAN_NX_Stable`, `Code=ac981736`, `Data=13819`, `Patch=0`) are recorded in the title README; do not treat these fields alone as the installed application version. Keep a copy of the original unmerged base and update dumps when available.

## Run the repository survey

From the repository root on the supported development Mac (see the script's requirements and `scripts/build_ipa_from_nsp.py --help`):

```sh
python3 scripts/build_ipa_from_nsp.py "<DUMP_ROOT>/<TITLE_ID>" --survey-only
```

Run once for each title ID. The expected output is:

```text
<DUMP_ROOT>/<TITLE_ID>_survey/survey.md
```

The report should provide module build IDs, SDK/engine/API markers, RomFS file manifest, imports/exports and provisional profile guesses. Archive the complete survey report for review before converting guesses into a repository profile.

## Profile bring-up gate

Only after reviewing the survey:

1. Confirm the base/update package version and exact module build IDs.
2. Review the inferred module load order and NPDM system-resource value.
3. Verify the RomFS marker and shader source path from the full manifest.
4. Use the script's provisional-profile path outside the repository for a first bring-up.
5. Run the documented heap/address-region checks and inspect the host logs.
6. Boot to menus and gameplay, record failures and missing shaders, then build shader tables and any game-specific patches only from inspected evidence.
7. Create `dm/games/<TITLE_ID>/game.tsv` and update its README with measured settings and test results only after these checks.
8. Run the repository profile tests and the Android build checks. Add the titles to release/supported lists only after the profile is complete and device-tested.

## Current limitation

The actual full dump folders and survey outputs are not present in this repository branch. The L.A. Noire evidence has been expanded with the user's screenshots, but screenshots do not provide the binary modules or a complete file manifest needed by the survey tool. Therefore this checklist can be committed now, but the final `game.tsv` values cannot yet be derived or validated here. Do not create placeholder profiles with guessed memory values, modules, shader groups, package versions, or patch offsets.
