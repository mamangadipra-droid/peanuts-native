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


## Binary ExeFS verification from uploaded archive (2026-12-06)

The uploaded `exefs.zip` was opened and its ZIP CRC test passed. It contains exactly these seven files under `exefs/`:

| File | Size (bytes) | NSO build ID (first 16 bytes) | SHA-256 |
|---|---:|---|---|
| `main` | 14,270,938 | `ea92897a5be7ae42838b00eeb7a63415` | `273098cca28d11e5968706abba55028bb7df5b6c0faec9656113956da9a9d726` |
| `rtld` | 13,040 | `9d59969f4f93db2ffea727e959f69990` | `fd8af11826930f419f0a38e1b61535ad1d5d9db8cff83ebb2fd895f694734000` |
| `sdk` | 3,034,895 | `69eb4c1f08de11d8f4e9bbfb596b8472` | `e4035096421b3cf6b370647759e0d37eec12113054273324d682e4008e90153a` |
| `subsdk0` | 6,068,179 | `c088cd66c9ca894455dbb31cb9ecb92d` | `6a8dd0e3d62aae681f9564497c4d8e9a12b4269d96ef8d7deb7839c7bf54140d` |
| `subsdk1` | 787,705 | `307c150782376a71627df9307a618005` | `a8b12cabb2922cd9b72b7d0b8600c35b688829cd7b79afe0ac754053ee201211` |
| `subsdk2` | 67,846 | `46359884e57ca335974c8c2c3bec549f` | `6219a18922035f851e182bcfe4999d9f0f85d0c27fe5ee82220d22ae609f9f0b` |

The extracted `main.npdm` is 1,476 bytes, has `META` and `ACI0` headers, and its ACI0 program ID decodes to `0100830004FB6000`. All six executable modules have `NSO0` headers. The 16-byte `main` build ID matches the previously recorded value; this archive inspection now verifies the binary bytes and module IDs, not just screenshot-reported filenames and sizes.

This verifies the supplied ExeFS set and its internal program ID. It does **not** prove the exact installed package/update version, establish that the available RomFS is from the same build, or produce a working Peanuts Native profile. The ZIP contains no RomFS. Next required input is the corresponding machine-readable RomFS tree/manifest (or the actual extracted RomFS archive set); keep the title research-only until profile generation and device tests pass. The game binaries themselves are not committed to this repository.


### NSO segment integrity check

The six NSO modules were also parsed using the repository's NSO header layout. Each module has three compressed segments (text, ro, data); all 18 segments decompressed to their declared sizes and each decompressed segment's SHA-256 matched the corresponding digest stored in the NSO header. The observed BSS sizes are:

| Module | BSS bytes | Segment checks |
|---|---:|---:|
| `main` | 7,499,104 | 3/3 passed |
| `rtld` | 3,128 | 3/3 passed |
| `sdk` | 678,496 | 3/3 passed |
| `subsdk0` | 11,848 | 3/3 passed |
| `subsdk1` | 151,088 | 3/3 passed |
| `subsdk2` | 5,640 | 3/3 passed |

This is a successful file-integrity check, not a runtime test or a profile validation.


### RomFS version metadata supplied separately (2026-12-06)

The user supplied the text file from `romfs/final/version.txt`. Its complete contents are:

```text
Date=20170916
Branch=LAN_NX_Stable
Code=ac981736
Data=13819
Patch=0
```

This matches the metadata previously transcribed from the user's screenshot. It is RomFS build metadata only; it does not identify the installed application/package version, verify an update package version, or independently prove that this RomFS belongs to the same extraction/build as the verified ExeFS. Keep the title research-only until a machine-readable RomFS manifest and profile/runtime validation are available.


### RomFS archive inventory from six supplied screenshots (2026-12-06)

The user supplied six sequential screenshots of `romfs/final/nx`. The following filenames and displayed sizes are legible. This is a partial visual inventory, not a machine-readable directory listing; the screenshots do not expose the archive contents.

| Archive | Displayed size |
|---|---:|
| `animationsets.big.nx` | 61.23 MB |
| `audio.big.nx` | 339.32 MB |
| `cases.big.nx` | 31.55 MB |
| `cases_1_1.big.nx` | 897.27 MB |
| `characters.big.nx` | 218.98 MB |
| `da.big.nx` | 1.37 GB |
| `dlc.dlc1.big.nx` | 275.63 MB |
| `dlc.dlc5.big.nx` | 666.07 KB |
| `dlc.dlc6.big.nx` | 562.91 KB |
| `dlc.dlc7.big.nx` | 85.00 B (displayed) |
| `dlc.dlc8.big.nx` | 842.62 KB |
| `dlc.dlc9.big.nx` | 248.38 MB |
| `moviesfirstchunk.big.nx` | 285.14 MB |
| `out.wad.nx` | 232.26 MB |
| `populated.bd.big.nx` | 7.89 GB |
| `populated.lowlodenv.big.nx` | 561.49 MB |
| `populated.metasection.bd.big.nx` | 3.19 MB |
| `populated.navmesh.dev.big.nx` | 398.32 MB |
| `populated.roads.uber.dev.big.nx` | 7.82 MB |
| `populated.streamingattributes.dev.big.nx` | 70.01 MB |
| `props.big.nx` | 467.64 MB |
| `props.high.big.nx` | 259.02 MB |
| `reftextures_characters.big.nx` | 28.25 MB |
| `reftextures_populated.big.nx` | 386.04 MB |
| `shopfronts.big.nx` | 41.15 MB |
| `ui_streamed_textures.big.nx` | 102.79 MB |
| `vehicles.big.nx` | 197.73 MB |

The screenshots also show companion `.marker` files (displayed as 8.00 B) and `.offsets.txt` files for the visible archives. Examples of the displayed offsets-file sizes include `audio.big.nx.offsets.txt` (573.26 KB), `characters.big.nx.offsets.txt` (101.80 KB), `da.big.nx.offsets.txt` (813.77 KB), and `reftextures_populated.big.nx.offsets.txt` (1.82 MB). Several small DLC archives are shown with very small offsets files. Some rows are clipped or partially obscured, so their omitted sizes/names are not inferred here.

The folder label in the screenshots ends in `FB6000] (2)/romfs/final`, consistent with the earlier L.A. Noire extraction folder; the screenshots alone do not cryptographically establish the folder's title ID or its pairing with the verified ExeFS.

This gives us useful evidence about the archive layout and candidate asset containers, but not the contents needed for shader/module analysis. Next input should be the actual RomFS archive files or an app-generated text manifest including every path, size and archive marker/offset data. Do not upload all multi-gigabyte archives at once; start with a complete machine-readable listing/manifest and selected small metadata files, then choose archives for deeper inspection. Do not generate or ship a profile from screenshot filenames alone.


### props.high.big.nx offsets inventory supplied (2026-12-06)

The user supplied `props.high.big.nx.offsets.txt`, a text index containing byte offsets and internal asset paths for `intermediate/chunks/props/...` entries. The visible beginning includes burnt props, animated props, blood effects, case props, clues, bonus novels/badges/film reels, and other prop assets. It is an offsets/path index for the high-detail props archive, not the `props.high.big.nx` archive payload itself.

This file is useful as a machine-readable asset-path inventory and can help map asset names to archive positions. It does not expose the asset bytes, shader binaries/cache, executable module imports, NPDM settings, or application profile parameters. Therefore it is additional RomFS metadata evidence, but it does not complete the RomFS survey or justify creating `game.tsv`, shader tables, memory values, or a supported-game entry. Keep L.A. Noire research-only. Continue by collecting the remaining complete archive indexes/markers or, preferably, a full RomFS manifest and selected actual archive payloads for format-aware inspection.



### Detailed analysis: supplied props.high.big.nx.offsets.txt (2026-12-06)

The supplied file is 93,860 bytes and contains 985 non-empty lines. All 985 lines match the observed three-column text format (decimal offset, empty middle field, internal asset path). The parsed offsets are unique and the paths are unique; no malformed lines or duplicate offsets were found in this file.

Observed range:
- First record: offset 0 — `intermediate/chunks/props/arson/inspectable/torch_01_burnt.high_lod.chunk.nx`
- Last record: offset 271,450,112 — `intermediate/chunks/props/telephones/residential_wall_phone.high_lod.chunk.nx`
- The highest recorded offset is 271,450,112 bytes (approximately 258.7 MiB). This is a record position, not a measured archive size or a verified asset length.

Entries by top-level category under `intermediate/chunks/props/`:
| Category | Entries |
|---|---:|
| `clues` | 538 |
| `inspectable_props` | 301 |
| `bonus_film_reels` | 51 |
| `blood` | 37 |
| `arson` | 20 |
| `telephones` | 9 |
| `bonus_novels` | 8 |
| `case_props` | 6 |
| Other named categories | 15 |
| **Total** | **985** |

The index therefore contains 839 clue/inspectable-prop paths combined, plus bonus media, blood effects, arson evidence, telephones, and other props. Examples include case clues and documents, film reels, medical/office/kitchen objects, tools, phones, and environmental props. These are path/name classifications only; the file does not decode or verify the referenced assets.

Interpretation and limitations:
- The offset values provide positions associated with entries in the `props.high.big.nx` archive index. Because this text file has no asset lengths or payload bytes, the offsets alone cannot reconstruct or validate the archive contents.
- This is not a shader cache, GPU pipeline database, executable module table, or `game.tsv` profile.
- The listing does not prove that the archive belongs to the exact same application build as the supplied ExeFS; package/build pairing still needs verification.
- Do not infer RAM limits, module load order, FPS patches, shader groups, or launch compatibility from these asset paths.

This is stronger evidence than the previous screenshot-only inventory: it is a complete, machine-readable path/offset listing for this one archive, with 985 unique entries. It remains only one archive's index, not a complete RomFS manifest or the actual archive payload. L.A. Noire remains research-only and must not be promoted to the supported catalog until the real profile is generated, validated, and device-tested.

### props archives and offset indexes verified (2026-12-06)

The user supplied both binary props archives, their 8-byte marker files and their offset/path indexes. The archive bytes and indexes were checked locally; no binary payload was committed to the repository.

| File | Archive size (bytes) | Marker bytes | Index entries | Offset range |
|---|---:|---|---:|---:|
| `props.big.nx` | 490,363,732 | `56a8e20be7cb1700` | 5,606 | 0–490,098,688 |
| `props.high.big.nx` | 271,604,320 | `791967179fcb1700` | 985 | 0–271,450,112 |

Both indexes use the form decimal byte offset, empty middle column, internal asset path. In each index, offsets are strictly increasing and unique; asset paths are unique; every offset is within the corresponding archive's byte size. The final indexed offset is below the end of its archive (the remaining tail is 265,044 bytes for `props.big.nx` and 154,208 bytes for `props.high.big.nx`).

The names show that these are two separate L.A. Noire prop-asset collections: the normal-LOD index has 5,606 paths and the high-LOD index has 985 paths. Examples in the high-LOD index include clues, inspectable props, bonus film reels/novels, blood effects and telephones; the normal-LOD index includes environmental props, trees, signs, barriers, clues and weapons.

This is a successful structural consistency check of the supplied files and a useful expansion of the RomFS asset-path evidence. It does not decode each chunk, establish the complete RomFS file manifest, inspect executable module imports or NPDM settings, establish shader coverage, or produce runtime/memory/profile measurements. The marker bytes are recorded as supplied; no independent game-build pairing has been established from these two archives alone.

Do not add these indexes or archives as a supported-game profile. Keep the binary archives out of Git history; the README records the reproducible evidence without adding hundreds of megabytes of proprietary game data. L.A. Noire remains research-only pending the complete base/update package manifest, survey report, generated provisional profile and device validation.



### Complete RomFS archive indexes and markers received (2026-12-06; re-upload verified)

The re-uploaded `nx.zip` was opened and its ZIP CRC test passed. It contains 52 files: 26 `.marker` files and 26 corresponding `.offsets.txt` indexes. All marker files are exactly 8 bytes. Every marker has a corresponding offsets index and every offsets index has a corresponding marker. The archive also contains the two props marker/index pairs previously supplied separately; those repeated names are harmless and do not change the earlier binary archive checks.

All 26 offsets files were parsed using the actual three-column format:

```text
<byte offset> : <optional packed/source path> : <asset path>
```

Validation results:
- 61,771 non-empty records parsed across 26 indexes.
- 0 malformed records.
- All byte offsets are strictly increasing within their respective index.
- No duplicate offsets were found within any index.
- No duplicate third-column asset paths were found within any index.
- Marker/index pair coverage is complete for all 26 archive families.

The newly machine-readable coverage includes animationsets, audio, cases, cases_1_1, characters, da, DLC 1/5/6/7/8/9, moviesfirstchunk, populated.bd, populated.lowlodenv, populated.metasection.bd, populated.navmesh.dev, populated.roads.uber.dev, populated.streamingattributes.dev, props, props.high, reftextures_characters, reftextures_populated, shopfronts, ui_streamed_textures, and vehicles.

Selected index record counts:
| Index | Records |
|---|---:|
| animationsets | 677 |
| audio | 5,167 |
| cases | 73 |
| cases_1_1 | 4,684 |
| characters | 1,068 |
| da | 6,897 |
| populated.bd | 7,722 |
| populated.lowlodenv | 5,486 |
| populated.navmesh.dev | 2,140 |
| populated.streamingattributes.dev | 5,280 |
| props | 5,606 |
| props.high | 985 |
| reftextures_characters | 1,008 |
| reftextures_populated | 9,641 |
| shopfronts | 664 |
| ui_streamed_textures | 1,493 |
| vehicles | 122 |

Interpretation: these indexes provide a large and structurally consistent asset path/offset inventory. Some indexes expose both a packed/source path and a runtime asset path. This is useful for targeted archive inspection and understanding asset organization, but the offsets do not contain the asset payload bytes, lengths, decoded resource contents, shader binaries, complete RomFS filesystem file headers, or game runtime memory measurements. The ZIP does not replace a full RomFS manifest or the profile survey.

No L.A. Noire `game.tsv`, shader tables, memory settings, or runtime compatibility claims are created from these indexes alone. Keep the game research-only until the actual survey/profile is generated and validated, shaders are prepared, and launch plus gameplay are tested on the target Android APK. Preserve the already working Persona 5 and Persona 5 Strikers profiles. Do not commit the proprietary game archives.


## Experimental profile stub (2026-12-06)

An empty `shader_map.tsv` research placeholder was added on the PR branch at the user's request. An initial `game.tsv` identity stub was removed after CI showed that the profile loader discovers every `game.tsv` and requires real module/build fields. L.A. Noire remains a research-only folder with no `game.tsv`; it is **not a supported or runnable profile**: no build row, module list, memory constants, shader entries, or `vk_prewarm.bin` seed has been fabricated. In this repository `profile.bin` is not the game-profile format; `vk_prewarm.bin` is a Vulkan pipeline prewarm seed generated from device `.keys` captures, not from RomFS offset indexes. Android packaging requires a real build row and shader map, so L.A. Noire remains excluded from `peanuts/release-titles.txt` and `nxGames`. The stub makes the game's identity folder explicit while research continues; it must not be selected for a playability test yet.

## ExeFS verification and next RomFS handoff (2026-12-06)

The user has now uploaded `exefs.zip` directly. The archive was opened and its ZIP CRC test passed. It contains exactly the seven expected files under `exefs/`: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, and `subsdk2`. All six executable modules have NSO0 headers. Their three compressed segments each decompressed to the declared sizes and matched the SHA-256 hashes in the NSO headers (18/18 segment checks). The ACI0 program ID in `main.npdm` is `0100830004FB6000`, and the main module build ID is `ea92897a5be7ae42838b00eeb7a63415`. This is verified ExeFS binary integrity and title identity evidence; it is not a profile or runtime compatibility result.

The RomFS evidence already on hand consists of the base game's `version.txt`, six inventory screenshots, 26 marker/index pairs in `nx.zip` (61,771 structurally valid asset path/offset records), and the two separately inspected props archives. This remains useful but is not equivalent to the full RomFS filesystem tree or the survey's `romfs_manifest.tsv`: the index files do not contain the actual payload bytes or first 32 bytes of every file, and do not establish shader coverage.

**Next technical step:** obtain a machine-readable listing of the extracted RomFS tree with each file's relative path, exact byte size, and first 32 bytes, and run the repository's `scripts/build_ipa_from_nsp.py --survey-only` using the supported development host. Preserve the base-only status; do not invent an update package. If the full tree can be processed locally, the manifest/report can be much smaller than uploading all multi-GB archives. The survey still needs the actual files available to its tooling; an offsets index alone cannot generate it.

Until the survey, provisional profile, shader generation, CI validation, and target-device launch/gameplay tests pass, keep L.A. Noire out of the release titles and Android `nxGames`. Do not fabricate `game.tsv` values or shader entries. Preserve Persona 5 and Persona 5 Strikers unchanged. Keep proprietary game archive payloads out of Git history.


## Full RomFS manifest generated and validated on Android (2026-12-06)

The user generated and supplied `romfs_manifest.tsv` from the extracted base RomFS on Android using the repository helper `scripts/romfs_manifest.py`. Termux reported:

- 80 regular files scanned.
- 15,317,863,212 total file bytes.
- Output path on the user's device: `/storage/emulated/0/Download/romfs_manifest.tsv`.

The submitted TSV is 7,316 bytes, has the exact header `# path\tsize\tfirst_32_bytes_hex`, and contains 80 data rows. A local validation of the submitted file found:

- 80 rows; 80 unique relative paths; no duplicate paths.
- All rows have exactly three tab-separated fields.
- All size fields are non-negative decimal integers.
- Every header field is valid hexadecimal and contains exactly the number of bytes the helper can read: `min(file_size, 32)`.
- 26 `.marker` files are 8 bytes each, so their header fields correctly contain 8 bytes (16 hex characters), not 32 bytes.
- File-type counts: 27 `.nx` files, 26 `.marker` files, and 27 `.txt` files (26 offset indexes plus `version.txt`).
- Total of the 80 recorded sizes is exactly 15,317,863,212 bytes, matching the Termux output.

All paths begin with `final/`: one `final/version.txt` entry and 79 entries below `final/nx/`. The first 32 bytes of `version.txt` match the separately supplied build metadata prefix. This is a complete filesystem listing for the user's currently extracted RomFS tree, not merely the earlier screenshot and archive-index inventory.

### What this proves and what it does not

The manifest is valid input for `dm/games/profile_guess.py`'s RomFS reader. It provides path, exact size and file-header bytes for all 80 files. It also establishes that the extracted tree the user scanned contains 15,317,863,212 bytes, including the large proprietary archive payloads.

It does **not** decode the proprietary `.big.nx` payloads. The 26 marker files and 26 offset-index files are metadata companions, not shader binaries or decoded asset contents. The manifest alone cannot establish shader coverage, module load behavior, memory/heap values, patch offsets, successful launch or runtime compatibility. The file is not committed to Git; only the derived validation results are recorded here.

### Next static profile analysis

The repository's `dm/games/profile_guess.py` accepts exactly an ExeFS directory and a RomFS manifest as its two inputs. This is a static probe: it reads the actual NSO modules and NPDM, extracts dynamic imports/exports and SDK/engine/API markers, and prints provisional module/memory/shader-related profile-key guesses. It is distinct from the complete `scripts/build_ipa_from_nsp.py --survey-only` workflow, which requires the supported Mac development environment and additional dependencies.

The user has Python 3.14 on Android and the extracted `exefs/` and `romfs_manifest.tsv` in shared storage. The static probe can be attempted on-device by fetching only the source files it needs (rather than cloning the full 190 MB repository):

```sh
pkg install git clang make pkg-config -y
python -m pip install lz4
git clone --depth 1 --filter=blob:none --sparse --branch fix/catalog-sync-0.1.12 https://github.com/mamangadipra-droid/peanuts-native.git "$HOME/peanuts-native-probe"
cd "$HOME/peanuts-native-probe"
git sparse-checkout set --no-cone \
  /dm/games/profile_guess.py \
  /dm/tools/nso.py \
  /dm/tools/nso_syms.py \
  /dm/tools/romfs.py \
  /dm/tools/nup.py \
  '/dm/host/*.c' \
  '/dm/gfx/*.c' \
  '/dm/gfx/nvn/*.c' \
  '/dm/gfx/vk/*.m'
python dm/games/profile_guess.py \
  "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/exefs" \
  "$HOME/storage/shared/Download/romfs_manifest.tsv"
```

The source subset supplies the exact host-hook names used by the repository's guesser. `lz4` is needed to decompress the retail NSO segments. If its pip build fails, stop and share the build error rather than using an alternate or unverified NSO parser. The command above only computes static guesses; it does not create a supported profile or validate launchability.

The complete survey/build still needs the supported Mac development environment. It gathers additional instruction/module data and supports profile rewriting, heap/address-region checks, shader extraction/build, and runtime validation. Do not turn static guesses into a supported `game.tsv` until those stages and actual Android launch/gameplay validation pass.

Do not turn the static guesses into a supported `game.tsv` until the complete survey, module rewriting, heap/address-region checks where needed, shader extraction/build, repository tests, and actual Android launch/gameplay validation have passed. Keep L.A. Noire out of release titles and Android `nxGames` meanwhile. Preserve working Persona 5 and Persona 5 Strikers unchanged.


## Android static profile probe results (2026-12-06)

The user ran the repository's `dm/games/profile_guess.py` on Android Termux 3.14 against the copied ExeFS folder and the generated RomFS manifest. The probe completed without errors and reported:

| Module | Kind | Build ID | BSS | Imports | Exports |
|---|---|---|---:|---:|---:|
| `main` | game | `ea92897a5be7ae42838b00eeb7a63415` | 7.2 MB | 356 | 23,984 |
| `rtld` | rtld | `9d959969f4f93db2ffea727e959f69990` | 0.0 MB | 34 | 0 |
| `sdk` | nnSdk | `69eb4c1f08de11d8f4e9bbfb596b8472` | 0.6 MB | 13 | 15,962 |
| `subsdk0` | GLSLC | `c088cd66c9ca894455dbb31cb9ecb92d` | 0.0 MB | 83 | 13 |
| `subsdk1` | NintendoSDK_NVN | `307c150782376a71627df9307a618005` | 0.1 MB | 191 | 1,560 |
| `subsdk2` | nn::sf | `46359884e57ca335974c8c2c3bec549f` | 0.0 MB | 74 | 486 |

Probe summary: SDK major 1; NPDM system resource 0 MB; GLSLC outputs in main 6; embedded GLSL sources 22; SPIR-V files in RomFS 0.

The provisional guesser selected modules `main subsdk0 subsdk1 subsdk2 sdk`; it classified `rtld` as not loaded because main imports nothing from it that the host does not supply. It guessed `mem_reserve=0x100000000` (4 GiB), `mem_alias=0x10000000` (256 MiB), `mem_stack=0x10000000` (256 MiB), `app_pool=0xCD500000`, and `sys_resource=0`. The guesser explains that main sets a heap of at most the pool minus 64 MiB, with a 3,328 MiB heap region.

These are static, provisional guesses emitted by the repository tool. They are not measured memory behavior, rewritten-module sizes, or a runtime-tested profile. The presence of 6 GLSLC outputs and 22 embedded GLSL sources alongside 0 SPIR-V files indicates the shader path requires investigation; it does not establish that the repository's shader pipeline already supports every required shader. Do not create/activate `game.tsv` from these values yet.

### Next required validation

1. Run the complete Mac `scripts/build_ipa_from_nsp.py --survey-only` workflow against this base-only dump, preserving the actual extracted ExeFS and RomFS.
2. Inspect the survey's instruction census and any profile diagnostics; compare main's imports with host hooks and verify all selected module load decisions.
3. Build/rewrite modules and measure `mem_used`; run the required heap check rather than relying on the 3,328 MiB guess.
4. Inspect and capture/translate all required GLSLC/GLSL shader paths using the Mac host and repository shader tools. The absence of SPIR-V in the manifest means the Vulkan-SPIR-V path is not demonstrated by this scan.
5. Run repository tests and CI, then boot L.A. Noire on the target Android device and test gameplay scenes, rendering, audio, controls, saves, and stability.

Until every required stage passes, leave L.A. Noire research-only and absent from release titles / Android `nxGames`. Do not alter working Persona 5 or Persona 5 Strikers entries.


## Graphics / GLSLC static import inspection (2026-12-06)

The user ran the repository NSO symbol reader over all six ExeFS NSOs and checked the five graphics/compiler symbols relevant to `profile_guess.shader_sources`. Results:

| Symbol | Imported by `main` |
|---|---:|
| `nvnBootstrapLoader` | yes |
| `glslcCompile` | yes |
| `eglCreateWindowSurface` | no |
| `glShaderSource` | no |
| `vkCreateInstance` | no |

The same inspection found `glslcCompile` defined by `subsdk0` and not by `main`, `rtld`, `sdk`, `subsdk1` or `subsdk2`. Combined with the profile probe's six GLSLC output signatures and 22 embedded GLSL source strings in `main`, this gives a static, source-supported classification:

- Graphics API path: NVN (`main` imports `nvnBootstrapLoader`; it does not indicate Vulkan or OpenGL).
- GLSLC compiler module: `subsdk0`.
- GLSLC runtime compilation capture: expected by the repository rules because `main` contains GLSL sources, imports `glslcCompile`, and the loaded module set includes the module that defines it.

This is a **static inference from imports, exports and embedded string/signature counts**. It is not a captured runtime shader set and does not establish that all shader binaries are translated or render correctly on Android. The 6 GLSLC output signatures in the main module are not six independently validated complete game shaders; 22 source strings are not proof of full shader coverage.

The user has stated that only an Android phone is available. Therefore, the supported Mac-host boot/capture step described by the project's build tooling cannot currently be performed by the user. Continue safe static research and code/CI review from Android, but do not fabricate a shader map, prewarm cache, memory measurement, or supported profile. If the project has a dedicated Android runtime diagnostic/capture route, it must be identified in repository code and verified before substituting it for the Mac workflow. Keep this game research-only until shader artifacts, profile validation and actual target-device gameplay tests exist.


## Android-only development constraint and next safe milestone (2026-12-06)

The user confirmed they have an Android phone only and no Mac. The static ExeFS/manifest analyses above were performed locally in Termux and are valid evidence, but they do not replace the repository's Mac-host shader capture and runtime survey.

The symbol test establishes that the game's main module imports `nvnBootstrapLoader` and `glslcCompile`; `subsdk0` exports `glslcCompile`. The source-side `profile_guess.build_sources()` path requires scanning the actual RomFS and additional modules/archives, and its shader decision marks GLSLC runtime compilation for capture by booting the game in the Mac host. Merely importing `shader_sources()` or printing its function source on Android does not perform that capture.

Do not falsely report a supported phone-only end-to-end build path. While remaining on Android, suitable next steps are static diagnostics only: save the complete NSO import/export report, list embedded GLSL source strings and GLSLC signatures from `main`, inspect the GLSLC module's exported entry points, and review whether the existing Android host has a verified runtime capture or diagnostic mechanism. Any new Android capture implementation would need an explicit design, code review and tests; do not assume the Mac-host capture can be substituted.

Until those diagnostics lead to a tested shader pipeline, and the game is launched and exercised on the target phone, keep L.A. Noire out of `dm/games/<id>/game.tsv`, `peanuts/release-titles.txt`, and Android `nxGames`. Preserve Persona 5 and Persona 5 Strikers as-is.


## Embedded GLSL source inspection (2026-12-06)

The user ran the repository's embedded-GLSL extraction snippet on Android against the copied `main` NSO. The screenshot shows valid GLSL source beginning with `#version 440`, including a vertex shader that writes position and UV interpolation and a second variant that additionally passes a color attribute. At least these two source examples were visible in the terminal output; the prior static probe reported 22 embedded GLSL sources, while the later exact `#version ` split script found 23 strings. The counts are different because the two checks use different detection methods; the 23-string inventory is the direct output of the extraction command and needs exact deduplication / validation. The screenshot excerpt does not show the full 22-source inventory, all source stage types, or compiler outputs.

Combined with the independently inspected symbols (`main` imports `nvnBootstrapLoader` and `glslcCompile`; `subsdk0` exports `glslcCompile`), the evidence supports that the game ships embedded GLSL source text and includes a GLSLC module available to main. It does not show that these sources compile successfully through this repository's shader translator or that all runtime-generated shaders have been captured.

Do not add shader entries to `shader_map.tsv` or `vk_prewarm.bin` on the basis of these source snippets. The next phone-only static diagnostic is to enumerate all 22 extracted GLSL strings with stable indexes, byte lengths, source stage hints (vertex/fragment from declared `out gl_PerVertex` / `gl_Position` and explicit source content), and a SHA-256 per exact source string, keeping the source text local to the user's phone. A compact TSV report can then be sent without uploading proprietary game binaries. This will help identify whether the embedded source inventory is stable and non-empty, but does not replace runtime shader capture and GPU translation tests.


## GLSL source count reconciliation (2026-12-06)

The user's Termux extraction command used `data.split(b"\\0")` and selected every fragment starting with `#version `. It printed **23** source strings and created `la_noire_glsl_inventory.tsv` of 1,891 bytes. This differs from the profiler's earlier `glsl_sources()` count of 22, which counts source fragments containing a complete `void main()` entry point rather than all version-prefixed fragments. The counts are therefore not necessarily contradictory: the direct split may include a GLSL header/source fragment without a complete main entry point. The inventory script's output is a preliminary source-fragment inventory, not 23 validated runnable shaders. One row is classified as vertex whenever it contains `gl_Position`; this heuristic does not yet identify fragment shaders reliably.

The inventory file itself has not yet been uploaded in this turn, so its rows, hashes, uniqueness and actual byte lengths have not been independently checked. The user-visible screenshot establishes only that the script reported 23, the output path, and size 1,891 bytes. Do not claim the TSV was validated or copy any per-shader hash until the file is supplied. Next: inspect all 23 rows (or the local TSV output from Termux), verify exact row count, hashes and duplicate sources, and classify shader stage using source semantics. Continue to keep generated shader mappings / cache binaries out of the profile until runtime shader compilation and renderer validation are possible.
