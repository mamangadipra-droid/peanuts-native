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

## Supplied GLSL inventory status (2026-12-07)

A prior research note referenced `la_noire_glsl_inventory.tsv` and summarized 23 rows (4 labelled `vertex`, 19 labelled `unknown`). That TSV is not present in this PR branch, so its rows and hashes cannot be independently inspected or reproduced from the repository state reviewed here. Treat those counts as unverified notes pending the actual TSV and original shader files. No source paths or shader source bytes are currently available in this repository branch. Do not infer that unknown entries are fragment shaders or fabricate `shader_map.tsv` rows.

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


## Additional archive and graphics-index investigation (2026-12-07)

The user supplied Termux screenshots from their extracted RomFS at `romfs/final/nx`. The observations below are limited to the displayed commands and output; the archive bytes are not present in this repository and have not been independently parsed here.

### ExeFS and engine/API markers

- The user displayed an NSO Build ID for `main`: `ea92897a5be7ae42838b00eeb7a63415` (the rest of the 32-byte field was zero-filled).
- ExeFS entries displayed: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, `subsdk2`.
- String searches in `main` displayed Nintendo NVN/Nintendo SDK and renderer configuration terms. A search in `subsdk0` displayed GLSL compiler / GLSL-related terms. These strings show API/compiler-related markers in the binaries; they are not standalone shader source or proof of a Peanuts Native shader profile.

### Archive table validation

- `props.big.nx` size displayed: 490,363,732 bytes; final little-endian 32-bit table pointer displayed: `0x1b604`.
- Its offsets text was parsed with a regex into 5,606 path entries. The first eight records were checked against the binary table: all eight computed data offsets matched their decimal offsets in the index and all displayed ranges passed the bounds check.
- The first eight examples included plant, game-menu, telegraph-pole, construction, neon, and barrier `.chunk.nx` assets. This validates only those first eight records and the tested table interpretation for this archive.
- A 32-byte read at offset 772,736 for `times_sign02.normal_lod.chunk.nx` began `74744d23...`; a 64-byte read at offset zero also began `74744d23...`. This is a recurring prefix in the sampled chunk data, but the internal format/compression has not been identified.

### RefTextures paths observed

The user found these companion indexes: `reftextures_populated.big.nx.offsets.txt`, `reftextures_characters.big.nx.offsets.txt`, and `ui_streamed_textures.big.nx.offsets.txt`.

The `reftextures_populated` index visibly maps source `.chunkpack.nx` entries to destination texture `.chunk.nx` paths. Three displayed environmental FX mappings were:

| Displayed decimal offset | Source member | Destination path |
| ---: | --- | --- |
| 667616 | `.../fx/environmental/water_simulation.chunkpack.nx` | `textures/fx/environmental/water_simulation.chunk.nx` |
| 1572736 | `.../fx/environmental/mirror_reflection.chunkpack.nx` | `textures/fx/environmental/mirror_reflection.chunk.nx` |
| 1572768 | `.../fx/environmental/cubemap_highlights.chunkpack.nx` | `textures/fx/environmental/cubemap_highlights.chunk.nx` |

A search of `reftextures_populated.big.nx.offsets.txt` for those names found the entries above. An attempted binary-table validation for this archive returned 9,641 text entries and trailer value `0xC`, then failed with a short-read error. Therefore the props-specific table calculation must not be reused for RefTextures until its format is independently understood. These three paths are text-index findings only; they are not yet confirmed binary member records or shader assets.

A search of `characters.big.nx.offsets.txt` for `shader|vertex|fragment|glsl|spirv|spv` yielded no matches. A search for `material|texture|render|effect|shader|fx` in that character index also yielded no matches. Searches of `props.big.nx.offsets.txt` found many `.normal_lod.chunk.nx` object assets and one displayed `manhole_fx.normal_lod.chunk.nx` entry. These filename searches do not establish shader absence or presence inside payloads.

### Upstream archive format notes

The LANoireNX README describes `bignx.unpack.py` / `bignx.pack.py` for selected L.A. Noire Switch `.big.nx` archives and their matching offsets files. It states those scripts were written for Python 2 and NumPy, with Python 3 untested; the unpacker writes extracted member files. The README also describes textures as swizzled and references `.nxtex` headers, DDS, BGRA8, DXT5, and DXT1. This is external format guidance, not proof that these formats or shader binaries were extracted from this user's files.

### Current conclusion and next requirements

The user-provided evidence supports: (1) the presence of NVN/GLSL-related strings in ExeFS modules; (2) a successfully cross-checked first-eight-member table/index mapping for `props.big.nx`; and (3) visible texture/FX path references in the RefTextures text index. It does **not** yet establish that any shader bytecode was extracted, that the RefTextures binary table was parsed, that the sampled `.chunk.nx` prefix identifies a specific codec, or that L.A. Noire launches or renders correctly in Peanuts Native.

Next required local evidence: inspect the RefTextures index/record format with a dedicated bounds-checked read-only parser; inspect one mapped texture member and identify its real payload/header/codec; locate and preserve actual shader bytes and source paths if present; rerun the repository's structured game survey with base/update metadata; then build and test a profile on the user's Android device. Do not add L.A. Noire to the supported catalog or claim shader support before those steps pass.


## Android / Termux RomFS inventory helper

A read-only helper is available at `scripts/la_noire_romfs_inventory.py`. It reads the extracted RomFS tree and prints one consolidated report. It does not extract or modify game files.

From a full repository checkout in Termux, run:

```sh
python3 scripts/la_noire_romfs_inventory.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs"
```

If the repository checkout is not complete, download the raw helper directly from this branch and run it:

```sh
curl -L 'https://raw.githubusercontent.com/mamangadipra-droid/peanuts-native/research/la-noire-shader-inventory/scripts/la_noire_romfs_inventory.py' -o la_noire_romfs_inventory.py
python3 la_noire_romfs_inventory.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs"
```

The single output contains the total file count and byte size, top-level directory totals, extension histogram, known top-level header signatures, and candidate paths whose names mention shader/GLSL/SPIR-V. This is a path/header inventory only. It cannot see shader data hidden inside proprietary archives and cannot prove shaders are absent. Keep the output local until you choose to share it; no game data is uploaded by this script.

The official survey tool is separate and expects a structured dump layout such as `base/exefs` and `base/romfs`, with optional `updates/<version>/exefs` and `updates/<version>/romfs`. The currently confirmed phone path has `exefs/` and `romfs/` directly under the title folder; do not run the official survey against that path until the layout is wrapped in a `base/` folder (or the packer is deliberately updated to accept the flat layout). No changes to the official packer are made here.

## Conservative .big.nx shader-signature scan

A second read-only helper is available at `scripts/la_noire_big_nx_shader_scan.py`. It scans indexed offsets in extracted `.big.nx` archives and reports only known signatures: GLSLC output magic, BNSH, BAHS, and SPIR-V. It does not unpack members, infer shader stages, or create shader-map rows.

Run once against the directory containing extracted `.big.nx` archives and matching `.offsets.txt` indexes:

```sh
python3 scripts/la_noire_big_nx_shader_scan.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/nx"
```

For a partial Termux checkout, download the script from this branch:

```sh
curl -L 'https://raw.githubusercontent.com/mamangadipra-droid/peanuts-native/research/la-noire-shader-inventory/scripts/la_noire_big_nx_shader_scan.py' -o la_noire_big_nx_shader_scan.py
python3 la_noire_big_nx_shader_scan.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/nx"
```

The scanner is intentionally conservative. It reads up to 4 MiB from each indexed offset, which may include adjacent packed records; a signature hit is a candidate, not proof that the member itself is a shader. A no-hit result also does not prove the archives contain no shaders. It does not recognize or decode the proprietary `.chunk.nx` / `.chunkpack.nx` payload format.

### Evidence boundary

- Confirmed: L.A. Noire's `main` has 22 complete embedded GLSL strings and imports `glslcCompile`; `subsdk0` exports the GLSLC interface. This is a strong signal that some shaders are compiled at runtime.
- Confirmed in supplied RomFS index observations: `props.big.nx` has an offsets text file whose first eight sampled entries were matched to binary offsets; some RefTextures paths refer to environmental FX texture chunkpacks.
- Not confirmed: any shader bytecode or GLSLC output in a `.big.nx` archive, any BNSH/BAHS shader package, or the proprietary chunk payload codec.
- Next interpretation: if the scan finds GLSLC signatures, validate each output with repository `glslc_layout` / `glslc_shaders` checks and preserve exact archive/member offset. If it finds none, runtime `glslcCompile` capture remains the primary hypothesis; runtime capture outputs will still be needed for shaders compiled during gameplay.

## Populated archive chunk-header observations (2026-12-07)

The user ran a bounded read-only Termux probe against five indexed offsets in `final/nx/populated.bd.big.nx`:

| Offset | First four bytes | Next little-endian u32 |
| ---: | --- | ---: |
| 0 | `70 74 4d 23` (`ptM#`) | 7 |
| 2,490,368 | `70 74 4d 23` (`ptM#`) | 7 |
| 2,559,840 | `70 74 4d 23` (`ptM#`) | 7 |
| 3,047,424 | `70 74 4d 23` (`ptM#`) | 7 |
| 3,965,920 | `70 74 4d 23` (`ptM#`) | 7 |

Each sample's byte 8 onward differs, but all five start with the same four-byte prefix and little-endian value 7 at offset +4. This is a repeatable chunk-level header observation, not an identified standard compression magic or shader signature. No format name, field meanings, compression algorithm, or decompressed length should be inferred from these samples alone.

The sampled offsets are from rows labelled as graphics `.pvscell.chunk.nx` members in `populated.bd.big.nx.offsets.txt`; several rows also name an outer `.env.chunkpack.nx` container. The 64-byte samples are at the member offsets only; they do not establish whether the bytes are uncompressed data or a nested packed record.

A repository code search for the ASCII marker `ptM#`, its hex form `74744d23`, and the path terms `graphics.pvscell.chunk.nx` / `pvscell` returned no matches on the indexed code search. Thus the magic is not currently documented in this repository branch. Next work should inspect additional controlled header fields and locate a reliable format definition or corroborating parser before implementing a decoder. Avoid guessing LZ4/zstd/zlib or writing decompression based only on these bytes.

## Additional ExeFS GLSLC / NVN string observations (2026-12-07)

The user ran the following read-only string searches on the supplied extracted ExeFS files:

- `main`: `strings | grep -Ei 'glslc|shader|nvn|spir.?v'` returned multiple GLSLC/NVN-related entries, including a build-path string ending in `/glslc.nss`, `_Z13GLSLCAllocatemms`, and several NVN-related strings.
- `subsdk0`: returned `glslc`, `glslcCompilePreSpecialize`, `shaderType: vertex`, `SPIR-V`, `GLSLC build version`, and related compiler messages.
- `subsdk1`: returned NVN-related strings including `nvnBootstrapLoad`, `ShaderCacheInitSize`, and `SDK_NVN-1_3_1-Release`.
- `subsdk2`: no matching lines were shown in the user's output.
- A narrower earlier `grep -a -o 'glslcCompile' main` returned 0, while `subsdk0` returned `glslc` and `glslcCompilePreSpecialize`. These results are compatible: the exact literal `glslcCompile` was not printed from `main`, while broader strings do show a GLSLC/NVN implementation and an allocation symbol.

Interpretation boundary: the evidence confirms GLSLC/NVN-related strings and compiler implementation markers in the supplied ExeFS. It does **not** by itself prove the game calls the host hook symbol `glslcCompile`, identify a usable call site, establish any shader output was captured, or establish a shader map. `glslcCompilePreSpecialize` is a distinct symbol and must not be renamed or assumed equivalent to `glslcCompile`.

The Android runtime-capture path found in the feature branch `feature/la-noire-glslc-capture-android` only attempts capture when the packaged profile `shader_map.tsv` contains rows whose source column begins `/glslc_capture/`. This research branch still has no validated L.A. Noire `game.tsv` / `shader_map.tsv` profile. Do not switch on runtime capture by inventing such rows. The next technical step is to locate the call path or import/relocation relationship for `glslcCompilePreSpecialize` / GLSLC interface in `main` and `subsdk0`, then determine the actual host HLE interface and validate it in a controlled build.

## GLSLC dynamic-symbol analysis requirement (2026-12-07)

The shader splitter's runtime capture detection is stricter than a string search. In `shader_split.py`, `glslc_module(exefs)` scans dynamic symbols in the profile's listed ExeFS modules and requires a module that **defines** the exact symbol `glslcCompile`; its runtime source handling also requires that `main` **imports** `glslcCompile`. It does not accept `glslcCompilePreSpecialize` as an alias. The capture hook in `dm/host/hle_glslc.c` is an HLE override for exact `glslcCompile` relocations.

The user's `strings` output shows GLSLC compiler markers in `main` and `subsdk0`, including `_Z13GLSLCAllocatemms` in `main` and `glslcCompilePreSpecialize` in `subsdk0`. However, strings are not the dynamic-symbol table. The exact-symbol grep in `main` returned zero, which is also not a sufficient dynamic-symbol test.

**Next verification must be based on NSO dynamic symbols/relocations**, using the repository's `dm/tools/nso_syms.py` or the shader splitter's own `main_imports()` / `glslc_module()` logic on the user's actual `main` and ExeFS module files. The required evidence is:
1. Does `main` have an undefined/imported dynamic symbol exactly named `glslcCompile`?
2. Does any loaded ExeFS module define that exact symbol?
3. If not, identify whether the game's GLSLC route is through another exported entry point (for example `glslcCompilePreSpecialize`) and only add a separate HLE capture hook after the ABI and output object layout are confirmed from symbol/relocation or disassembly evidence.

Until those answers are known, do not mark L.A. Noire as a runtime-capture profile, do not add `/glslc_capture/` rows, and do not alter `hle_glslc.c` to intercept a similarly named function speculatively.

## Dynamic-symbol probe result from the user's Termux run (2026-12-07)

The user ran `scripts/la_noire_glslc_symbol_probe.py` on the actual extracted ExeFS. Output established:

- `MAIN_IMPORTS_glslcCompile YES`
- `MODULE_DEFINE	subsdk0	glslcCompile	bind=1`
- `MODULE_DEFINES_glslcCompile subsdk0`
- `MAIN_IMPORTS_glslcCompilePreSpecialize NO`
- `MODULE_DEFINES_glslcCompilePreSpecialize NONE`

The `main.npdm` entry was correctly skipped as non-NSO metadata (`META`), not a failure for the game module checks.

This closes the dynamic-symbol question: L.A. Noire `main` imports the exact `glslcCompile` symbol and `subsdk0` defines it. Therefore the GLSLC runtime-capture route used by the host is technically applicable to this executable build. The earlier raw `strings` output was inconclusive, and `glslcCompilePreSpecialize` is not needed for this route.

**Host hook status:** `dm/host/hle_glslc.c` is present on this branch. Android's CMake source list uses `file(GLOB HOST_C CONFIGURE_DEPENDS ${HOST}/*.c)`, so the hook is included in both generic and per-title host source lists. This establishes source inclusion, not a successful NDK compile or an installed APK containing the new code.

Before enabling automatic Build-time capture, still determine how the current profile's shader map represents runtime capture and ensure the APK includes the Build/RuntimeShaders integration. Do not fabricate map rows. The dynamic-symbol result proves the host hook can intercept the import, not that the APK is already wired or a capture has run.

## Runtime GLSLC capture hook staged in research branch (2026-12-07)

The exact dynamic-symbol probe against the user's ExeFS returned `main imports glslcCompile = YES` and `subsdk0 defines glslcCompile = YES`. The existing research branch already contained `dm/host/hle_glslc.c`; it wraps the exact `glslcCompile` symbol and, when `DM_GLSLC_CAPTURE` is set, writes successful GLSLC output records (magic `0x19866891`, length at +0x44).

The hook source has been annotated with the L.A. Noire symbol evidence. The `dm/host/Makefile` includes `$(wildcard hle_*.c)`, so `hle_glslc.c` is included without changing the source list. This is a host-side hook only. It does not establish that a generated APK contains it, that the user has installed such an APK, or that a capture has been performed. The automatic Build-time capture flow and a valid shader map remain separate requirements; do not create fake runtime shader-map rows.

Next validation: build the project through its real build pipeline, confirm the host hook is compiled into the APK, run L.A. Noire in a controlled session, and verify both the log line indicating saved runtime GLSLC output and actual valid `.glslc` files before passing them to `shader_split.py`.



## Android CMake inclusion check

`android/host/CMakeLists.txt` collects all `dm/host/*.c` files into `HOST_C` and uses that list for both per-title and generic Android host libraries. Therefore `dm/host/hle_glslc.c` is included in the Android source list. `dm/tools/tests/test_android_glslc_hook.py` guards that source-discovery contract and the exact symbol hook. This test does not replace compiling with the Android NDK or testing a capture on device.


## Survey input preparation on Android / Termux

The official survey tool expects `base/exefs` and `base/romfs`. The extracted dump is on Android shared storage, where Termux may not have permission to create symbolic links. The helper therefore copies ExeFS and RomFS into a private Termux folder (default `$HOME/la-noire-survey-input`). The original extracted dump is read-only from this helper's point of view and is never modified.

Run in Termux:

```sh
python3 scripts/la_noire_prepare_survey_layout.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]"
python3 scripts/build_ipa_from_nsp.py "$HOME/la-noire-survey-input" --survey-only
```

The copy can require free storage roughly equal to the extracted ExeFS plus RomFS size. The helper refuses to replace an existing output unless `--force` is supplied; use that only when you intend to discard and recreate the survey copy.

The survey-only path stops after writing the metadata report. It does not build an APK, create a repository profile, or perform runtime shader capture. The input currently contains only the base dump; add update/DLC content separately only after its version and title identity are confirmed.

When the survey completes, inspect:

`$HOME/la-noire-survey-input/0100830004FB6000_survey/survey.md`

Share the generated survey report text (or its non-sensitive sections) for profile work. Keep the original ExeFS/RomFS tree intact.


## Indexed .big.nx shader-signature scan results (2026-12-07)

The user ran the read-only scan against the extracted RomFS and reported:

- 26 archives scanned.
- 61,771 indexed rows; all 61,771 offsets were within the corresponding archive file bounds.
- 37 raw `BAHS` signature hits and 18 raw SPIR-V magic hits.
- The reported `BAHS` candidates are concentrated in `cases_1_1.big.nx`, `da.big.nx`, and some entries in `populated.bd.big.nx`; many member paths are dialogue/audio/animation/DA or physics chunks.
- Reported SPIR-V candidates include 11 member paths from `characters.big.nx` that are character torso/clothing chunks, plus candidates in `populated.bd.big.nx` for graphics PVScell, scenecell and physics chunks.

Interpretation boundary: this scanner reads up to a configured window (up to 4 MiB) from each indexed member offset. Its current sidecar parser does not determine each member's true byte length, unpack nested `.chunkpack.nx` containers, or establish whether the hit lies within the indexed member rather than following/adjacent data. It reports only the first matching signature per indexed row. Therefore 18 SPIR-V and 37 BAHS are **candidate windows**, not validated shader counts; the 61,771 valid offsets establish archive bounds only, not the correctness of every member's extent.

The SPIR-V candidates in character and populated graphics chunks are higher-priority leads than BAHS candidates in audio/dialogue/animation chunks, but member-level validation is required before extraction. Do not add any of these rows directly to `shader_map.tsv`.

Next validation should work only with selected candidate member offsets: inspect the exact sidecar row, determine the next indexed boundary / container nesting, read bounded headers, check the SPIR-V five-word header (magic, version, generator, bound, schema), validate instruction word counts and module extent, and confirm the parsed data stays within the candidate member's true extent. For `BAHS`, identify a corroborated format/parser and stage metadata before interpreting it as a shader. Keep all reads read-only and emit candidate evidence with archive path, offset, member path, detected signature offset and validation result.


## Read-only SPIR-V candidate validation helper (2026-12-07)

A new helper, `scripts/la_noire_big_nx_spirv_validate.py`, performs a structural sanity check on indexed SPIR-V signature candidates. It validates the five-word SPIR-V header (magic, version, generator, ID bound, schema) and walks instruction word counts within a bounded read window. It does not decompress `.chunk.nx` / `.chunkpack.nx` or discover the true member length, so a structurally valid window is not proof that an entire module belongs to that one indexed member.

Run this after pulling the research branch in Termux:

```sh
python3 scripts/la_noire_big_nx_spirv_validate.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/nx" --archive characters.big.nx
python3 scripts/la_noire_big_nx_spirv_validate.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/nx" --archive populated.bd.big.nx
```

Report rows marked `STRUCTURALLY_VALID_WINDOW` as candidates only. Rows marked `INSTRUCTION_OVERRUN`, `BAD_*`, `TRUNCATED_*`, or `MISALIGNED_OR_SHORT` did not pass the structural check. Keep all output local until reviewing it; do not add these candidates to `shader_map.tsv` before member boundaries and shader stage/use are known.


## Android Termux archive root note

The extracted dump's archive path shown by the prior inventory output is under `romfs/final/nx`, not directly under `romfs/nx`. The SPIR-V validation helper searches recursively beneath its directory argument, so pass the existing `romfs` directory as the root:

```sh
python3 scripts/la_noire_big_nx_spirv_validate.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" --archive characters.big.nx
python3 scripts/la_noire_big_nx_spirv_validate.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" --archive populated.bd.big.nx
```

This scans the actual nested archive directory (expected in the observed layout: `final/nx`) and its paired `.offsets.txt` indexes. If the path is still rejected, verify the folder names using `find "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" -type f -name 'characters.big.nx'`.


## Interpretation of the user's first SPIR-V structural-probe output (2026-12-07)

The first bounded-probe output reported 11 candidate rows in `characters.big.nx` and 7 in `populated.bd.big.nx`, all marked `MISALIGNED_OR_SHORT`. Recomputing the absolute file positions as `member_offset + signature_offset` reveals that the 11 character rows all point to exactly byte offset `189868645` in `characters.big.nx`. The seven populated rows collapse to only two absolute positions: `1665371357` for the three graphics/scenecell rows and `3761581425` for the four physics rows.

This shows that the old 4 MiB forward scan repeatedly rediscovered the same later signature from many earlier index starts. It does not establish 18 independent SPIR-V modules. Also, `MISALIGNED_OR_SHORT` was too strict: the SPIR-V word alignment is relative to its own magic, not necessarily to the start of the archive or the read window.

The validator has therefore been changed to cap each row's read at the next greater indexed offset (as well as the configured maximum and archive end), and to parse words relative to the found SPIR-V magic. This removes cross-entry window overlap. These next-index extents are a conservative bound only; nested `.chunkpack.nx` members may need an independent container parser before any payload is considered extracted shader code.


## Results from the bounded SPIR-V probe (2026-12-07)

The user's run with the indexed-extent validator returned:

- `characters.big.nx`: 1 candidate row, 1 unique absolute signature location at byte `189868645`; the row is `phelps_arson_jacket.chunk.nx`. The five-word header check returned `BAD_VERSION` with the next word `0x62cde2cf`.
- `populated.bd.big.nx`: 2 candidate rows and 2 unique locations at absolute bytes `1665371357` and `3761581425`. The first is nested under `0008/fffa_1.env.chunkpack.nx` and maps to `1ffaf008.graphics.pvscell.chunk.nx`; the second is `ffd9.physics.chunk.nx`. Their next-word values returned `BAD_VERSION` (`0xde454c8f` and `0x09c10526`).
- No candidate passed SPIR-V header validation (`structural_window_passes=0`).

These are raw four-byte magic matches in indexed byte windows, not validated SPIR-V modules. The first little-endian word after the magic does not have a plausible supported SPIR-V version encoding, so the matches should be treated as false positives or as markers inside an outer payload until proven otherwise. No `.glslc`, SPIR-V module, shader stage, or shader-map row has been recovered from these locations. The next useful work is to examine raw bytes around the three absolute offsets, correlate the byte neighbourhood with the `ptM#` chunk header samples, and identify a validated chunk/container format before attempting extraction or decompression. Do not label these as shaders or add them to `shader_map.tsv`.


## Raw byte-context helper

A read-only helper `scripts/la_noire_big_nx_byte_context.py` prints small hexadecimal windows around the three absolute signature locations found by the bounded probe. It does not write to or decode the archive.

```sh
python3 scripts/la_noire_big_nx_byte_context.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" --archive characters.big.nx
python3 scripts/la_noire_big_nx_byte_context.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" --archive populated.bd.big.nx
```

Keep the output around the markers (`MARKER_BYTES`, `NEXT_20_BYTES`, and their surrounding hex lines). The default offsets are embedded in the tool from the previous read-only scan. Do not attempt decompression or change bytes based only on this dump.


## Raw byte-context findings from the user's Termux run (2026-12-07)

The user ran `scripts/la_noire_big_nx_byte_context.py` against the three unique absolute offsets from the bounded SPIR-V probe. Each location contains the same four-byte sequence `03 02 23 07`, but the following four bytes differ and fail the SPIR-V version check:

| Archive | Absolute offset | Bytes at marker | Next four bytes | Validator result |
| --- | ---: | --- | --- | --- |
| `characters.big.nx` | 189,868,645 | `03 02 23 07` | `cf e2 cd 62` | `BAD_VERSION` (`0x62cde2cf`) |
| `populated.bd.big.nx` | 1,665,371,357 | `03 02 23 07` | `8f 4c 45 de` | `BAD_VERSION` (`0xde454c8f`) |
| `populated.bd.big.nx` | 3,761,581,425 | `03 02 23 07` | `26 05 c1 09` | `BAD_VERSION` (`0x09c10526`) |

The byte-context windows show raw archive bytes only. None of the three occurrences forms a valid SPIR-V header at the candidate position, and the bounded validator reported zero structural passes. These signatures must remain classified as rejected raw candidates; they are not recovered shaders and must not become `shader_map.tsv` rows.

The context around the populated archive locations differs substantially from the previously sampled `ptM#` prefix at indexed chunk starts. This alone does not identify the container format or prove whether these bytes are nested payload markers, compressed bytes, or unrelated data. No codec or decompression algorithm is inferred. The next step is to obtain a reliable format definition or corroborating parser for the relevant `.chunk.nx` / `.chunkpack.nx` records before attempting member extraction. Keep all experiments read-only and preserve the original dump.


## PTM (#ptM) header format cross-check and safe inspector (2026-12-07)

A community parser in `Baromir19/LANoireTools/newscripts/uber_unpack.py` identifies the `ptM#` family as a pointer-oriented model/uber structure. Its parser reads a little-endian 32-bit main-block offset at `0x08`, begins 16-bit pointer-list counts at `0x0C`, and processes 16-bit delta entries or four-byte extended entries. The associated project README describes `uber_unpack.py` as an unpacker for `.uber` files with `ptM#` headers and pointer data used for model-related resources. This is corroborating evidence for the previously observed 12-byte header prefix `ptM#`, version `7`, and main-block offset field. It is **not** a format definition for the complete `.chunkpack.nx` container or for shader data.

Repository references:
- `https://github.com/Baromir19/LANoireTools` — `newscripts/uber_unpack.py`, `newscripts/vram_unpack.py`, README.
- `https://github.com/SirMallard/LANExtractor` — PTM overview documents a `ptM#` header with version, data offset and pointer block.

A new read-only helper `scripts/la_noire_ptm_inspect.py` was added. It accepts one already-extracted PTM member, validates magic/version/main-block bounds, walks the documented pointer-table framing with bounds checks, and reports pointer-block counts and byte offsets. It does not follow pointer targets, extract payloads, decompress data, or modify its input. It must not be pointed at an entire `.big.nx` archive or an assumed compressed `.chunkpack.nx` file unless that input is first independently identified as a standalone PTM member.

Run it against a PTM member only after that member has been safely extracted by a format-aware process:

```sh
python3 scripts/la_noire_ptm_inspect.py /path/to/extracted/member.ptm
```

The helper's regression suite covers a minimal PTM v7 header, wrong magic/version, truncated header, and out-of-bounds main-block offsets. Passing this unit test verifies parser bounds behavior on synthetic inputs only; it does not validate any user's archive member.

### Current format conclusion

- `ptM#` is a PTM pointer/model header family, not a compression signature and not a shader signature.
- The separate `.big.nx` index/table logic is documented by the Switch-specific `LANoireNX` scripts; those scripts extract member ranges using the archive trailer table and sidecar paths.
- The three raw SPIR-V-magic candidates remain rejected because their next header words are invalid SPIR-V versions.
- The complete `.chunkpack.nx` container/wrapper and the contents of the two graphics/physics candidate members have not yet been decoded or validated.
- No shader extraction, `shader_map.tsv`, runnable L.A. Noire profile, or device test is established by this investigation.

Do not infer a decompressor or apply the PTM member parser to a whole archive. The next valid test is to use a known-good, documented `.big.nx` member-table extractor on a small archive that the Switch-specific scripts explicitly support (for example `props.big.nx`), compare the output member hashes/lengths to known extracted samples, and only then investigate nested PTM/model records. `populated.bd.big.nx` and nested `.chunkpack.nx` records are not listed among the archives tested by the Switch-specific pack/unpack README, so they require separate validation before using that extractor on them.




## Read-only `.big.nx` trailer-table validation helper (2026-12-07)

### Full Android validation result — `props.big.nx` (2026-12-07)

The user ran the repository validator against the actual extracted `props.big.nx` and companion `.offsets.txt` in Termux. Reported results:

- Archive size: 490,363,732 bytes.
- Trailer distance: `0x1b604`.
- Sidecar/table records: 5,606.
- Computed offsets matched all 5,606 sidecar offsets; mismatches: 0.
- The first eight rows also passed packed/raw range bounds checks and each displayed `match=True`.

This is stronger than the earlier first-eight-row spot-check: it verifies the table-address calculation and offset correspondence across every sidecar row in this actual `props.big.nx` archive, according to the helper's checks. It validates the outer member index/offset table for this one archive only. It does not validate member payload decoding, nested `.chunkpack.nx` formats, or shader presence.


The Switch-specific `LANoireNX` README lists `props.big.nx` among the archives tested by its unpack/pack scripts. Its unpacker reads a final little-endian u32 as a distance backward from EOF. For each sidecar row, it seeks to three u32 fields at offsets derived from that distance, multiplies the page offset by `0x10`, and advances the per-record lookup by `0x14` bytes. The sidecar row count supplies the number of member records.

A read-only validator, `scripts/la_noire_big_nx_table_validate.py`, mirrors that address calculation without extracting or writing data. It requires the matching sidecar, validates the trailer distance and full record-table extent, checks every member packed/raw range against EOF, and compares each computed byte offset with the corresponding sidecar offset.

Run this only against the documented comparison archive `props.big.nx` and its matching sidecar:

```sh
D="$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/final/nx"
python3 scripts/la_noire_big_nx_table_validate.py "$D/props.big.nx" --sidecar "$D/props.big.nx.offsets.txt" --show 8
```

Expected interpretation:
- `sidecar_mismatches=0` is required before considering any member extraction.
- A rejection, row-count mismatch, or nonzero offset mismatch means stop and inspect the archive/index pairing; do not bypass validation.
- The output is only an outer-table check. Even a full sidecar match does not decode a nested `.chunkpack.nx` or establish shader content.
- The unit tests use synthetic archives; passing CI does not validate the actual user archive bytes.


## Standalone RefTextures text-index diagnostic (2026-12-07)

The existing shader scanner now supports `--diagnose-index` to inspect a companion `.offsets.txt` file without requiring the matching archive file to be located in the same directory. This is useful for the RefTextures path investigation, because the prior `reftextures_populated.big.nx` trailer probe returned a value incompatible with the props-specific parser. The new option does not parse the binary archive, extract entries, or claim that text-index offsets correspond to binary record offsets.

Run in Termux against the directory where the RefTextures sidecar currently exists:

```sh
cd "$HOME/peanuts-native"
D="$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/final/nx"
python3 scripts/la_noire_romfs_inventory.py "$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs" --top 20
python3 scripts/la_noire_big_nx_shader_scan.py "$D" --diagnose-index reftextures_populated.big.nx
```

The first command reports aggregate file/extension/header counts and shader-named paths. The second prints the first 20 parsed index rows from `reftextures_populated.big.nx.offsets.txt` even if the archive itself is not present in that exact directory. This output is still text-index evidence only; it must not be used as proof of the binary member layout.


## Full `props.big.nx` validation and RefTextures index inspection (2026-12-07)

The user ran `scripts/la_noire_big_nx_table_validate.py` from Termux on the actual `props.big.nx` archive and its matching sidecar. Output reported:
- Archive size: 490,363,732 bytes.
- Trailer distance: `0x1b604`.
- Record count: 5,606.
- Sidecar offset matches: 5,606.
- Sidecar offset mismatches: 0.
- All eight displayed records matched their sidecar offsets and passed the parser's data-range checks.

This validates the outer `.big.nx` table/sidecar offset correspondence for `props.big.nx` only. It does not validate payload decoding, nested `.chunkpack.nx` data, or shader presence.

The user also ran `scripts/la_noire_big_nx_shader_scan.py --diagnose-index reftextures_populated.big.nx`. The sidecar is 1,913,365 bytes and the first 20 displayed rows parse with both an outer container path (for example `intermediate/chunks/graphics/ref/textures/la/...`) and an inner member path (for example `textures/la/...`). The first row has text-index offset 0 and the sixth row has offset 667,616 for `water_simulation.chunkpack.nx`. These are sidecar observations only; the binary RefTextures table has not been decoded.

The RomFS inventory invocation failed with `SyntaxError` because a documentation paragraph was accidentally appended after the script's `if __name__ == "__main__"` block. That paragraph has been removed from the Python file and belongs in this README. After pulling the fix, the inventory command should be rerun; do not interpret the failed invocation as an inventory result.


## RomFS inventory and RefTextures archive metadata probe (2026-12-07)

The user's Termux RomFS inventory completed successfully after the syntax repair:
- 80 files, 15,317,863,212 bytes (14,608.25 MiB).
- One top-level directory: `final`.
- 27 `.nx` files, 27 `.txt` files, and 26 `.marker` files.
- No filenames matched the shader-related terms in the inventory helper.
- No known header magics were identified in the first 32 bytes of the 80 extracted files.

This is a directory/file-header inventory only. It does not establish that shader content is absent inside proprietary archives.

The RefTextures sidecar diagnostic reported a 1,913,365-byte `reftextures_populated.big.nx.offsets.txt`. Its visible records have the form `offset : outer container .chunkpack.nx : inner member .chunk.nx`, with offsets such as 0, 110,592, 112,496, 516,016 and 667,616. These are text index rows; no corresponding binary record layout is established yet.

A new read-only helper `scripts/la_noire_archive_metadata.py` was added. It locates selected archives recursively and prints archive presence, size, first/last 32 bytes, final little-endian u32, and whether matching `.offsets.txt` / `.marker` sidecars exist with the first 128 bytes. It does not interpret the trailer, parse the table, extract members, or write to the dump. Its two synthetic tests passed as part of the 26-test L.A. Noire source regression workflow.

Next test: use this helper on `reftextures_populated.big.nx`, `props.big.nx`, and `populated.bd.big.nx` to establish which binary files and marker files are actually present in the user's RomFS tree and record their raw trailer observations. Do not use the props parser on RefTextures/populated archives until an independently supported layout is identified.


## RefTextures and archive-trailer observations (2026-12-07)

The user's Android metadata probe returned these raw observations:

| Archive | Size | Final little-endian u32 | Marker |
| --- | ---: | ---: | --- |
| `reftextures_populated.big.nx` | 404,799,372 bytes | `0xC` | `aba6f70a60d11700` |
| `props.big.nx` | 490,363,732 bytes | `0x1b604` | `56a8e20be7cb1700` |
| `populated.bd.big.nx` | 8,472,138,912 bytes | `0x11a50` | `4ed2ff0087d21700` |

RefTextures `HEAD32` begins `73676573070004000000000010081000...`; `TAIL32` ends with the final four bytes `0c000000`. The `populated.bd.big.nx` header begins `ptM# 07 00 00 00...`; its tail has a final u32 of `0x11a50`. The different trailer values alone do not prove that the archives use different formats, but they are enough to prohibit reusing the props table parser without validation.

The RefTextures sidecar is 1,913,365 bytes. Its first rows have the form `offset : intermediate/chunks/.../<name>.chunkpack.nx : textures/.../<name>.chunk.nx`. The row offsets include 0, 110,592, 112,496, 516,016 and 667,616. The corresponding archive exists at `romfs/final/nx/reftextures_populated.big.nx`, has size 404,799,372 bytes, and has an 8-byte marker sidecar. The first bytes of the RefTextures archive are ASCII `sges` followed by binary fields; do not assume the PTM parser or props table parser applies to the entire archive.

A follow-up version of `scripts/la_noire_archive_metadata.py` also prints the full standalone marker contents for marker sidecars when an archive is absent, while continuing not to interpret the trailer. The next work is a read-only field-layout investigation for RefTextures that can correlate its row offsets with the binary header/trailer before defining any extractor.


## Full raw archive metadata from Android and marker-probe update (2026-12-07)

The user ran `scripts/la_noire_archive_metadata.py` on the extracted RomFS. The exact reported observations are:

| Archive | Bytes | First 32 bytes | Last 32 bytes end |
|---|---:|---|---|
| `reftextures_populated.big.nx` | 404,799,372 | `73676573070004000000000010081000c0151100805112008040130100000000` | `0000000000000000000000000c000000` |
| `props.big.nx` | 490,363,732 | `74724d2301000000d01f000000700000000000000000000008000000ef552134` | `002000000000000099880a430065d301500f0000004602000000000004b60100` |
| `populated.bd.big.nx` | 8,472,138,912 | `70744d2307000000c0050000a001020002000400080002008a000c000c000c00` | `00000000000000007230e3e000488f1f30cd02000000000000000000501a0100` |

Final little-endian u32 values: RefTextures `0xC`, props `0x1b604`, populated.bd `0x11a50`.

Reported marker sidecar bytes:
- RefTextures: `aba6f70a60d11700`
- props: `56a8e20be7cb1700`
- populated.bd: `4ed2ff0087d21700`

The RefTextures sidecar has 1,913,365 bytes and its first records map a text-index offset to both an outer `.chunkpack.nx` path and an inner `.chunk.nx` path. The archive begins with ASCII `sges` and has a final u32 value of `0xC`. These observations are raw bytes only. No field meaning or table parser is inferred from them.


## RefTextures raw-offset byte windows (2026-12-07)

The user ran a read-only 64-byte hex/ASCII probe at seven offsets taken from the full `reftextures_populated.big.nx.offsets.txt` index: 0, 110592, 112496, 516016, 638976, 667616, and 404695744. All seven windows begin with the same four ASCII bytes `sges` followed by little-endian version bytes `07 00`. The third 16-bit field varies across records (observed values include `01 00`, `03 00`, `04 00`, and `07 00`); the following 32-bit field is zero in these samples. Subsequent words vary and may be offsets or sizes, but their semantics are not established.

The sample at offset 667616 contains a short-looking `sges` record followed by another `sges` prefix within the same 64-byte window (at byte +32). This demonstrates that these offsets can point to adjacent/packed records rather than a uniform fixed-size member payload. All tested index offsets are aligned to 16 bytes except 110592, 112496, etc. (which are also multiples of 16); the observed data supports a repeated record framing hypothesis, not a proven full schema.

| Index offset | First bytes | Observation |
|---:|---|---|
| 0 | `73 67 65 73 07 00 04 00...` | `sges`, v7, field value 4 |
| 110592 | `73 67 65 73 07 00 03 00...` | `sges`, v7, field value 3 |
| 112496 | `73 67 65 73 07 00 07 00...` | `sges`, v7, field value 7 |
| 516016 | `73 67 65 73 07 00 04 00...` | `sges`, v7, field value 4 |
| 638976 | `73 67 65 73 07 00 04 00...` | `sges`, v7, field value 4 |
| 667616 | `73 67 65 73 07 00 01 00...` | another `sges` prefix begins at byte +32 |
| 404695744 | `73 67 65 73 07 00 04 00...` | `sges`, v7, field value 4 |

Interpretation limits:
- The observed index offsets land on `sges` records in all seven samples, which is strong evidence that the RefTextures sidecar offsets address `sges` record starts.
- The exact meaning and widths of the variable fields after the magic/version are unknown. Do not label them as payload size, codec, or shader type without a format definition.
- `sges` has not been identified as a shader signature. No compression codec, record length, payload boundary, or member extraction method has been established.
- Do not feed these records to the `ptM#` parser or the `props.big.nx` table parser. No bytes have been changed and no extraction was attempted.

Next investigation: inspect all existing project/upstream code and known format references for the literal `sges` magic. If no authoritative definition exists, create a small read-only record-boundary hypothesis tool that prints candidate field values and checks the next indexed offset, without extracting or decoding payloads.


## RefTextures `sges` v7 field-word observations (2026-12-07)

The user repeated the seven 64-byte probes and additionally decoded the first 32 bytes as little-endian u32/u16 words. The repeated observations are:

| Sidecar offset | u32 words at +0x00 through +0x1C |
|---:|---|
| 0 | `73656773 00040007 00000000 00100810 001115c0 00125180 01134080 00000000` |
| 110592 | `73656773 00030007 00000000 001000a0 00110160 00120550 00000000 00000000` |
| 112496 | `73656773 00070007 00000000 00101ee0 00115470 011233e0 01131bf0 01131370` |
| 516016 | `73656773 00040007 00000000 001008f0 00111850 00125ac0 01136430 00000000` |
| 638976 | `73656773 00040007 00000000 00100270 001105e0 00121500 00135270 00000000` |
| 667616 | `73656773 00010007 00000000 00100010 fffffffb 3051867f 00000162 00000000` |
| 404695744 | `73656773 00040007 00000000 001006e0 00111410 00124d60 01132c50 00000000` |

The corresponding u16 prefix begins `6773 7365 0007 NNNN 0000 0000` where NNNN is the varying value (4, 3, 7, 4, 4, 1, 4). This is consistent with:
- bytes 0-3: ASCII `sges`;
- bytes 4-5: little-endian value 7;
- bytes 6-7: per-record 16-bit field (observed 1, 3, 4, 7);
- bytes 8-11: zero in all seven samples.

At +0x0C, +0x10, +0x14, and +0x18, some records contain values such as `0x00100810`, `0x001115c0`, `0x00125180`, `0x01134080`. These values superficially resemble packed addresses/offsets, but no base, endian transform, or semantic field definition is established. One sample (offset 667616) instead has `0x00100010, 0xfffffffb, 0x3051867f, 0x00000162`, so the apparent regularity is not sufficient to call these fields offsets or lengths.

The raw probe also shows the index offset 667616 begins with a record that has a second `sges` magic at +32. This remains compatible with a short record followed by a next record, but the actual boundary is not proved by the sidecar's next offset alone.

Do not implement a decoder based only on these patterns. The next diagnostic should compare each sampled record's candidate 32-bit words with known anchors:
1. the current sidecar offset;
2. the next sidecar offset;
3. the file size (404,799,372);
4. the distances between adjacent sidecar offsets;
5. possible offsets relative to the start of the file or record.
Report only exact matches, in-range candidates, and raw windows; do not seek/parse beyond file bounds or infer a codec.


## Read-only `sges` anchor-correlation tool

A new Termux-compatible helper, `scripts/la_noire_sges_probe.py`, compares the 32-bit words in the sampled `sges` v7 header against the current and next sidecar offsets, adjacent-offset distance, and archive size. It also checks whether the next indexed offset starts with another `sges` signature. It only reads the archive and index.

Run from the repository root on Android:

```sh
D="$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]/romfs/final/nx"
python3 scripts/la_noire_sges_probe.py "$D/reftextures_populated.big.nx"
```

The script validates that the companion sidecar parses completely, has no duplicate offsets, and is nondecreasing before inspecting the selected records. Its output is a correlation report only. In-range integer values are not automatically offsets or sizes, and even an exact match is not by itself a format definition. No decoder, extractor, or codec is implemented.


## Verified `sges` probe output from Termux (2026-12-07)

The user ran `scripts/la_noire_sges_probe.py` against the 404,799,372-byte `reftextures_populated.big.nx` and its 9,641-row companion index. The script confirmed the selected offsets are present in the index, the index remains strictly increasing and unique, and each tested offset begins with `sges` plus version 7. The next indexed offset also began with `sges` for each sample that had a following record.

Measured next-index gaps for the seven selected offsets:

| Current offset | Next indexed offset | Gap |
|---:|---:|---:|
| 0 | 110,592 | 110,592 |
| 110,592 | 112,496 | 1,904 |
| 112,496 | 516,016 | 403,520 |
| 516,016 | 638,976 | 122,960 |
| 638,976 | 667,616 | 28,640 |
| 667,616 | 667,648 | 32 |
| 404,695,744 | EOF (404,799,372) | 103,628 |

Across these samples, the candidate words at header offsets +0x0C through +0x18 did not equal the current absolute offset, next indexed offset, file size, or next-index gap. The final zero word at +0x1C also does not identify the record start. At offset 667,616, the +0x10 word is `0xfffffffb` and the +0x14 word is `0x3051867f`, both outside the archive's absolute byte range. The +0x18 word is `0x162`, an in-range value but with no established relation to the next offset.

Conclusions:
- The text sidecar's offsets reliably land on the observed `sges` v7 signature in all seven user-selected samples.
- The index defines ordered starts for named records/containers; the gaps are variable and cannot be interpreted as sizes unless the sidecar's entry semantics and any packing/child-record model are established.
- No tested header word correlated to the basic absolute/relative anchors checked by the probe. This does not rule out encoded, segmented, table-relative, or otherwise transformed values.
- The last selected offset's next boundary is EOF, not a missing or malformed magic. The CLI has been updated to display this condition as `NEXT_OFFSET_MAGIC EOF`.
- These results do not identify the `sges` record payload, compression scheme, or shader representation.

The regression test now checks that a synthetic pair of 32-byte `sges` records reports the next-index gap and signature, labels EOF separately, and leaves the archive bytes unchanged. The L.A. Noire workflow path filters now include the game-specific test directory, all `scripts/la_noire_*.py` helpers, the Android host source/config, and the title catalog files so follow-up parser/profile edits trigger the dedicated CI job.


## Bring-up status and Android build gates (2026-12-07)

This section separates the next deliverable from actual game support.

### What can be run from the Android-only environment

The user's Termux environment can run the read-only Python inventory/probe scripts, provided the repository checkout and extracted game dump remain on the phone. The documented survey helper copies `exefs/` and `romfs/` into a private folder with the flattened survey layout `base/exefs` and `base/romfs`. The original dump is left untouched. The repository's survey-only entry point is:

```sh
python3 scripts/build_ipa_from_nsp.py "$HOME/la-noire-survey-input" --survey-only
```

This path is not an APK build and does not prove compatibility. The main survey implementation reads the selected game's modules and RomFS manifest and writes a report in `<title ID>_survey/survey.md`. It may still require Python dependencies such as `lz4.block` and `capstone`; any missing dependency should be reported instead of bypassing survey checks.

### Why the current app catalogue cannot be edited to add L.A. Noire yet

`android/app/gradle.properties` defines `nxGames` as the release-supported title list. The Android Gradle build compiles hosts/runtime assets for those titles and requires each selected title's profile. This PR deliberately keeps `0100830004FB6000` out of `peanuts/release-titles.txt` and `nxGames` until its profile is real. Adding the ID alone would not make a working game build and can stop Gradle configuration/profile generation.

### Android dev APK feasibility from CI

The repository's phone-testing guide documents the APK's native on-device packer stage as `android/ondevice/build.sh`, then Gradle with `-PnxPackStage=<stage>`. That shell script is explicitly a zsh/Mac build script and requires an Android NDK plus several native tool outputs. The current GitHub Actions workflow `peanuts.yml` runs Linux tests and profile checks but does not build an Android APK or upload an APK artifact. No successful APK artifact was found in its current workflow run. Therefore a downloadable development APK has not been produced by this PR.

A future CI APK job would need to be deliberately implemented on a Linux runner with the Android NDK, JDK/Gradle, and a Linux-compatible replacement for the zsh stage build; it must build only an already-supported test title or a generic host that has valid runtime profile data. It must not quietly add the L.A. Noire title ID to the public catalogue.

### Technical completion gates for L.A. Noire

1. Run survey-only on the structured dump and inspect its complete report.
2. Identify the actual RefTextures `sges` v7 record schema from an authoritative parser/spec or corroborating binary examples. Current seven samples prove only that sidecar offsets land on `sges` magic/version 7; they do not establish field meaning.
3. Safely extract representative indexed `.chunkpack.nx` / `.chunk.nx` members with validated boundaries and hashes.
4. Identify shader source/container format and recover source files or valid runtime GLSLC captures. The three previously observed raw SPIR-V-magic hits were rejected by structural header checks.
5. Confirm each source/build ID and derive complete `game.tsv` and shader tables with repository tools.
6. Build a development APK through a validated Linux Android toolchain or a supported Mac build path, without publishing the title as supported.
7. Install that APK on the user's Android phone, record logs, and test launch/menu/gameplay plus graphics and stability.
8. Only after all gates pass: review the profile, add the title to supported/release lists, run all CI, and publish/merge through the normal project process.

Current state remains research-only. No supported profile, decoded RefTextures payload, verified shader map, Android APK, or L.A. Noire runtime test has been produced by this investigation.


## Survey helper accepts the existing survey layout (2026-12-07)

The user already has the relevant flattened directory shape at `romfs/` and `exefs/`. The survey preparation helper now accepts both:
- extracted title folder with `exefs/` and `romfs/`;
- an existing survey-layout folder with `base/exefs/` and `base/romfs/`.

For the second case it copies the existing base folders into a separate output folder's `base/` subdirectories; it does not recursively create `base/base`. The original input is not modified. Regression tests cover both input layouts and existing output safety.

For the user's current Termux paths, the direct source folder is expected to be the title folder containing the sibling `exefs` and `romfs` directories. Do not pass the `romfs/final/nx` folder as the title folder.

Suggested run, using a separate output folder to preserve the original:
```sh
cd "$HOME/peanuts-native"
TITLE="$HOME/storage/shared/Download/L.A. Noire [0100830004FB6000]"
OUT="$HOME/la-noire-survey-input"
python3 scripts/la_noire_prepare_survey_layout.py "$TITLE" --output "$OUT"
```
Then the repository survey-only command can inspect the prepared layout:
```sh
python3 scripts/build_ipa_from_nsp.py "$OUT" --survey-only
```
The survey may stop with a clear dependency/tool error if Termux lacks the required `lz4` or `capstone` packages. Do not silently skip the survey's module checks. No APK is produced by `--survey-only`.


## Termux survey preparation update (2026-12-07)

The user confirmed the prepared private survey copy has the expected top-level layout:
- `base/exefs` contains `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, and `subsdk2`.
- `base/romfs` contains `final/`.

The user also successfully installed the survey/build Python module prerequisites in Termux:
- Python 3.14.10
- Capstone 5.0.9 (within the required 5.x range)
- lz4 4.4.5
- fonttools 4.69.1

This confirms the previous missing-Capstone prerequisite is resolved in the user's Termux Python environment. It does not make the iOS IPA build runnable on Android: the full IPA pipeline still requires macOS/Xcode and its Apple toolchain. The next Termux action is only the survey-only report. After it completes, inspect `$HOME/la-noire-survey-input/0100830004FB6000_survey/survey.md`. Do not claim a game profile, shader map, APK, shader capture, or device gameplay validation from this prerequisite check alone.


## Survey-only report from Android Termux (2026-12-07)

The user successfully ran the survey-only step and shared the generated `0100830004FB6000_survey/survey.md`.

### Verified dump facts
- Title ID: `0100830004FB6000`.
- Display version is unavailable because this extracted dump has no control data.
- Program ID in `main.npdm` matches the folder Title ID.
- SDK: `1_3_1`; components `NintendoSDK_NVN-1_3_1` and `NintendoSdk_nnSdk-1_3_1`.
- Engine/API markers: NVN, Havok, FMOD.
- Code modules and build IDs:
  - `main`: `ea92897a5be7ae42838b00eeb7a63415`
  - `rtld`: `9d59969f4f93db2ffea727e959f69990`
  - `sdk`: `69eb4c1f08de11d8f4e9bbfb596b8472`
  - `subsdk0` (GLSLC): `c088cd66c9ca894455dbb31cb9ecb92d`
  - `subsdk1` (NintendoSDK_NVN): `307c150782376a71627df9307a618005`
  - `subsdk2` (nn::sf): `46359884e57ca335974c8c2c3bec549f`
- RomFS inventory: 80 files, 14.27 GB; 79 files under `final/nx`, one under `final`; extensions: 27 `.txt`, 27 `.nx`, 26 `.marker`.
- Instruction census decoded 3,897,606 instructions in `main`, 735,676 in `sdk`, 1,899,833 in `subsdk0`, 188,047 in `subsdk1`, and 14,584 in `subsdk2`; the report lists 18, 11, 10, 7, and 6 undecodable words respectively.
- The report's import comparison counted 356 new-only imports in `main` against the repository's old-game comparison set; 1208 host HLE hooks and 542 exports in the new game SDK were counted by the survey tool. This is a gap inventory, not proof that all imports are unresolved at runtime.
- `main` has 22 GLSL sources and calls `glslcCompile` in `subsdk0`; six GLSLC compiler output magic hits (`0x19866891`) were reported in `main`. These are leads for runtime/source shader handling, not validated extracted shader modules.
- The survey guessed provisional profile values (modules list, memory reservation/alias/stack, app pool and system resource) but these are hypotheses requiring toolchain and runtime validation, not an approved profile.

### Interpretation and blockers
- No display version can be established from this dump because control data is absent.
- The dump is base-only: no updates and no DLC were included in the user's earlier folder inventory.
- NVN means the profile/shader path must be checked against this repository's NVN shader chain and SDK 1_3_1 ABI; do not assume Mario's SDK 16 layout is compatible.
- GLSLC runtime capture is the appropriate next research route, but the user has Android only. The repository documents actual GLSLC capture as a Mac-host operation; the Termux survey does not execute that capture.
- Import counts are inventory comparisons, not evidence that each new-only symbol requires a new HLE implementation. Resolve exact symbols against current source/export lists and classify by actual use before writing hooks.
- No validated `game.tsv`, `shader_map.tsv`, extracted/validated shader set, profile, APK, installed build, or L.A. Noire launch/gameplay test has been produced by this survey.
- Keep PR #20 draft and keep L.A. Noire out of the supported release catalogue until these gates pass.

Next research gate: compare all six exact module build IDs and SDK 1_3_1 against the existing profile/build-ID registry; inspect the exact `glslcCompile` import/definition and how runtime capture is consumed by the Android host/build pipeline; then determine whether static shader outputs in `main` can be structurally delimited and validated. Do not manufacture shader-map rows from raw magic hits.


## Profile-classifier source audit (2026-12-07)

The survey's underlying facts were compared with the exact rules in `dm/games/profile_guess.py` and `scripts/build_ipa_from_nsp.py`:

- The graphics classifier chooses NVN when the main module imports `nvnBootstrapLoader`, unless the main module qualifies as Vulkan or OpenGL. The survey's engine/API markers and report identify this title as NVN.
- The runtime GLSLC rule requires all of: complete GLSL source(s) in main or source files in RomFS, `glslcCompile` imported by main, and a loaded module defining `glslcCompile`. The survey reports 22 GLSL sources in main and import/definition evidence in `subsdk0`.
- The survey function computes this decision from the extracted module symbols and manifest, and emits a note that those shaders are compiled at runtime. The final build recomputes shader sources from its extraction, then runs the NVN split/build path and the GLSLC capture step when classified.
- Therefore the source-level expected path is NVN + runtime GLSLC capture, with `subsdk0` retained as the compiler module if the import/export relationship survives the full loader analysis. This is a source audit against the repository classifier and the user's survey output; it is not a local execution of the classifier against the 14.27 GB user dump, nor proof of capture output validity.
- The capture hook calls the original guest `glslcCompile` first and saves only successful outputs with expected GLSLC magic and a bounded length when `DM_GLSLC_CAPTURE` is set.
- The Android `RuntimeShaders` implementation is in the codebase, but its automatic job path derives expected missing runtime shader counts and capture keys from a game's profile and shader map. Since L.A. Noire still has neither, the existing app flow is not yet available for this title without completing validated profile/map plumbing.

This audit intentionally creates no `game.tsv`, no shader map, no runtime capture files, and no supported-title catalogue entry.


## SDK 1.3.1 / NVN compatibility gate (2026-12-07)

A targeted source audit was completed for the survey's `sdk` build ID `69eb4c1f08de11d8f4e9bbfb596b8472` and SDK string `1_3_1`.

- None of the six surveyed module build IDs appears in `dm/tools/sdk_patches.py` as a registered SDK build, and that file has no SDK 1.3.1 entry. No existing registered SDK binary patch can be claimed to match this title.
- The NVN host selects Switch 1 API 53.313 for SDK major <= 10 and 55.15 for later SDKs by default (`dm/gfx/nvn/hle_nvn.c`), unless a validated `device_api` profile key overrides it. The current repository evidence documents later SDK families and specific games, but not this SDK 1.3.1 title's API requirement.
- Therefore do not infer `device_api=53.313` only from its low SDK version without checking the actual main binary's NVN API comparison. Likewise, do not apply any SDK 7/10/13/18/20 object or allocator patch without proving the matching instructions/layout on this exact `sdk` build.
- The survey confirms NPDM system resource is 0 MB. Thus the generic profile guess's non-virtual-address memory path is the starting hypothesis, not a measured device memory configuration. The final memory values still require post-rewrite module-size accounting and controlled runtime validation; no Mac heap check applies unless the actual code path contradicts the static signal.
- NVN compatibility must be audited per object/API: compare direct object allocations and writes from this exact SDK against host-side struct sizes/offsets; test shader GPU-code version negotiation; test device API major/minor; and verify texture, sampler, queue, sync and command-buffer ABI cases as present in this game.
- The six build IDs are not present in the current SDK patch registry. This is an evidence gap, not a reason to invent a patch or assume the base game build is unsupported by every general host implementation.

No `game.tsv`, SDK patch row, shader map, or release-catalogue entry is added by this audit.


## Next action for Android-only validation (2026-12-07)

The full profiler and capture pipeline cannot be completed by running the iOS build command inside Termux: the IPA path needs Apple's Xcode toolchain, and the game's NVN shader build/capture route is documented around the Mac host. The Android app contains a separate `RuntimeShaders` capture flow, but its job scheduling currently requires profile/shader-map data for runtime capture counts and controls.

Until the profile and map exist, the user's Android-only next contribution should stay read-only: preserve the survey copy, keep the original dump unchanged, and run only the standalone GLSLC dynamic-symbol probe if an independently useful cross-check is needed. Do not attempt to force capture by setting environment variables on an unrelated app build; without a validated profile and hook-enabled development APK, that would not produce trustworthy captures.

The next implementation change should be a research-only manual capture mode, gated behind an explicit development build flag and separate from the supported-title catalogue. It must not fabricate shader-map entries. Before implementing it, define its input/output contract, capture directory ownership, original-compile success checks, output magic/length validation, per-run isolation, process lifecycle, and how captured GLSLC binaries are consumed by the existing shader splitter.


## Termux dynamic-symbol probe verified (2026-12-07)

The user subsequently ran the repository's dynamic-symbol probe against the extracted ExeFS. The run reported:
- `main` imports `glslcCompile`;
- `subsdk0` defines `glslcCompile`;
- the matching host GLSLC hook is present in the source tree.

This closes the dynamic symbol cross-check gate: the game's main module imports the compiler function and the ExeFS module `subsdk0` supplies its definition. The evidence supports the existing source-level expectation that the NVN path uses runtime GLSLC compilation. It does not validate the binary capture hook on this title, prove a successful runtime shader output, or establish game compatibility.

The probe was adjusted for its Termux execution path and now emits actual tab-separated diagnostic rows. The title remains research-only and excluded from release catalogues. The remaining gates are still the exact NVN SDK 1.3.1 ABI/API checks, shader payload/capture validation, a real game profile and shader map, an Android development build, and device launch/gameplay testing.


## Completion checkpoint (2026-12-07)

Repository-only validation currently completed on the latest tested commit `045cbe07ab9e1e71277e524532974a96299630b3`:
- The dedicated L.A. Noire Android GLSLC workflow completed successfully and ran 39 tests, including all four dynamic-symbol probe unit tests.
- The `protected-files` workflow completed successfully.
- The workflow verifies the title remains excluded from `peanuts/release-titles.txt` and `android/app/gradle.properties`.
- The general `peanuts` workflow has not yet completed at the time of this checkpoint; its `peanuts/tests` step was still running. It must not be described as passed.

Technical status remains incomplete by design: no title `game.tsv`, shader map, validated GLSLC capture outputs, Android APK for this title, or device gameplay test exists. The current universal APK workflow only builds the release catalogue and cannot validly include this title while its profile is missing. Keep this PR draft and the title excluded until the remaining technical gates are satisfied.


## Follow-up diagnostic output correction (2026-12-07)

A further review found the GLSLC probe still had escaped-tab literals in its `MODULE_DEFINE` and `MODULE_SKIP` diagnostic rows, while its main import/export summary used actual tab separators. Those remaining rows have been corrected to actual tab characters. This is a presentation-only correction; the previously captured symbol evidence remains unchanged. The latest regression workflow must be checked again before treating this script revision as validated.


## Archive diagnostic test correction (2026-12-07)

The newly added regression test initially asserted the literal two-character sequence `\\t` instead of an actual tab character. CI exposed this assertion-only mistake: the diagnostic output already contained real tabs. The test assertion is corrected to check an actual tab; the scanner output fix itself remains in place.

## Repository validation checkpoint (2026-12-07, PR #20)

The latest repository head is `5ef07257117441734a6250e778adb0522e065c99`.
- The dedicated **L.A. Noire Android GLSLC hook** workflow completed successfully on this head. Its regression-test step and the check that the title remains excluded from the supported catalogue both passed.
- The normal `pull_request` **protected-files** workflow completed successfully on this head.
- The general `peanuts` workflow completed successfully on this head, including `peanuts/tests`, importer tests, and profile/runtime checks.
- The separate `tests` workflow and Python lint workflow were skipped by their configured conditions for this research-branch PR. Mac/iOS-specific jobs were also skipped; this repository validation did not produce an Android APK.

The PR remains research-only and draft. No validated title profile, shader map, runtime capture, Android installation, or device gameplay result has been produced. The title must remain excluded from release catalogues until those technical and device-validation gates are complete.

## Updated requested scope: Android APK bring-up and game.tsv (2026-12-07)

The user explicitly chose to defer `shader_map.tsv` creation and asked to add L.A. Noire to the Android Peanuts APK for a device trial. This is recorded as the target, but it does not waive the Android host/profile contract.

- The Android Gradle build checks that every title ID supplied via `nxGames` has a registered `dm/games/<title ID>/game.tsv`. A title ID alone is insufficient: the host is compiled with the selected game's profile, and the on-device packer also reads the profile's builds and runtime tables.
- Do not add `0100830004FB6000` to `peanuts/release-titles.txt`, the default `nxGames` property, or a release build until a buildable game profile exists.
- The repository has no uploaded `survey.md`, `romfs_manifest.tsv`, or raw ExeFS files for this title. The survey and module findings are presently in user-provided outputs/screenshots and this README only. Thus the repository's official `profile_guess.py` cannot yet be run against the complete actual data from the repository.
- A conservative helper `scripts/la_noire_make_provisional_profile.py` and unit tests have been added. It writes an identity-only provisional scaffold outside `dm/games`; it does not emit a runnable `game.tsv`, shader map, or build-ready profile, and intentionally reports `BUILD_READY=NO`.
- The dedicated L.A. Noire workflow passed on commit `02f5efea43fec66399eac01481589ad4bc416d3f`, including the new scaffold regression tests and the guard that keeps the title out of the supported catalogue. This is source/test validation only, not an APK build.

Remaining requirements before an Android bring-up APK can be built with this title:
1. Bring the complete survey/extraction into a reproducible folder and run `profile_guess.py` using the actual ExeFS and RomFS manifest.
2. Verify the exact NVN API/ABI and any required SDK compatibility changes; SDK 1.3.1 alone does not determine `device_api`.
3. Complete the minimum runtime profile keys and confirm the module list. Defer shader-map generation as requested, but do not invent any map rows or falsely label the profile ready.
4. Add an explicit, non-release Android bring-up configuration only after the host/runtime profile contract is met, then build and install that APK and test launch/gameplay on the user's Android device.

No L.A. Noire APK was produced by these source checks. Keep PR #20 draft and L.A. Noire excluded from the public supported-title catalogue.

## Survey profile scaffold hardening (2026-12-07)

A follow-up review found that the identity-only provisional scaffold originally accepted an incomplete module-build-ID map and would still print a partial scaffold. That is too permissive for the next profile-derivation gate: every module in the surveyed provisional load set must be identified by its exact build ID before the scaffold is emitted.

The helper now rejects the survey unless it contains exact build IDs for all six required modules: `main`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, and `subsdk2`. A regression test covers missing module IDs. The helper remains intentionally non-buildable, writes only outside `dm/games`, and continues to omit `shader_map.tsv` as requested.

This guard improves input completeness; it does not convert the scaffold into a runnable profile or establish Android compatibility. The original survey notes above remain the source of the known build IDs. Further profile generation still requires running the official classifier against the actual extracted ExeFS and RomFS manifest, then validating rewrite and runtime behavior.


## Experimental Android profile scaffold (2026-12-07)

A separate `game.tsv` is now present for a first packaging/loader experiment. Its known inputs are the surveyed main/module Build IDs, module set, `version.txt` RomFS marker, and classifier-derived memory values. The displayed build version is intentionally `UNVERIFIED`; the `v0` token is a provisional pack identifier only, not a claim that the dump is application version 1.0.0.

`device_api` is intentionally omitted because the exact main-binary NVN API requirement has not been proven. No SDK patch rows, title-specific code patches, shader map, or shader binaries are fabricated. The profile is not release-ready and does not imply that the game will render. The next test should determine whether Gradle can compile the host and whether the on-device packer accepts the surveyed dump; any failures must be logged rather than hidden.


## Android device log: first Prepare attempt (2026-12-08 01:26 WIB)

The uploaded device log from the Android 17 / vivo I2508 test confirms the launcher reaches Prepare and the build fails at the shader stage, not at application startup or due to memory exhaustion.

- Input: `L.A. Noire.nup`, 14 GB; no update is present; the job is `version: 0` (base-only dump).
- The app explicitly reports this as L.A. Noire 1.0, not the 1.2 build the current profile says it was tested with. The tester selected “Build anyway”.
- Main Build ID reported during rewrite: `ea92897a5be7ae42838b00eeb7a63415`.
- Current `game.tsv` only registers `v131072 / 1.2` with main `40f973ce3b5ec8d79551bfd61fdd4301`; that row must not be used for the base-only v0 dump.
- Rewrite completed 1000/1000 and split 80/80 (6 offline keys: 5 pixel, 1 vertex; one pair; no compute answers). Device had about 5.9 GB free, no process kills, and 329 GB free storage.
- Shader stage then failed closed because `shader_map.tsv` is absent. No shader-map bypass or placeholder was attempted.
- The rewrite log warns that build-gated cuts do not apply to main ID `ea92897a...` because that ID is not registered by the 1.2 profile.

### Required correction before the next device attempt

1. Do not choose “Build anyway” with this v0/1.0 base dump while the APK/profile is configured for 1.2.
2. Run a complete read-only survey against the exact v0 dump, and verify all six module IDs (`main`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, `subsdk2`) plus RomFS inventory. The uploaded job log only gives the main ID, so the other five IDs must not be guessed or copied from the 1.2 row.
3. Add a separate `build v0` row only after all module IDs and its base RomFS identity are verified. Keep the existing v1.2 row distinct.
4. Shader table generation remains deferred by the user's current scope. Therefore the Prepare pipeline must continue to report that shader work is blocked; it must not synthesize an empty `shader_map.tsv`, omit required facts/pairs, or claim the pack is playable.
5. When a matching 1.2 dump/update is supplied, test it with the 1.2 profile separately; do not reuse the v0 attempt's outputs.

This checkpoint does not establish boot, menu, or gameplay. PR #20 remains Draft and the title remains excluded from the release catalogue.

## Android runtime-capture log follow-up (2026-12-08)

Device log archive: `build-log-0100830004FB6000-20261208-015320-47744270d9674e85816a6ac4775843d5.zip`.

Observed on the tested base-only v0 dump (`main` Build ID `ea92897a5be7ae42838b00eeb7a63415`):
- Code rewrite completed 1000/1000 for the five modules attempted: main, subsdk0, subsdk1, subsdk2, sdk.
- Full RomFS split completed 80/80 files. It found 6 offline NVN shader keys: 5 pixel, 1 vertex; 1 pair; 0 compute answers.
- `shader_split.py` reported that `base/glslc_capture` does not exist / contains no captured GLSLC outputs. Thus actual runtime capture count remains zero.
- Prepare stopped at the shader-build stage because the profile's `shader_map.tsv`, `shader_facts.tsv`, and `shader_pairs.tsv` are absent. This is the configured fail-closed guard; no Vulkan shader translation started and there was no OOM or application crash in this log.
- The rewrite warns that the v0 main Build ID is not in the profile's only registered v1.2 row (`40f973ce3b5ec8d79551bfd61fdd4301`). Build-gated cuts did not apply.

### Capture pipeline diagnosis

The APK contains a post-Prepare `BuildService.stepRuntimeShaders()` hook, but the observed failure occurs inside `Prepare.run()` before `stepPrepare()` returns. Because `BuildService` calls `stepRuntimeShaders()` only after `stepPrepare()` returns, that runtime capture hook is unreachable in this current no-map first-pass failure. The configured provisional marker alone therefore cannot bootstrap the capture in this state.

The next implementation should add a strictly experimental, L.A. Noire-only capture bootstrap before the ordinary shader-table gate (or an equivalent PackService preflight hook), but only after the v0 identity is complete and validated. It must:
- verify the exact v0 IDs for all required modules (`main`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, `subsdk2`) and the matching RomFS identity; do not borrow IDs from v1.2;
- start the internal capture session with `DM_GLSLC_CAPTURE` pointing to an isolated per-title/per-dump directory, allow the game to boot, and persist a bounded time window;
- report compile attempts, hook successes, file writes, rejected outputs and capture counts separately;
- pass actual `.glslc` captures to `shader_split.py`, which must derive real keys and sources from the bytes;
- keep the normal Vulkan map/facts/pairs validation strict and fail closed if the runtime capture is empty or tables do not validate.

The existing 150-second automatic boot sweep only covers shaders emitted during the boot window. If the game's GLSLC calls occur only after a button press or during gameplay, add an explicit controlled input/interactive capture mode; do not treat an empty boot sweep as evidence that runtime compilation never happens.

Current status after this log: runtime GLSLC outputs captured = 0; no validated L.A. Noire shader tables; no claim of compatibility. The user will continue to provide device logs after APK retests.
## Preflight capture and build-ID diagnostics update (2026-12-08)

- Added an L.A. Noire-only preflight entry before `Prepare` so the development capture flow is attempted before the first no-map shader-stage guard.
- Added a strict identity gate: only registered v1.2 (`job.version=131072`) and its exact five rewritten module identities may enter this provisional capture. The base-only v0/1.0 dump seen in the 2026-12-08 log remains intentionally blocked until its own exact profile row and module identities are verified.
- The GLSLC host hook now logs compile attempts, rejected status/header, duplicate output keys, write failures, and verified successful `.glslc` writes separately.
- Added source regression tests for those diagnostics and included them in the dedicated hook workflow.
- Capture still uses the bounded boot window. It cannot prove or collect later gameplay-only compiles unless a controlled interactive capture mode is added; zero output after boot must be reported as zero, not as successful completion.
- The normal shader table and Vulkan validation gates remain unchanged; no placeholder `shader_map.tsv`, facts, or pairs were created.

Current next gate: workflow must pass, then run on a matching 1.2 dump to confirm the capture preflight actually invokes GLSLC and stores files. The known base-only v0 dump must not be forced through the v1.2 profile.


## Native shader package key verification — 2026-12-08

A read-only validation of the user's `lanoire_shader_tables.zip` against the exact production record format was completed before profile integration:

- 4,486 map rows: 920 vertex and 3,566 pixel.
- All four package streams parse to EOF with no trailing bytes; each record has `BTCDBTCD`, a valid 0x38-byte header, bounded code/control lengths, control magic `0x98761234`, and graphics code magic `0x12345678`.
- Per-record key calculation uses the production definition `sha256(key_ctl(control) + code)[:16]`, with `shader_key_skip=0+0`. Every table key matches its package record at the stated package/index; every package record is represented exactly once.
- This establishes internal package/map integrity, not proof that the source paths belong to the exact v0 device dump. The supplied .nvbin/GLSL file set totals 4,480 NVN and 21 GLSL source files.
- The facts file contains no data rows. The production `dmsh_facts.py` loader accepts an empty table and uses translator defaults for absent per-key facts. No compute shaders are listed in the map, so there are no compute group/shared facts to record.
- The pair file contains exactly two valid two-column rows and explicitly identifies them as single-stage padding pairs. The production pair loader accepts the two-column format; they will be retained as limited evidence, not represented as complete pipeline pairing.

Integration gate: before using this table in the Android packer, the profile must have a verified v0 module identity set matching the user's base-only dump. The existing game profile only confirms the main build ID; the other module IDs and full RomFS identity have not been independently verified. The native package/map validation must therefore not be mistaken for build identity validation. Keep all uploaded originals unchanged, do not add release support, and continue to fail closed on an unrelated build.


## Base v0 ExeFS module identity — 2026-12-08

The supplied `exefs.zip` was inspected directly. All six NSO module Build IDs are now recorded in the provisional v0 build row in `game.tsv`:

- main: `ea92897a5be7ae42838b00eeb7a63415`
- rtld: `9d59969f4f93db2ffea727e959f69990`
- sdk: `69eb4c1f08de11d8f4e9bbfb596b8472`
- subsdk0: `c088cd66c9ca894455dbb31cb9ecb92d`
- subsdk1: `307c150782376a71627df9307a618005`
- subsdk2: `46359884e57ca335974c8c2c3bec549f`

These are read from the NSO headers at offset `0x40`. This closes the module-ID inventory gap for the supplied ExeFS ZIP only. It does not yet independently bind the supplied shader package's RomFS source paths to this same base dump or confirm the base application's version metadata. Therefore the shader tables are not copied into the profile in this commit, and the title remains experimental / excluded from release support.


## User-approved experimental shader-table integration scope — 2026-12-08

The user explicitly approved including the uploaded shader package/table files now and testing them in the experimental application. Apply the user's supplied map and package as v0 experimental data, retaining the strict title/build gate and keeping the title out of release support. The user's app test is the next validation step for dump/profile correspondence; a successful APK build is not a gameplay claim.

The upload's native map/package layout passed byte-level integrity checks: 4,486 rows, 4,486 matching `BTCDBTCD` records, every recomputed `sha256(key_ctl(control)+code)[:16]` equals its map key, 920 vertex and 3,566 pixel. Facts has no data rows and is permitted to be empty by `dmsh_facts.py`; pairs has two valid explicit padding-pair rows and will be preserved as supplied. Do not infer any additional facts or pairs.



## SPIR-V upload intake — 2026-12-08

Two additional user uploads were inspected: `lanoire_spv_all.zip` and `lanoire_spv_test.zip`.

- `lanoire_spv_all.zip`: 4,486 `.spv` modules and 4,486 matching `.res.json` metadata files; no orphaned files. Metadata reports 3,566 pixel and 920 vertex modules, matching the 4,486 shader-table row stage counts.
- `lanoire_spv_test.zip`: one vertex `.spv` with one matching JSON metadata file.
- All 4,487 binary modules have SPIR-V magic `0x07230203`, version word `0x00010300` (SPIR-V 1.3), nonzero ID bound, schema 0, and a 4-byte-aligned file size. This was a header/metadata structural check, not a full instruction parser or `spirv-val --target-env vulkan1.3` validation.
- The JSON resource maps are useful translator/descriptor reflection input but are not the Switch-native package records expected by `shader_map.tsv` or the package reader. They must not be placed in `shaders.pkg/` or represented as fresh runtime GLSLC captures.

The upload is recorded as additional candidate evidence for the later Vulkan/translator validation stage. Existing profile shader map is still only a placeholder until the original full native table is committed; keep the title experimental and excluded from release.


## Experimental application test payload — source completeness check

The source uploads were re-opened from the original ZIPs on 2026-12-08. Native inputs contain 4,486 shader-map entries (920 vertex, 3,566 pixel), four package binaries, an empty facts table with a loader-supported comment-only header, and two explicit padding-pair rows. The map and all four BINs were read and recomputed locally: every package/index/key matches its package record; no trailing package bytes were found.

The SPIR-V archive contains 4,486 `.spv` and 4,486 matching `.res.json` files. The modules have SPIR-V 1.3 header words and passed a complete instruction word-count/bounds walk with no malformed modules; their resource metadata reports 920 `vs` and 3,566 `ps`. This does not replace the project's `spirv-val --target-env vulkan1.3` and translator/library build checks.

**Important:** the checked-in `shader_map.tsv` is not yet the full source table. The published branch copy was re-read and contains only a short partial prefix. It must not be used as evidence of a complete Prepare profile. The native package BIN files and SPIR-V modules have also not been committed as application inputs. Keep this profile experimental until full files are uploaded and the APK's Prepare step consumes them.