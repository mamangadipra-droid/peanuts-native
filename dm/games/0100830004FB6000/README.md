# L.A. Noire — profile research notes

Status: research only; not yet a supported or launch-tested Peanuts Native profile.

## Identity from supplied ExeFS

- ACI0 program ID: `0100830004FB6000`
- ExeFS files supplied: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, `subsdk2`
- `main` format: NSO0
- Main NSO build ID: `ea92897a5be7ae42838b00eeb7a63415` (remaining bytes in the 32-byte field are zero)

## Still required before a real profile can be authored

- Confirm base-game version and any intended update version from the user's own installed content metadata (for example Control NCA / application metadata).
- RomFS inventory, to identify the correct marker, archive formats, shader data and required package assets.
- Runtime/build testing on device to determine memory settings, module list, shader behavior and launch stability.
- Generate and validate the profile package using the repository's normal profile tooling.

ExeFS alone identifies the executable build and modules; it does not establish RomFS paths, shader coverage, memory requirements, or successful runtime compatibility. Do not add this title to `peanuts/release-titles.txt` or the public supported-games catalog until a complete profile is available and tested.

## RomFS inventory observed from the supplied dump

The user supplied screenshots of the RomFS root and `nx` directory. The root contains `nx` (79 items) and `version.txt` (71 bytes). The visible `version.txt` contents are:

```
Date=20170916
Branch=LAN_NX_Stable
Code=ac981736
Data=13819
Patch=0
```

Observed archive families in `nx` include `animationsets.big.nx`, `audio.big.nx`, `cases.big.nx`, `cases_1_1.big.nx`, `characters.big.nx`, `da.big.nx`, `dlc.*.big.nx`, `moviesfirstchunk.big.nx`, `out.wad.nx`, `populated.bd.big.nx`, `populated.lowlodenv.big.nx`, `populated.metasection.bd.big.nx`, `populated.navmesh.dev.big.nx`, `populated.roads.uber.dev.big.nx`, `props.big.nx`, `props.high.big.nx`, `reftextures_*.big.nx`, `shopfronts.big.nx`, `ui_streamed_textures.big.nx`, and `vehicles.big.nx`.

The supplied `audio.big.nx.marker` was 8 bytes (`0bd5c42e43ca1700`); its offsets text was approximately 573 KB and contained audio chunk paths. The supplied `populated.bd.big.nx.marker` was 8 bytes (`4ed2ff0087d21700`); its offsets text was approximately 1.02 MiB and contained thousands of graphics2, physics, and scenecell entries. This confirms the presence of offset/marker metadata for these archives, not shader-cache coverage or successful execution.

## Supplied GLSL inventory (2026-12-06)

File received: `la_noire_glsl_inventory.tsv`.

The file contains 23 rows with columns `index`, `bytes`, `sha256`, and `stage_hint`. Exactly 4 entries are labelled `vertex` (indices 12, 14, 22, 23); the remaining 19 are `unknown`. The inventory contains no source paths and no shader source bytes.

No original shader files were supplied with this inventory, so the hashes cannot yet be independently recomputed or matched to the game's RomFS. Do not infer that the 19 unknown entries are fragment shaders, and do not fabricate shader source or `shader_map.tsv` rows from hashes alone.

## Remaining validation

- Confirm base-game and update version from installed application metadata; the PR's `1.0.0`/build identity must not be inferred from the RomFS date string alone.
- Confirm the RomFS and ExeFS belong to the same title/update build.
- Obtain the original 23 shader source files or the source archive/path mapping, preserving file names and bytes; recompute each size and SHA-256 and classify all stages.
- Determine the shader format/API and generate the profile's shader tables using repository tooling, not by hand from the inventory.
- Run on the target Peanuts Native build and record launch/menu/gameplay behavior and logs.
- Determine memory/runtime settings empirically.
- Generate and validate a real profile only after build identity and runtime results are established.

## Repository profile workflow discovered

The repository's documented new-title path is the automated survey in `scripts/build_ipa_from_nsp.py`. For a title without a registered `dm/games/<title ID>/game.tsv`, it writes a `<title ID>_survey/survey.md` report rather than building a supported pack. That report is intended to record module build IDs, SDK/engine/API markers, a RomFS file manifest, imports, instruction census, and provisional profile-key guesses.

The dump structure expected by the tool is a versioned folder with `base/` and optional `updates/<decimal version>/`, each containing `exefs/`, `romfs/`, and, in the console layout, `control/control.nacp`. The update's RomFS is the patched tree as the game sees it. The current phone screenshots and selected marker/offset files provide useful inventory evidence, but not the full manifest and module survey needed to build a valid shader/profile package.

## Next reproducible step

Run the survey-only path on a structured dump of the user's own game, keeping base and update versions distinct where available. Then preserve the 23 shader source files and their mapping to the original RomFS/archive locations. Do not add this title to the public game list or create a runnable profile until the survey, shader extraction, profile validation, and device launch tests all pass.

## ExeFS inventory confirmed from user screenshot (2026-12-06)

The user supplied a screenshot of the extracted `exefs` directory for title ID `0100830004FB6000`. The visible entries and displayed sizes were:

| File | Displayed size |
| --- | ---: |
| `main` | 13.60 MB |
| `main.npdm` | 1.44 KB |
| `rtld` | 12.73 KB |
| `sdk` | 2.89 MB |
| `subsdk0` | 5.78 MB |
| `subsdk1` | 769.24 KB |
| `subsdk2` | 66.25 KB |

This matches the previously recorded ExeFS filename inventory. The screenshot verifies the visible filenames and approximate file-manager sizes only; it does not provide the module bytes, hashes, SDK/API classification, shader source code, or build identity for every module. No shader extraction or runtime compatibility is established by this screenshot.

## Current user-provided RomFS and ExeFS evidence boundary

Screenshots show the user's extracted path ending in `romfs/final/nx` with archive families and companion `.marker` / `.offsets.txt` files, and the ExeFS directory listed above. The screenshots are directory listings, not archive contents. They do not establish which archive, if any, contains the 23 shader entries in the supplied TSV. Do not infer shader locations from archive names or sizes. The next reproducible step is to run the repository's survey/extraction tooling against the complete structured dump and inspect actual archive contents and module data; preserve the original files unchanged.
