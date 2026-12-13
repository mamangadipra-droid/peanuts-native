# Persona 5 Strikers — experimental Android profile

Target: US base release 1.0.0 (v0), title ID `0100801011C3E000`. The main, SDK and subsdk0 NSO build identifiers match the supplied ExeFS; the supplied rtld was also inspected. The RomFS marker `data/motor_rsc/system.rdb.bin` was confirmed in the supplied data.

## Shader survey

The complete 522,123,431-byte system archive contains 11,692 IDRK records, including 11,556 G2S-type records. The local candidate table contains 22,976 distinct shader keys (20,188 pixel, 2,650 vertex, 138 compute); 100 evenly spaced keys were recomputed against the archive and all matched. These are structural results, not Vulkan translation or complete RomFS coverage. Existing IDRK/GLSLC readers should be used for full on-device discovery. Empty tables are intentionally provisional so the known partial inventory is not mistaken for a complete targeted map.

## Startup crash evidence — 2026-12-05

A device log from build `peanuts-native-0.1.11-dev` (commit `2731f6d5047b`) for the matching title ID and v0 modules reports:

- Readiness passed on vivo I2508 / Android 17 / Adreno 829 / Vulkan 1.4.363 with Turnip Gen8 V38-patched.
- All three modules were mapped and initialized; control reached `nnMain`.
- The process then crashed on the main guest thread with `SIGSEGV` / `SEGV_MAPERR`, a write to unmapped address `0x9fff30`, at `main+0x4c3d40` (LR `main+0x4c7650`).
- The log's last SVC was `0x1d`; audio had not opened and the crash preceded a first gameplay frame.

This narrows the failure to early guest startup / initialization. It does **not** establish that the Vulkan driver, shaders, heap size, or a specific game subsystem caused the fault.

## Static disassembly of the fault — exact supplied main NSO

The supplied `exefs/main` is NSO0 and its 32-byte build ID exactly matches the device log: `c4df04f647bdc727926348bd9a9918c89b2a8e6f000000000000000000000000`. The text, rodata and data segments were decompressed and their SHA-256 hashes matched the NSO header.

The instruction at `main+0x4c3d40` is:

```asm
main+0x4c3d30: sub x1, x9, #0xd0
main+0x4c3d34: add x9, x0, x1
main+0x4c3d38: adrp x10, ...
main+0x4c3d3c: add x10, x10, #...
main+0x4c3d40: str x10, [x9]
```

This matches the crash context: `x0=0`, `x9=0x9fff30`, and the region-size value in `x9` before the subtraction is `0x00a00000` (10 MiB). The store therefore targets `0 + (0x00a00000 - 0xd0) = 0x9fff30`, which is unmapped.

The relevant caller at `main+0x4c1de4` invokes internal function `main+0x68cfe0` with selector/index 0 and passes the returned pointer onward in a region descriptor. This accessor reads the pointer for a selected entry from a nine-slot **memory-region table**. The table is initialized by `main+0x68d8d0`, which calls the region allocator/initializer at `main+0x68d5a0`.

The startup caller order is important: `main+0x4c1b70` calls `main+0x68d8d0`, then initializes several indexed region descriptors through `main+0x4d49f0`; the later `main+0x4c1be0` startup routine queries region slot 0 at `main+0x4c1de4`. The region initializer at `main+0x68d5a0` first checks slot 0 (`[0x2ae1000 + 0xbe8]`). If empty, it calls the allocation helper at `main+0x3f0` with size `0x36400000` (868 MiB) and alignment `0x100000` (1 MiB), storing the returned pointer only if non-null. It then continues initializing other region slots. The helper at `main+0x3f0` dispatches through a host allocation callback stored in the `0x1e48000` global block; if the callback is absent or the allocation callback returns null, the helper returns null (and records an error) rather than providing a region base.

The getter at `main+0x68cfe0` later returns slot 0 as null, and the caller continues with the 10 MiB region descriptor until it writes through the null-derived address at `main+0x4c3d40`. This gives a concrete likely failure chain: **the 868 MiB region-0 allocation did not yield a pointer, but startup continued and later dereferenced/used the missing region base**. The static NSO proves the allocation request and unchecked continuation; the device log does not report the callback result or its error code, so it does not yet prove whether the allocation failed due to pool capacity, host callback setup, virtual-address mapping, or another allocator constraint. Do not simply increase heap or app-pool constants without capturing the allocator result and the host memory accounting.

## Region allocator follow-up

The nine-slot table is not merely a registry populated by unrelated services: `main+0x68d5a0` explicitly creates region backing allocations. It attempts slot 0 first with a 868 MiB request, then attempts other slots. `main+0x68d8d0` is the one-time guarded entry into this initializer. The startup sequence calls that guarded initializer before the later slot-0 lookup. Thus a simple missing-constructor theory is less likely than a failed backing allocation or a callback/mapping failure. The exact allocation return value is not present in the supplied crash log.

## Targeted runtime probe for region 0

The host already has a low-level guest instruction probe (DM_PROBE) that prints ARM64 argument registers and a backtrace, then executes the original instruction through a trampoline. The matching main NSO has safe probe points for the allocator entry, the callback-present path, the memory-manager setup function and its `AllocateMemoryBlock` result, and the returned region pointer:

```text
DM_PROBE=main:3f0,main:404,main:502480,main:5024a0,main:5024b0,main:5024bc,main:5024c8,main:68d5d8
DM_PROBE_ALL=1
```

- `main+0x3f0`: entry to the allocation helper. On the region-0 call, `x0` is the 1 MiB alignment and `x1` is the 868 MiB request. The same helper is also used earlier by the graphics setup for an 8 MiB request; distinguish calls by `x1` and the backtrace.
- `main+0x404`: the callback-present path, reached only when the helper's global pool-size guard at `[0x1e48000 + 0xe0]` is nonzero. This is a safe `mov` instruction; on a hit, `x8` has the loaded guard value.
- `main+0x502480`: entry to a separate memory-manager setup routine. It calls `nn::os::QueryMemoryInfo`, computes an aligned size, calls `nn::os::SetMemoryHeapSize`, then calls `nn::os::AllocateMemoryBlock`.
- `main+0x5024a0`: after the aligned-size calculation; `x19` is the size passed onward.
- `main+0x5024b0`: immediately before the `bl` to `nn::os::AllocateMemoryBlock`; this is the safe `mov x1, x19` instruction, with `x0` pointing to the local output pointer and `x1` holding the requested size.
- `main+0x5024bc`: reached only when `AllocateMemoryBlock` returns success (w0 = 0); `x0` is then the allocated memory-block pointer. The following call to `main+0x220` initializes the global memory-manager object at `0x1e48000 + 0xd8/e0/e8`, which makes the allocation helper's guard nonzero.
- `main+0x5024c8`: the setup routine's common epilogue. Comparing this hit with `main+0x5024bc` distinguishes a successful memory-block allocation from the error branch that skips global memory-manager initialization.
- `main+0x68d5d8`: after the slot-0 allocation's null check and optional store. `x0` is the returned region pointer: zero means the allocation did not provide slot 0; nonzero means it did.

The observed `main+0x408` instruction is `adrp x0, ...`, a PC-relative instruction. It is **not** a safe probe site and must not be used. The safe callback-present site is `main+0x404`.

The 2026-12-06 device log confirms the 868 MiB request and shows `x0=0` at `main+0x68d5d8`. It also records the old `main+0x408` probe as installed but never hit. Since `main+0x408` follows the `cbz x8, 0x420` at `main+0x400`, this is consistent with the pool-size guard being zero and the helper taking its null path. The `x8=0` printed at the `main+0x3f0` entry is stale because the global load has not executed yet; it is not evidence by itself.

Static control flow now narrows the missing initialization: `main+0x502480` calls `AllocateMemoryBlock` and invokes `main+0x220` to initialize the global memory-manager object only when that API returns success. The device log does not yet show whether this setup routine ran, what size it requested, or the API's result. The revised probes above capture those facts. Do not assume the separate `SetHeapSize` app-pool warning caused this API failure until the returned result and normal heap-check trace are known.

These sites were checked against the supplied matching-build disassembly: the probed instructions are ordinary `stp`, `and`, `mov`, `ldur`, `ldp`, and memory loads, not PC-relative instructions that the probe trampoline cannot safely relocate. This is diagnostic instrumentation only; it does not fix the startup failure. Capture the full log from one launch with these values and retain the existing device/build identifiers.

## Additional memory-accounting evidence — 2026-12-05 23:52:10

A later device log (`0100801011C3E000-20261205-235210.log`, same main build ID) adds one distinct signal before module initializers:

```
[mem] SetHeapSize 0xc9400000 + modules 0x4200000 > app pool 0xcd500000 (used memory reported 0x4000000 + bss 0)
```

The requested heap plus the three modules exceeds the configured app pool. The module image total is 0x4200000 (66 MiB), while the reported used-memory baseline is 0x4000000 (64 MiB). The repository's separate `heap_signals` pool-check rule would round the module total to 66 MiB and propose `mem_used=0x4600000` (70 MiB, including its 4 MiB margin) **if the same failure is reproduced by the normal host heap check**. This is a candidate for the *used-memory accounting key only*, not a reason to enlarge the heap, alias region, reserve, stack, or app pool.

This line is **not** the helper's `SetHeapSize OOM: req ...` signal and supplies no alias-region high-water mark. The current host implementation in `dm/host/hle_svc.c` returns `ResultLimitReached` when `size + module image` exceeds `APP_POOL`; the game's startup path is documented in that source as retrying in 2 MiB decrements. Therefore this log line may be the first rejected heap-size attempt rather than the final outcome. The supplied log has no later `[mem] heap ...` success line, so it does not show whether the retry succeeded. It does not determine the heap/alias split and does not explain the later write to `0x9fff30`. Confirm the retry outcome and reproduce this pool-check line in the repository's normal heap-check run before changing `mem_used`. Keep the runtime crash diagnosis separate.

## Device-log-derived app-pool accounting correction — 2026-12-06 01:05:42

The latest matching-build device log (`0100801011C3E000-20261206-010542.log`) reports the same pool-fit signal before the module initializers:

```text
[mem] SetHeapSize 0xc9400000 + modules 0x4200000 > app pool 0xcd500000 (used memory reported 0x4000000 + bss 0)
```

There is no later `[mem] heap ...` success line before the crash. The repository rule `profile_guess.heap_signals` recognizes this exact message when no later heap-open line exists. It rounds the 66 MiB module image total (`0x4200000`) to its 2 MiB accounting unit and adds its documented 4 MiB margin, yielding `mem_used=0x4600000` (70 MiB). The profile now reports that value for Persona 5 Strikers.

This is a **profile-level accounting correction**, not a larger heap or a device-RAM override. It changes the `GetInfo` used-memory value. From the device's logged values, the current heap request is 1 MiB over the pool once module images are included; increasing the reported used baseline from 64 to 70 MiB is expected to reduce the requested heap by 6 MiB and leave the image footprint inside the 0xCD500000 app pool. The targeted regression test runs the repository's actual `heap_signals` function against this exact log line and checks that the committed profile contains its calculated value.

This is the first runtime-profile change justified by the supplied device log. It is **not yet proof that the game boots**: the next Android build must confirm that the log reports a successful `[mem] heap ...` line and that the region-0 allocation at `main+0x3f0` returns a non-null pointer. If the 868 MiB allocation still fails after the heap is opened, continue with the allocator callback and mapping investigation; do not increase `mem_reserve`, `mem_alias`, `mem_stack`, or `app_pool` based on this signal.

## Required diagnosis before runtime changes

1. Re-run profile generation against the exact user-supplied ExeFS and NPDM. Record the detected system-resource size, the main module imports (especially `nn::os::SetMemoryHeapSize`), each loaded module's image/BSS sizes, and the generated values.
2. When the profile has virtual-address memory and the game calls `SetMemoryHeapSize`, run the repository's normal host heap check and preserve its raw log. Use `profile_guess.heap_signals` only on those actual heap-check signals. The later device log contains a failed pool-fit line that suggests a 70 MiB `mem_used` candidate, but it is not the host heap-check result and cannot size the heap/alias split.
3. Confirm whether the device pack was generated from the same profile, rewritten module build IDs, and current source commit. Capture the generated profile and module fingerprints in the test report.
4. Instrument or otherwise capture the result/error of the `main+0x3f0` host allocation callback when `main+0x68d5a0` requests region 0: size `0x36400000`, alignment `0x100000`. Confirm whether the callback is installed and whether it returns null; capture the allocator error code and mapping/pool accounting at that moment.
5. Compare the requested region with the generated runtime profile, NPDM system-resource size, module/BSS footprint, app-pool accounting, and the host's virtual-address reservation policy. The separate `SetHeapSize` pool-fit warning is relevant evidence to test, but it is not yet proven to be the same failure.
6. Check whether the Android module rewrite changes the allocator callback or region initialization path. Add a targeted regression/failure-propagation test after identifying the violated invariant; do not mask a failed region allocation by blindly changing memory constants.
7. Run the targeted test, the full relevant host/tool test suite, Android APK build, and on-device startup test. A green source test or CI package build alone is not evidence of gameplay compatibility.

## Remaining validation

- Generate Android runtime profile during the normal packaging build; check generated profile and title recognition.
- Run full shader discovery and translation against the user's own complete game dump. Inspect any missing sources and regenerate map/pairs/facts using the repository tools.
- Verify runtime memory and depth assumptions, ARM64 rewriting (including the previously reported jump-table failure), launch, rendering, and gameplay on Android. Do not mark playable before device tests.

Only metadata is committed; no game executable, shader binary, or ROM contents are included.

## ARM64 scheduled dispatch

The reported branch at main+0x496f20 was inspected in the supplied NSO. It uses a signed table entry, a 64-bit copy of the table base and a delayed indirect branch; the read-only table contains ten entries. The scheduled offset recognizer now follows that copy only when its reaching definition and original base are proven. Synthetic regression cases cover valid copies and clobbers. Full NSO rewrite and device execution have not been verified.


## Evidence boundaries and memory-layout guardrails

The reported app-pool line is **not the helper's `SetHeapSize OOM:` diagnostic**. It is a separate pool-fit observation and does not establish the outcome of the region-0 allocation. Do not infer a replacement memory layout from that line: keep `mem_reserve`, `mem_alias`, `mem_stack`, and `app_pool` unchanged until the normal heap-check trace and the allocator result are captured.

For the region-allocator probe, the successful `AllocateMemoryBlock` path at `main+0x5024bc` is reached only on success; the following call to `main+0x220` initializes the memory-manager globals used by the allocation helper, which initializes the memory-manager globals used by the allocation helper. The common epilogue at `main+0x5024c8` must be compared with that success-only site; the current device log does not yet establish which result occurred.
