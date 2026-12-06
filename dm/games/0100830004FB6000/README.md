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

## Remaining validation

- Confirm base-game and update version from installed application metadata; the PR's `1.0.0`/build identity must not be inferred from the RomFS date string alone.
- Confirm the RomFS and ExeFS belong to the same title/update build.
- Run on the target Peanuts Native build and record launch/menu/gameplay behavior and logs.
- Determine memory/runtime settings empirically.
- Generate and validate a real profile only after build identity and runtime results are established.

## Repository profile workflow discovered

The repository's documented new-title path is the automated survey in `scripts/build_ipa_from_nsp.py`. For a title without a registered `dm/games/<title ID>/game.tsv`, it writes a `<title ID>_survey/survey.md` report rather than building a supported pack. That report is intended to record module build IDs, SDK/engine/API markers, a RomFS file manifest, imports, instruction census, and provisional profile-key guesses.

The dump structure expected by the tool is a versioned folder with `base/` and optional `updates/<decimal version>/`, each containing `exefs/`, `romfs/`, and, in the console layout, `control/control.nacp`. The update's RomFS is the patched tree as the game sees it. The current phone screenshots and selected marker/offset files provide useful inventory evidence, but not the full manifest and module survey needed to build a valid shader/profile package.

## Next reproducible step

Run the survey-only path on a structured dump of the user's own game, keeping base and update versions distinct where available. Do not infer shader tables, memory constants, fixed patch addresses, or supported status from the partial inventory. Continue to profile bring-up and actual device testing only after the survey report is available.

## Survey-only results supplied on 2026-12-07

A fresh `scripts/build_ipa_from_nsp.py <dump> --survey-only` run completed successfully on the user's Termux device. The survey wrote a report at `0100830004FB6000_survey/survey.md` (8.7 KB). No game files were written by this survey-only pass.

### Confirmed executable and SDK facts

- Main NSO build ID: `ea92897a5be7ae42838b00eeb7a63415`.
- Other module build IDs:
  - `rtld`: `9d59969f4f93db2ffea727e959f69990`
  - `sdk`: `69eb4c1f08de11d8f4e9bbfb596b8472`
  - `subsdk0` (GLSLC): `c088cd66c9ca894455dbb31cb9ecb92d`
  - `subsdk1` (NintendoSDK_NVN): `307c150782376a71627df9307a618005`
  - `subsdk2` (nn::sf): `46359884e57ca335974c8c2c3bec549f`
- SDK is `1_3_1`; components are `NintendoSDK_NVN-1_3_1` and `NintendoSdk_nnSdk-1_3_1`.
- Main markers include NVN and Havok; FMOD is also present.
- RomFS inventory: 80 files, 14.27 GB, under `final/nx` (79 files) and `final` (1 file). Reported extensions: 27 `.txt`, 27 `.nx`, and 26 `.marker` files.
- The game uses NVN (main and subsdk1), and the report confirms 22 GLSL sources in main with `glslcCompile` called from `subsdk0`. This indicates runtime GLSL compilation and requires shader capture/validation in the Mac host; the existence of GLSL sources is not proof that all runtime shader variants have been captured.
- Main contains six GLSLC output magics (`0x19866891`); whether each is a complete compiler output must be determined by the shader split tooling rather than assumed.

### Runtime / host compatibility risks indicated by the survey

- The report's provisional load set is `main subsdk0 subsdk1 subsdk2 sdk`, in that order after main. This is a provisional guess, not a tested loader configuration.
- Main imports 356 symbols not imported by the comparison title used by the survey. Large areas include `nn::audio` (46), `nn::socket` (28), `nn::fs` (26), `nn::hid` (20), `nn::ssl` (19), `nn::oe` (14), `nn::account` (12), `nn::friends` (10), and `nn::sf` (10). These counts identify areas to investigate; they do not mean all 356 need new host hooks. Determine which calls reach unsupported services from runtime logs/backtraces, then implement only required public entry-point hooks.
- The SDK census reports SVC #1–#0x2b (with gaps), #0x2f–#0x33, #0x3c, #0x40–#0x45, and #0x4d–#0x7f among the SDK module's SVC sites. Confirm actual rewrite coverage and the semantics of any unhandled SVC before considering boot compatibility.
- The instruction census recorded x18 use in all modules, plus SDK accesses to `TPIDRRO_EL0`, `TPIDR_EL0`, and `CNTPCT_EL0`. Run the actual NSO rewriter and compare its output counts with the census before host bring-up.
- The survey estimates `mem_reserve=0x100000000`, `mem_alias=0x10000000`, `mem_stack=0x10000000`, and `app_pool=0xCD500000`. These are provisional profile guesses. Validate the heap and memory behavior through the documented Mac bring-up loop; do not treat these values as measured device requirements.
- The NPDM reports 0 MB system resource. The survey interprets this as virtual address memory disabled; keep this distinction when evaluating memory layout.

### Important SDK-specific caution

This game uses Nintendo SDK 1.3.1, not SDK 16. Do not copy modern NVN object sizes, service layouts, or API assumptions from newer games. Follow `docs/reference/nvn-objects.md` and verify each relevant guest/host object layout against this SDK's headers or disassembly. Also inspect the actual NVN API version queried by the game and whether the host's reported version passes its check.

### Next validation steps (not yet performed)

1. Confirm the exact base game and update identity, and verify the supplied ExeFS and RomFS belong to the same build. The survey correctly reports the display version as unknown because a dump folder alone has no control metadata.
2. Run `patch_nso.py` on every provisional module and compare the rewrite results with `insn_census.py`; resolve any unsupported system-register or SVC sites before attempting boot.
3. Inspect the NVN loader and the functions the game actually calls. Compare the requested NVN entry points and API version against the host, with SDK 1.3.1 layouts checked individually.
4. Complete a Mac host bring-up first. Capture runtime GLSLC shaders, inspect `[RED]` / `UNIMPL` messages and crash backtraces, and test the title menu and gameplay. Use the symptoms/reference docs for each failure.
5. Measure memory, module loading, audio, input, file-system and service behavior from runtime logs. Do not infer success from the static import list.
6. Only after those checks, create and validate `game.tsv` and the normal game profile. Keep the title out of the public supported-games catalog until a complete profile is launch-tested.

This section records the supplied survey output only. It does not establish that L.A. Noire boots, renders correctly, plays audio, or is supported by Peanuts Native.

## Android rewriter result: main module (2026-12-07)

The user ran the repository's NSO rewriter on the surveyed `main` module with `--target android`:

```text
spin wait search: in Python (libdmsh_rwspin.so: dlopen failed: library "libdmsh_rwspin.so" not found)
main {'window': 1, 'plain': 6505, 'cond': 161, 'pcrel': 23, 'svc': 89, 'spin': 13} cuts 0 obs 0 patch 300508 PATCH_OFF 0x2160000 slot_refs 6792 gates 102
```

The command reached the rewriter's write stage and printed its module summary. The missing `libdmsh_rwspin.so` message indicates that the optional native spin-wait search accelerator could not be loaded; the tool continued using its Python path. The output summary alone does not prove the output file exists or that the patched module boots on Android.

Recorded counts: 1 window, 6,505 plain sites, 161 conditional sites, 23 PC-relative sites, 89 SVC sites, 13 spin sites; 0 cuts, 0 observations; 300,508-byte patch area at `0x2160000`; 6,792 slot references and 102 gates.

### Follow-up checks still required

- Confirm the patched main output exists and has a plausible non-zero size; do not treat the printed summary as runtime validation.
- Run the same Android-target rewrite on `sdk`, `subsdk0`, `subsdk1`, and `subsdk2`, then compare every module's rewrite output/counts with the survey census.
- Investigate and resolve any unsupported instruction/SVC findings before host bring-up.
- The game remains research-only and has not been boot-tested.

## Android rewriter result: sdk module (2026-12-07)

The user ran `patch_nso.py` on the surveyed `sdk` module with `--target android`. The command reached the write stage and printed:

```text
function patch 'AddressRegionManager node area 1 GB → 62 MB' skipped: 0 matching functions (need exactly one) [repeated for its matching checks]
function patch 'AllocateAddressRegion: regions of 4 MB and more aligned to 2 MB, as SDK 20' skipped: 0 matching functions (need exactly one)
spin wait search: in Python (libdmsh_rwspin.so: dlopen failed: library "libdmsh_rwspin.so" not found)
sdk {'window': 7, 'plain': 4888, 'pcrel': 23, 'cond': 74, 'br': 2, 'ctr': 2, 'tpidrro_r': 47, 'cntpct': 33, 'tpidr_w': 3, 'svc': 104, 'tpidr_r': 2, 'obs': 2, 'spin': 5} cuts 0 obs 2 patch 229016 PATCH_OFF 0x770000 slot_refs 5190 gates 144
```

The rewriter proceeded to write its output despite skipping two function-specific patches. Those skipped patches target newer address-region allocation routines (including SDK 20 behavior) and must not be assumed necessary or safe to force onto this SDK 1.3.1 title; investigate their version-specific applicability rather than changing patch matching based on the log alone. The optional native spin-search library also failed to load, and the Python fallback continued.

Recorded rewrite counts: 7 windows, 4,888 plain sites, 23 PC-relative sites, 74 conditional sites, 2 branches, 2 CTR rewrites, 47 TPIDRRO reads, 33 CNTPCT reads, 3 TPIDR writes, 104 SVC sites, 2 TPIDR reads, 2 observations, 5 spin sites; 0 cuts; patch size 229,016 bytes at `0x770000`; 5,190 slot references and 144 gates.

This is static rewriter output only. It does not prove that every instruction/SVC is correctly handled, that the patched `sdk` output boots, or that the game is supported. Confirm the output file and compare rewritten counts against the survey before runtime tests.

