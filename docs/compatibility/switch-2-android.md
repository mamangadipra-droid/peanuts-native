# Nintendo Switch 2 support on Android

## Current repository status

Switch 2 support is not a blank-slate feature in this repository:

- The upstream nxnative documentation records Donkey Kong Bananza as a Switch 2 title that runs on the Mac; iPhone and iPad are explicitly untested.
- The Android port already has a Vulkan shader translation/replay path. Its Android shader notes record a successful offline translation and SPIR-V validation of all 22,852 Donkey Kong Bananza shader keys.
- That shader result is not proof of Android gameplay. The same notes say the modules have not gone through Adreno's compiler and no Donkey Kong Bananza title frame has been drawn on Android.
- The Android porting notes also say the phone build has not yet been run end-to-end on the target device.

Therefore the immediate goal is to complete and validate the existing Switch 2 Android path, not to pretend a profile or a `profile.bin` alone enables Switch 2 games.

## Target device

- Device: iQOO 15R
- Memory: 12 GB (reported by the owner)
- GPU, driver version, Vulkan extensions/features and available memory budget: measure on-device before setting compatibility claims.

## Work plan

### 1. Establish a reproducible Switch 2 baseline

- Use a legally dumped Donkey Kong Bananza base game and matching update as the first reference title already documented by this repository.
- Confirm the title metadata, ExeFS layout, update version, and generated pack inputs.
- Build the Android pack and host from the same commit and record hashes for the game profile, shader library and APK.
- Keep Switch 1 regression tests in the same CI matrix.

### 2. Validate Android CPU and Horizon/HLE compatibility

- Audit the NSO rewriter and ARM64 execution assumptions against the Switch 2 title's actual modules.
- Audit the HLE implementations used by the title, including SDK 16 / NVN2 paths and synchronization semantics.
- Convert every runtime `[RED]` or unsupported-service report into a tracked implementation item with a minimal regression test.
- Do not invent title IDs, module build IDs, firmware data or profile values.

### 3. Finish the Switch 2 graphics path on Adreno

- Run the Android Vulkan self-test on the physical iQOO 15R.
- Validate required Vulkan features/extensions, descriptor handling, dynamic state, vertex input, null descriptors, and shader/pipeline creation on the actual Adreno driver.
- Run the Bananza shader library through the Adreno compiler; log failing shader keys and pipeline state.
- Fix NVN2/task/mesh and other Switch 2 graphics gaps based on real logs, not guessed compatibility flags.

### 4. Validate media, input, storage and performance

- Test audio, video, controller/touch input, suspend/resume, save paths, and game updates/DLC.
- Measure CPU/GPU frame time, memory use, thermal throttling and crashes during a sustained session.
- Add optional performance profiles only after a stable baseline exists; do not promise 60 FPS unless measured.

### 5. Expand beyond the reference title

- Add per-title profiles only for verified metadata and supported runtime features.
- Keep a compatibility record for each Switch 2 game: build/boot/gameplay status, graphics issues, performance and device tested.
- A successful build or shader translation alone must never be marked as playable.

## Acceptance criteria

Switch 2 Android support is considered demonstrated only when, on the iQOO 15R:

1. The app imports and prepares a legally owned Switch 2 game dump and matching update.
2. The title boots beyond the loader and reaches an interactive gameplay scene.
3. The Adreno driver compiles and executes the required shaders and pipelines without fatal errors.
4. Input, audio, saves and suspend/resume work in a sustained test.
5. Logs and test results are attached to the exact APK commit.

Until those checks pass, status remains **in development / not yet verified on Android**.
