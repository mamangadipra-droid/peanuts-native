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

The relevant caller at `main+0x4c1de4` invokes internal function `main+0x68cfe0` with selector/index 0 and stores the returned pointer into a region descriptor at offset `+0x10`. The accessor at `main+0x68cfe0` selects an entry from an internal indexed pointer table and returns the entry's pointer field. On the failing path, that returned base pointer is null; later code carries a 10 MiB size in the descriptor and reaches the store above without validating the base pointer first.

This establishes the immediate failure mechanism: **a null region base is used in address arithmetic and then written through**. It does not yet establish why the indexed entry is empty, which subsystem owns the table, or whether the missing pointer is caused by a prior allocator/memory-initialization failure, profile configuration, or a game-specific assumption. Do not label this conclusively as the game heap or an allocator defect until the table's producer and expected initialization are identified.

## Additional memory-accounting evidence — 2026-12-05 23:52:10

A later device log (`0100801011C3E000-20261205-235210.log`, same main build ID) adds one distinct signal before module initializers:

```
[mem] SetHeapSize 0xc9400000 + modules 0x4200000 > app pool 0xcd500000 (used memory reported 0x4000000 + bss 0)
```

The requested heap plus the three modules exceeds the configured app pool. The module image total is 0x4200000 (66 MiB), while the reported used-memory baseline is 0x4000000 (64 MiB). The repository's separate `heap_signals` pool-check rule would round the module total to 66 MiB and propose `mem_used=0x4600000` (70 MiB, including its 4 MiB margin) **if the same failure is reproduced by the normal host heap check**. This is a candidate for the *used-memory accounting key only*, not a reason to enlarge the heap, alias region, reserve, stack, or app pool.

This line is **not** the helper's `SetHeapSize OOM: req ...` signal and supplies no alias-region high-water mark. It therefore does not determine the heap/alias split and does not explain the later write to `0x9fff30`. Confirm the exact profile and rewritten module sizes, then reproduce this pool-check line in the repository's normal heap-check run before changing `mem_used`. Keep the runtime crash diagnosis separate.

## Required diagnosis before runtime changes

1. Re-run profile generation against the exact user-supplied ExeFS and NPDM. Record the detected system-resource size, the main module imports (especially `nn::os::SetMemoryHeapSize`), each loaded module's image/BSS sizes, and the generated values.
2. When the profile has virtual-address memory and the game calls `SetMemoryHeapSize`, run the repository's normal host heap check and preserve its raw log. Use `profile_guess.heap_signals` only on those actual heap-check signals. The later device log contains a failed pool-fit line that suggests a 70 MiB `mem_used` candidate, but it is not the host heap-check result and cannot size the heap/alias split.
3. Confirm whether the device pack was generated from the same profile, rewritten module build IDs, and current source commit. Capture the generated profile and module fingerprints in the test report.
4. Trace the producer and initialization path for the indexed pointer table read by `main+0x68cfe0`: determine what should populate entry 0, whether that initialization ran, and which earlier call or mapping failure left its pointer null. Compare the same path with the host heap/allocator setup, including `nn::os::AllocateMemoryBlock` and `nn::os::SetMemoryHeapSize` call paths where relevant. Do not infer causality from imported-symbol presence alone.
5. Check whether the Android module rewrite changes or bypasses any allocation/mapping path that supplies this entry. Add a targeted regression test only after identifying a violated invariant.
6. Run the targeted test, the full relevant host/tool test suite, Android APK build, and on-device startup test. A green source test or CI package build alone is not evidence of gameplay compatibility.

## Remaining validation

- Generate Android runtime profile during the normal packaging build; check generated profile and title recognition.
- Run full shader discovery and translation against the user's own complete game dump. Inspect any missing sources and regenerate map/pairs/facts using the repository tools.
- Verify runtime memory and depth assumptions, ARM64 rewriting (including the previously reported jump-table failure), launch, rendering, and gameplay on Android. Do not mark playable before device tests.

Only metadata is committed; no game executable, shader binary, or ROM contents are included.

## ARM64 scheduled dispatch

The reported branch at main+0x496f20 was inspected in the supplied NSO. It uses a signed table entry, a 64-bit copy of the table base and a delayed indirect branch; the read-only table contains ten entries. The scheduled offset recognizer now follows that copy only when its reaching definition and original base are proven. Synthetic regression cases cover valid copies and clobbers. Full NSO rewrite and device execution have not been verified.
