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



## L.A. Noire: next data handoff (2026-12-06)

### Confirmed evidence now available

- ExeFS ZIP was verified: ACI0 program ID `0100830004FB6000`, six NSO modules and valid decompressed segment hashes.
- The supplied RomFS `version.txt` says `Date=20170916`, `Branch=LAN_NX_Stable`, `Code=ac981736`, `Data=13819`, `Patch=0`.
- The user confirmed that only the base extraction is available; no separate update dump is available.
- 26 RomFS archive marker/index pairs were supplied and checked. The 26 offsets indexes contain 61,771 structurally valid records. The two props archive payloads and their indexes were separately checked.
- The six phone screenshots document the `romfs/final/nx` archive filenames and visible sizes.

### Why these files do not yet create a profile

The offsets indexes map positions to asset paths inside proprietary `.big.nx` archives. They do not contain the actual archive payloads, complete extracted RomFS file bytes, or first-32-byte file signatures. The profile survey's `romfs_manifest.tsv` must be generated by reading every real file in the extracted RomFS tree, writing its path, exact size and first 32 bytes. The survey also parses the actual NSO modules and NPDM, runs instruction census and imports-vs-host-hooks checks, and uses these facts to produce provisional profile-key guesses.

The profile's memory values are not all statically inferred: rewritten-module size is used for `mem_used`; a virtual-address-memory profile that sets a heap requires the heap check, and address-region behavior requires a runtime region check. Shader configuration is derived by inspecting actual extracted RomFS and executable data; the actual shader tables/library are generated from extracted shader sources and validated by the repository shader tools. Asset names and offsets alone cannot determine those tables.

### Correct handoff using the existing phone extraction

The user does not need to upload another multi-GB archive set. Keep the extracted directory unchanged and preserve this layout (the title ID folder name is significant):

```text
<DUMP_ROOT>/0100830004FB6000/
  base/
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

For this title, do not create an `updates/` directory or invent an update version: the user has only the base extraction.

The repository's current automated survey command is:

```sh
python3 scripts/build_ipa_from_nsp.py "<DUMP_ROOT>/0100830004FB6000" --survey-only
```

It must run on the repository's supported development Mac environment (see script requirements); this is not a tested Termux/Android command. It writes `<DUMP_ROOT>/0100830004FB6000_survey/survey.md`, a machine-readable RomFS manifest, copied ExeFS modules, module census and import analysis. Only after reviewing that report should the provisional-profile and shader build stages proceed.

### Explicit guardrails

- Do not create a guessed or placeholder `game.tsv`, shader map, shader groups, memory value, package version or patch offset.
- Do not add L.A. Noire to `peanuts/release-titles.txt` or Android `nxGames` until the game has a valid `game.tsv`, build rows, `shader_map.tsv`, all profile checks and actual device launch/gameplay validation.
- Keep proprietary game archive payloads out of Git history.
- Preserve the verified working Persona 5 and Persona 5 Strikers profiles/catalog entries.

## L.A. Noire: generate a compact RomFS manifest on Android

When the extracted RomFS tree is already on an Android device, the user need not upload the multi-GB archives. The standard-library-only helper `scripts/romfs_manifest.py` reads each regular file's relative path, exact size and first 32 bytes, and writes the same three-column TSV consumed by `dm/games/profile_guess.py`. It does not copy the game assets or upload anything.

### Termux setup and mirror recovery (F-Droid installation)

The F-Droid build of Termux can run this helper. A failure to reach `termux.net` is a repository/network problem, not a fault in the RomFS script. Do not run `pkg install python` until `pkg update` can download repository metadata successfully.

If `termux-change-repo` returns `command not found`, the optional mirror-selection utility is not installed. First inspect the configured repository without changing it:

```sh
cat $PREFIX/etc/apt/sources.list
```

Also check whether the repository configuration has additional source files:

```sh
ls $PREFIX/etc/apt/sources.list.d
```

Do not overwrite repository files with an unverified mirror URL. A timeout may also be caused by the current mobile network, VPN, Private DNS or carrier filtering. Try another connection (for example Wi-Fi instead of mobile data), then retry `pkg update`. If it still fails, share the output of the two inspection commands so the correct repository entry can be identified before making a change.

After repository metadata downloads successfully, run:

```sh
pkg install python curl -y
```

### Generate the manifest

After granting storage access and replacing the example path with the actual extracted `romfs` folder (the folder containing `final/`), run:

```sh
python scripts/romfs_manifest.py "/path/to/0100830004FB6000/base/romfs" "/path/to/romfs_manifest.tsv"
```

The output is a small text file. Keep the original RomFS tree unchanged. The report should print the number of files and total bytes scanned. Do not point the script at the `nx/` subfolder alone: the manifest root must include the entire extracted RomFS tree, including `final/version.txt` and `final/nx/`.

This manifest is one input to the survey, not a game profile. The complete survey still needs the actual ExeFS files for module/import analysis and the supported development-host steps for instruction census, provisional profile generation, shader work and runtime checks. Do not add L.A. Noire to the release catalog based on the manifest alone.
