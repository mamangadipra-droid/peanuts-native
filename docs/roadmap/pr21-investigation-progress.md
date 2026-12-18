# PR21 investigation progress log

**Date:** 2026-12-17  
**Status:** Active static investigation; not complete.  
**Scope:** Six original Android ARM64 libraries for L.A. Noire, title ID `0100830004FB6000`.

This log records evidence and investigation milestones for PR21. It does not change PR20, PR27, the game binaries, or implementation code.

## Protected evidence set

The six original binaries are retained unchanged and their SHA-256 identities were rechecked during this investigation:

| Library | SHA-256 |
|---|---|
| `libnxhost_0100830004FB6000.so` | `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6` |
| `libnximport.so` | `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003` |
| `libnxlaunch_0100830004FB6000.so` | `843125709cb21dc12b298742d85fc71929ea9514d7cb5415682d275bb94fe9b7` |
| `libnxpack.so` | `d8aee7f0d48616bc02518cb1b85edd45f8c787b08fce03ebe8ebeff3311331ca` |
| `libunoodle.so` | `043deac4a35228013a3943dd49982f5d9c8e18ff88e07f4fc575f6ab2c0a74da` |
| `libzbicdec.so` | `fa7cb470748b8f50c3fd0c1588fa00c8a1de5161186177a8a999eb92230974b1` |

## Verified findings — 2026-12-17

### libzbicdec.so — Findings 16

- Exports `zbic_decompress` at VA `0x191b8` and `zbic_error_name` at VA `0x19200`.
- Contains Zstandard 1.5.7 version text and Zstandard error messages.
- Dynamic undefined imports are libc allocation/memory routines; no dynamic `ZSTD_*` imports were found.
- `zbic_decompress` clamps its second register argument to `INT64_MAX`, calls internal routine `0x16634`, and converts an error-like result to a negative return through helpers `0x8fb4` and `0x8fcc`.
- Internal routine `0x16634` allocates `0x176e0` bytes for context/workspace, initializes it, calls `0x15e64` with the four saved register arguments, then cleans up.
- `zbic_error_name` returns `"no error"` for non-negative input; negative values are mapped through internal lookup `0x8fd8`.
- Exact exported prototype, argument order, and full return contract remain unproven. A one-shot Zstandard decode wrapper is a strong interpretation, not a validated ABI contract.
- No runtime frame decode was performed.

Detailed evidence: local artifact `PR21_decoder_static_findings_16.txt`, SHA-256 `2db544894fc94188c0bfe7ab7f808220a394a224e8d1bb2785225926533446b1`.

### libnximport.so ↔ libzbicdec.so — Findings 17

- NXIMPORT contains NCZ-related strings: `NCZBLOCK`, `NCZSECTN`, `NCZSECT2`, Zstd window-limit diagnostics, LZ4 block diagnostics, compression-table errors, and decompressed-section bounds errors. This establishes an NCZ section/block handling path, but strings alone do not identify its implementation.
- NXIMPORT DT_NEEDED includes `liblog.so`, `libz.so`, `libm.so`, `libdl.so`, and `libc.so`.
- Its dynamic undefined symbols include `inflateInit2_`, `inflate`, and `inflateEnd`; no undefined `zbic_decompress`, `zbic_error_name`, `ZSTD_*`, or `LZ4_*` symbols were found.
- A string scan found no `zbic_decompress`, `zbic_error_name`, `dlopen`, or `dlsym` text in NXIMPORT.
- Therefore a straightforward named dynamic import or obvious string-based loader path is not visible. This does not rule out function-pointer dispatch, hidden/internal code, or loading by another component.
- Previously observed zlib inflate call sites were in key and firmware-font contexts; they are not proven to be the NCZ block decoder.
- Direct NXIMPORT → `zbic_decompress` call edge: **not established**. Shared caller/loader/function-pointer relationship: **not established**.

Detailed evidence: local artifact `PR21_decoder_static_findings_17.txt`, SHA-256 `2a7fcae4c3fafed7dcacd9407a32cb4832d84e0938894f4a02260bb571e70a4d`.

### Earlier findings retained

- `libnxlaunch` directly imports/calls `nxhost_main`.
- `libnxpack` embeds Python 3.14 and runs Python tools through an isolated embedded-Python bridge; no evidence yet that the library itself is a game decoder.
- `libunoodle` contains a stream parser and dispatch paths associated with Kraken, Mermaid, and Leviathan IDs; visible LZNA and BitKnit dispatch targets are failure stubs in this binary.
- `libnxhost` contains an Oodle-related module/symbol-resolution path and Oodle job/serve diagnostics; a direct NXHOST-to-LIBUNOODLE call edge has not been established.



### NXIMPORT marker xref and libdl audit — Findings 18

- Rechecked the protected NXIMPORT binary identity: SHA-256 remains `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- ELF layout: `.rodata` VA/file offset `0x2550`, size `0x5b58`; `.text` VA `0x10c50`, file offset `0xcc50`, size `0x2fe00`.
- NCZ marker byte occurrences include `NCZBLOCK` at `0x2e40`, `NCZSECT2` at `0x31a8` and `0x5608`, and `NCZSECTN` at `0x4a79` and `0x5434`.
- Full dynamic undefined-symbol and relocation audit found no direct `dlopen`, `dlsym`, `dlclose`, or `dlerror` imports/relocations. The observed zlib JUMP_SLOT relocations are `inflateInit2_`, `inflate`, and `inflateEnd`.
- A first AArch64 disassembly xref sweep did not identify direct ADR/ADRP+ADD-style references resolving to the NCZ marker strings. This is a bounded negative result only; pointer tables, indirect address materialization, or other code paths remain possible.
- Consequently, NCZ strings remain string-level evidence; the executable NCZ parser and its block loop are not yet reconstructed. Direct NXIMPORT → `zbic_decompress` remains unproven.
- Local detailed evidence: `PR21_decoder_static_findings_18.txt`, SHA-256 `db0438b643405bb477b5fc83e61e34948749b3c54a79424c49adbd26e316ad34`.



### NXHOST dynamic-loader callsite classification — Findings 19

- Rechecked the protected NXHOST binary identity; SHA-256 remains `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6`.
- NXHOST has dynamic `dlopen`, `dlsym`, and `dladdr` symbols/PLT relocations.
- At VA `0x58e1b4–0x58e1d0`, code passes the string `libvulkan.so` to `dlopen` with flags `2` (RTLD_NOW), then passes `vkGetInstanceProcAddr` to `dlsym`. The returned pointer is stored and called indirectly to resolve further Vulkan functions.
- This classifies the observed dynamic-loader path as Vulkan initialization. It is **not** evidence that NXHOST dynamically loads ZBICDEC, Zstandard, or Oodle.
- No NXHOST → `libzbicdec` or NXHOST → `libunoodle` decoder-loading/call edge was established in this pass. Other loader callsites and indirect dispatch remain open.
- Detailed local evidence: `PR21_decoder_static_findings_19.txt`, SHA-256 `ce1004a242e09008dc8018a50f3fee15da865b4e2947b237a291da23d4567e32`.



### NXHOST loader callsite classification — Findings 20

- Rechecked the protected NXHOST SHA-256: `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6`.
- Dynamic relocations confirm `dladdr`, `dlopen`, `dlsym`, `dlerror`, and `dlclose` are available in NXHOST.
- Inspected callsites classify to the graphics stack: `0x58e1c0` opens `libvulkan.so`; `0x5bece4` opens `libnxadreno.so`; `0x5ec230` and `0x5ec248` open `libEGL.so` and `libGLESv2.so`; `0x5f0bac` opens/resolves the Vulkan path. The EGL/GLES initializer stores handles and later resolves requested symbols through `dlsym`, including an indirect branch through the resolved pointer.
- These inspected loader paths are graphics initialization/resolution, not evidence of ZBICDEC/Zstandard or LIBUNOODLE loading.
- Oodle markers and diagnostics remain present, but this pass did not establish an Oodle shared-library load target or direct NXHOST → `libunoodle.so` call edge. The Oodle job/serve flow remains a separate trace task.
- No runtime loading/decompression was performed; this is a bounded static callsite classification, not proof that no other indirect path exists.
- Detailed local evidence: `PR21_decoder_static_findings_20.txt`, SHA-256 `fc32793b0620601f6af2fee21eaa280bcdeeb990a248a4781ba955aa3e00452c`.

## Next investigation steps

1. Locate NXIMPORT code references to NCZ markers and reconstruct the NCZ section/block loop, including source offsets, compressed lengths, expected output lengths, codec fields, and bounds checks.
2. Inspect NXIMPORT references to libdl APIs through relocations and call sites, not only strings.
3. Check NXHOST for a possible ZBICDEC loading/dispatch relationship.
4. Reconstruct NXHOST Oodle job/serve state flow separately.
5. Map caller/callee edges and argument contracts before designing a decoder API.
6. Recheck original SHA-256 values after further inspection.

## Guardrails

- Static/read-only investigation only; no binary modification or runtime decode claim.
- PR20 rendering investigation and PR27 community integration remain untouched.
- PR21 is the six-library investigation; PR22 is the universal decoder; PR23 is EXE game support.
- Do not mark PR21 complete until call relationships, contracts, and test evidence are sufficient.


### NXHOST Oodle symbol resolution and indirect call — Findings 21

- Rechecked protected NXHOST SHA-256: `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6`.
- At VA `0x4f9114–0x4f9134`, code materializes the exact string `OodleLZ_Decompress` (string VA `0x632b5`) and passes it to helper `0x4f9c2c`. This is a code reference, not merely an unreferenced string.
- Helper `0x4f9c2c` uses bounded `memmem` scanning, retains up to 16 candidate offsets, and checks module metadata for MOD0 magic `0x30444f4d`; it calls parser helper `0x4fa04c`. The exact MOD0 table semantics are not fully reconstructed.
- On the successful resolution path, code computes a module-relative candidate address and stores it in global slot `[0x1c76000 + 0xa80]`; the associated symbol-name pointer is stored separately at `[0x1c76000 + 0xa78]`.
- At `0x4f9550–0x4f9598`, NXHOST loads the pointer from slot `+0xa80`, checks it for null, prepares a multi-register/stack argument set, and invokes it indirectly with `BLR x8` at `0x4f9598`. Together with the preceding exact symbol-name lookup, this is strong static evidence that NXHOST resolves and calls `OodleLZ_Decompress`.
- A distinct pointer in slot `+0xa88` is called at `0x4f9544`; it must not be conflated with the resolved Oodle symbol. Other callback slots `+0xa98`, `+0xaa0`, `+0xab0`, and `+0xaa8` are used in a chunk/counter-oriented decode-like pipeline, but their exact names and prototypes remain unproven.
- The trace does **not** identify the module image as `libunoodle.so`; no direct NXHOST → LIBUNOODLE edge is established. Exact C prototypes, argument meanings, ownership, and return semantics remain open. The string `OodleLZDecoder_DecodeSome` still needs its own xref/resolver trace.
- Static only: no runtime loading or decompression was performed. PR20 and PR27 remain untouched; PR21 remains active and incomplete.
- Detailed local evidence: `PR21_decoder_static_findings_21.txt`, SHA-256 `abf80038ddd049266f49176513760e2c8ff2af82b8e57d0ba266e905f6002fd2`.



### NXHOST Oodle streaming decoder lifecycle — Findings 22

- Rechecked protected NXHOST SHA-256: `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6`.
- At `0x4f927c–0x4f9288`, code stores the string VA `0x89eb1` (`OodleLZDecoder_DecodeSome`) as the discovered symbol name in global slot `+0xa78`, alongside four module-relative function addresses in slots `+0xa98`, `+0xaa0`, `+0xab0`, and `+0xaa8`.
- Slot `+0xa98` is called indirectly at `0x4f960c` with a codec selector and size-related argument; its returned size is checked.
- Slot `+0xaa0` is called indirectly at `0x4f9660` to create a decoder/context; null is treated as failure.
- Slot `+0xab0` is called repeatedly at `0x4f96d0` with decoder/context, input/output pointers, bounds, and progress fields. Returned counters are read and accumulated in a loop.
- Slot `+0xaa8` is called at `0x4f9710` with the decoder/context pointer before temporary memory is freed.
- This forms strong static evidence of a streaming-decoder lifecycle. Given the associated symbol-name string, `+0xab0` is strongly indicated as `OodleLZDecoder_DecodeSome`; exact identities of the other three functions and exact ABI prototypes remain unproven.
- This streaming path is distinct from the direct `OodleLZ_Decompress` pointer path (`+0xa80`, call at `0x4f9598`) and the separate pointer at `+0xa88` (call at `0x4f9544`).
- The originating module is still not identified as `libunoodle.so`. Static only; no runtime decode or device test. PR20 and PR27 remain untouched; PR21 remains active/incomplete.
- Detailed local evidence: `PR21_decoder_static_findings_22.txt`, SHA-256 `c5ca37b066da79121db41b1e00e724257700c2ee04fc098fa725484c075a689d`.



### NXHOST Oodle resolver metadata-to-address trace — Findings 23

- Rechecked all six protected binary SHA-256 identities; all remain unchanged.
- NXHOST forms the four streaming callback addresses by adding metadata-derived offsets to a module image base loaded from descriptor field `[descriptor+0x10]`. The resulting slots are `+0xa98`, `+0xaa0`, `+0xab0`, and `+0xaa8`; they are not fixed absolute code addresses.
- Resolver helper `0x4f9c2c` obtains a bounded image region from descriptor fields `+0x28` and `+0x30`, searches it with `memmem` for the requested symbol name, and retains up to 16 candidate offsets.
- The candidate path checks MOD0 magic `0x30444f4d`, reads a signed header-relative offset, and parses compact metadata records through `0x4fa04c`.
- `0x4fa04c` directly shows type-dependent reads: type 3 reads 32 bits, type 4 reads 64 bits, and type 0xb reads a sign-extended 32-bit value; it advances a caller-owned cursor and applies base/offset adjustment selected by flag bits. Other types enter an error path.
- This establishes that the Oodle streaming callbacks are resolved from structured metadata in a MOD0-bearing module image, rather than being hard-coded NXHOST addresses. Combined with Finding 22, slot `+0xab0` remains strongly indicated as `OodleLZDecoder_DecodeSome`.
- Exact metadata specification, module identity, descriptor producer, ABI prototypes, and whether the image is `libunoodle.so` remain unproven. No runtime loading/decompression or device test was performed.
- Detailed local evidence: `PR21_decoder_static_findings_23.txt`, SHA-256 `1ec1fb9dd1e0a2ddd5756ecca46602ef1600465a4159661fc6e0d30a83a20528`.



### NXHOST module registry and six-library ELF boundary inventory — Findings 24

- Rechecked SHA-256 identities for all six protected ARM64 libraries; all remain unchanged.
- In `nxhost_graphics_set` (entry VA `0x4f5d94`), NXHOST reads a module count through global pointer `[0xd08000 + 0xcd8]` and a module-record array through `[0xd08000 + 0xce0]`.
- Records are traversed with stride `0x2e0`; the first field is compared as a module-name string and field `+0x10` is used as the image base. Records are passed to resolver `0x4f9c2c`.
- The same function passes a selected record to the resolver with `OodleLZ_Decompress` at `0x4f9114–0x4f9134`, and later resolves the streaming callback offsets before adding them to the image base at `0x4f9244–0x4f9288`.
- This establishes that the Oodle resolver consumes records from NXHOST's populated module registry. The registry producer, exact matching module name, and identity of the image containing the callbacks remain unproven; in particular, no direct link to `libunoodle.so` is established.
- ELF boundary inventory: NXHOST depends on Android audio/media/log, math, dl, zlib and libc; NXIMPORT depends on log, zlib, math, dl and libc; game-specific NXLAUNCH depends on NXHOST plus Android/log/math/dl/libc; NXP ACK depends on Python 3.14/dl/libc; LIBUNOODLE depends on math/dl/libc; ZBICDEC depends on dl/libc. Export surfaces include NXHOST graphics/bridge functions, NXIMPORT ROMFS/NUP/ExeFS functions, NXLAUNCH JNI bridge functions, NXP ACK `dm_pack_*`, LIBUNOODLE `unoodle_main/unoodle_source`, and ZBICDEC `zbic_decompress/zbic_error_name`.
- DT_NEEDED and exports describe ELF boundaries only; they do not prove full internal call graphs or exclude indirect function-pointer relationships. No runtime loading/decode or device test was performed.
- Detailed local evidence: `PR21_decoder_static_findings_24.txt`, SHA-256 `7787ac03488c247bc793c917a0a241f5ad16e010b87dcfe09ca418b1eb30471f`.



### NXHOST pack.tsv header parser format and metadata fields — Findings 25

- Rechecked protected NXHOST SHA-256: `a01e5995d6e1e5c4d25e0a83e323a90800f789dc9e121a47c69fba396943abf6`.
- Parser entry `0x516DC8` opens the generated `%s/pack.tsv` path, reads lines with `fgets`, and calls `sscanf` at `0x516F10`.
- Direct byte extraction at the referenced format-string file offset confirms the exact parser format: `# %47s %lx`. The parser therefore recognizes comment-style key/hex-value directives, not only ordinary tab-separated module rows.
- Two directive names are independently confirmed: `PATCH_OFF` stores its parsed value at record offset `+0x1E8`; `IMAGE_SIZE` stores at `+0x1F0`.
- Additional branches write parsed values to record offsets `+0x200`, `+0x208`, `+0x38`, `+0x40`, `+0x20`, `+0x28`, `+0x30`, `+0x1B0`, `+0x1D8`, `+0x48`, `+0x50`, and `+0x58`. Their complete semantic names are not all decoded yet.
- A separate path parses an offset-like value with `strtoll` into `+0x1E0). A repeated-entry path allows up to eight 0x28-byte records, copying a string (bounded to 31 bytes) and storing an associated pointer/value at entry `+0x20`.
- This establishes that each module record contains structured metadata beyond its name. It gives us a concrete way to test whether a module image's offsets and size metadata match the resolver's descriptor fields, but it does **not** prove the affected installation has malformed metadata or identify the runtime root cause.
- Still required: decode every directive key, reconcile parser fields with the registry and resolver data flow, and inspect the actual installed `pack.tsv`. No runtime loading/decode or device test was performed. PR20 and PR27 remain untouched; PR21 remains active/incomplete.
- Detailed local evidence: `PR21_decoder_static_findings_25.txt`, SHA-256 `b6dc711ded86803adfe32d0cb9aeffb549423c2c49456bf2e892bdd72e1b346a`.


### Six-library ELF export/dependency verification and NXHOST directive cross-check — Findings 26

- Rechecked SHA-256 identities for all six protected ARM64 libraries; all match the established manifest.
- Independently re-read ELF headers, DT_NEEDED entries, and defined dynamic function symbols for NXIMPORT, NXLAUNCH, NXP ACK, LIBUNOODLE, and ZBICDEC; all are ELF64 AArch64 shared objects.
- NXIMPORT depends on liblog, libz, libm, libdl, libc and exposes ROMFS, NUP, ExeFS, key/font/icon, cancellation, and JNI importer functions.
- Game-specific NXLAUNCH explicitly depends on `libnxhost_0100830004FB6000.so` plus Android/log/math/dl/libc libraries. Its exports include lifecycle, input/motion, FPS/presentation, device, overlay, frame-generation, and Java bridge functions. This proves an ELF dependency, not a complete runtime call graph.
- NXP ACK depends on Python 3.14/dl/libc and exports `dm_pack_init/run/interrupt` plus JNI wrappers. LIBUNOODLE depends on math/dl/libc and exports `unoodle_main/unoodle_source`. ZBICDEC depends on dl/libc and exports `zbic_decompress/zbic_error_name`.
- NXHOST parser cross-check confirms additional directive comparisons including `BACK_OFF` and `BACK_LEN`, alongside previously confirmed `PATCH_OFF` and `IMAGE_SIZE`. Their complete record-field semantics are not assigned here without further data-flow validation.
- The export/dependency inventory does not establish that NXHOST calls LIBUNOODLE or ZBICDEC in the affected graphics path; nor does NXIMPORT's zlib dependency prove a particular asset decoder call path.
- Actual `pack.tsv`, module image, runtime loader trace, and crash reproduction remain unavailable. Root cause is not proven. PR20 and PR27 remain untouched; PR21 remains active/incomplete.
- Detailed local evidence: `PR21_decoder_static_findings_26.txt`, SHA-256 `e52bb18bf2c2d80888a9b0fc96f76409a979e9d0df653c49ede637b5fd4fa130`.


### NXIMPORT NCZ section/block parser reconstruction — Findings 27

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At VA `0x19F78`, code reads a 16-byte header from file offset `0x4000) through helper `0x133CC`, then compares the first 64-bit word against NCZSECT2 and NCZSECTN magic values.
- NCZSECT2 takes an explicit unsupported-newer-layout error path. NCZSECTN continues into table parsing.
- The NCZSECTN path reads a count/parameter, performs overflow and bounds checks, allocates a staging buffer and metadata arrays, then iterates 64-byte records. It inspects fields at record offsets `+0x08`, `+0x10`, `+0x20), and `+0x30); exact semantic names remain unresolved.
- After the section table, code checks for NCZBLOCK. If absent, it selects a fallback/legacy path. If present, it reads and validates a 24-byte block-table header, a codec/type byte, block count, and power-of-two block-size parameter, then builds block-size and physical-offset arrays with bounds checks.
- This establishes a parser for NCZSECTN plus optional NCZBLOCK metadata. It does not yet identify the codec dispatch target or prove a call into LIBZBICDEC.
- Detailed local evidence: `PR21_decoder_static_findings_27.txt`, SHA-256 `cd354e7cee6e0fd1d2adc9cc27633e0ad4055616959816a94d2efb4c9c810514`.

### NXIMPORT TLS range cache and key/XOR transform — Findings 28

- Rechecked all six protected binary SHA-256 identities; all remain unchanged.
- In the caller at `0x1A638), requested ranges are validated against context size. The code handles a leading partial 16-KiB chunk, passes the remaining range to `0x1B598), then passes the acquired bytes to `0x1B7C0).
- `0x1B598) initializes/retrieves a pthread TLS object, allocating a 56-byte per-thread state when absent. It derives a chunk index using context shift metadata, uses 16-KiB chunk geometry, maintains a reusable buffer, and grows it with `realloc` when required. It copies the requested in-chunk range to the caller.
- `0x1B7C0) is a separate routine. It binary-searches a sorted 0x20-byte record array, validates ranges and record type, obtains key material through helper `0x116A8), and applies a key-dependent XOR transform. SIMD and bytewise paths are both visible. The caller invokes this transform after range acquisition.
- This supports a two-stage mechanism: range/cache read, followed by key-dependent transformation. It is **not yet proven** that this is the NCZ block decode path; context and call-graph ownership must be resolved before assigning it to NCZ.
- Correction: `0x1B7C0) is the key/XOR transform, not the cache reader. `0x1B598) is the TLS-backed range/cache reader.
- Detailed local evidence: `PR21_decoder_static_findings_28.txt`, SHA-256 `d231ade98dff11f2e6eab691bbdb12fb3f35cd4978f06d495aafaeaa09686e65`.



### NXIMPORT NCZ per-block read/decode worker — Findings 29

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At VA `0x1BA18), a block worker reads the NCZ context's block count (`+0x574)), block-size parameter (`+0x578)), file size (`+0x538)), per-block expected output length array (`+0x588)), and per-block physical offset array (`+0x580)).
- It computes the final block length separately, checks/grows the output buffer with `realloc`, then reads the selected compressed block from the backing file through helper `0x133CC).
- If its reusable decode-context slot is null, it creates one through helper `0x34BEC). It then calls helper `0x35F00` with the context, compressed input, expected output length, and compressed block length. The returned byte count is checked against the expected block output length. Helpers `0x2F09C` and `0x2F0A8` participate in status/cleanup handling.
- This is the first concrete static link from the NCZ block metadata arrays to a per-block read/decode worker. The codec identity and implementation behind `0x35F00) are still unresolved; no zlib, ZBICDEC, or LIBUNOODLE relationship is claimed.
- Separate wrapper `0x1C858` allocates a temporary buffer and calls `0x154B0`, then formats an error through `0x1C75C` on failure. Its relationship to the NCZ block worker needs further call-graph tracing.
- Clarification to Findings 28: `0x1B7C0` is a separate section-record lookup/key-dependent XOR transform; it is not the NCZ block decompressor. `0x1BA18` is the per-block read/decode worker. The earlier cache/TLS interpretation is not used as proof of codec behavior.
- Detailed local evidence: `PR21_decoder_static_findings_29.txt`, SHA-256 `bf495e5c0afe6458d96270c466512b1a686ed19e4f6787d2c88c65ad0501694b`.
- Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.



### NXIMPORT block worker codec callback dispatch — Findings 30

- Rechecked NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Follow-up disassembly of helper `0x35F00` shows it is a dispatch/cleanup wrapper, not the codec body itself.
- It reads state at offsets `+0x75E8`, `+0x75F0), and `+0x7600) from its context. The nested state contains a callback pointer at `+0x6AC8) and an associated opaque pointer at `+0x6AD0).
- On the active path it loads the callback into `x28` and invokes it indirectly with `BLR x28`, passing the associated context pointer and either a nested object or its payload pointer. It then clears state fields and returns through common worker `0x357F4).
- A separate initializer at `0x360C8) allocates a large state object (size immediate `0x176E0)) and invokes `0x35F00) as part of initialization/cleanup sequencing. This supports a callback-driven codec/plugin architecture in NXIMPORT, but does not identify the callback implementation or codec.
- Combined with Finding 29, the NCZ per-block worker reaches a reusable context whose decode operation is indirect. The next critical task is to trace where the callback at nested state `+0x6AC8) is installed and whether it points to zlib, an internal codec, or a separately loaded module.
- No direct NXIMPORT → `zbic_decompress` edge is established. No runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched.


### NXIMPORT callback-pair semantics and correction to Finding 30 — Finding 31

- Rechecked NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Cross-references show context initializer `0x34B1C` loads a pair of function pointers from its input structure, calls the first with userdata and size `0x176E0`, then stores the pair at context offsets `+0x75B0` and `+0x75B8`, with userdata at `+0x75C0` (`0x34B1C–0x34BA0`). Parallel initializer `0x3773C` follows the same pattern.
- Consumer `0x37CE0` invokes `+0x75B0` with userdata and a requested byte count. Path `0x38AF8–0x38B44` invokes `+0x75B8` to release an object and `+0x75B0` to allocate a replacement. These callsites strongly support an allocator/deallocator callback pair.
- Nested object setup `0x3455C` copies a two-pointer pair to `+0x6AC0) and userdata to `+0x6AD0`. `0x34664` invokes the first callback to obtain memory and then performs `memcpy`; cleanup paths invoke the second callback. Thus nested `+0x6AC8` is a release callback, not evidence of a codec decoder callback.
- **Correction to Finding 30:** the earlier interpretation that `BLR` through nested `+0x6AC8` proves codec/plugin dispatch was too strong and is withdrawn. The surrounding allocation, copy, and cleanup paths identify this as an allocator/release interface. Helper `0x35F00` is consistent with lifecycle cleanup; it is not established as codec dispatch.
- Consequently, the actual decode operation used by NCZ worker `0x1BA18` remains unresolved. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge is established.
- Detailed local evidence: `PR21_decoder_static_findings_31.txt`, SHA-256 `019c6c4c1a1424d4b7d8bd3808f6e67e7ebe680755fb219feeb7532154d72d9c`.
- Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT NCZ worker reaches framed-stream parser — Finding 32

- Rechecked NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Worker `0x1BA18` calls `0x35F00` after reading the selected compressed block and ensuring a reusable context exists (`0x1BB10–0x1BB38`).
- Reinspection shows `0x35F00` is lifecycle cleanup/dispatch: it may release a nested allocator-backed object through its release callback, clears state, zeroes auxiliary arguments, and tail-branches to `0x357F4` while preserving the primary arguments (`0x35F00–0x35FF4`). The nested `+0x6AC8` callback is not codec dispatch.
- `0x357F4` is a substantial incremental framed-stream parser/decoder. It validates input bounds, maintains stream cursors/state, parses frame flags and variable-width fields, and calls internal helper `0x3686C` for one block mode (`0x35D14–0x35D30`); other branches use memory movement/fill and helpers `0x36A54`/`0x36C04` for further processing.
- The parser compares an input word's upper bits against constant `0x184D2A5` (`0x35900–0x35904`), strongly matching the conventional LZ4 frame magic byte sequence in little-endian form. Together with NXIMPORT's LZ4 diagnostics and absence of dynamic LZ4 imports, this makes an internal LZ4-frame processing path a strong hypothesis, but not yet a proven full codec identification.
- Next critical targets: reconstruct `0x3686C` (likely block operation; exact role unknown) and inspect `0x36A54`/`0x36C04` for checksum/validation semantics. Do not claim LZ4 API/prototype or successful decompression until those helpers are understood.
- Detailed local evidence: `PR21_decoder_static_findings_32.txt`, SHA-256 `7396a0c440778d2ecc017a23d032e4bc6f01e8114e408cf6769c0988a762205a`.
- No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT XXH64 checksum helpers and block-operation boundary — Finding 33

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Helper `0x36A54` maintains a streaming 64-bit hash state. Its constants `0x9E3779B185EBCA87` and `0xC2B2AE3D27D4EB4F`, four-lane 32-byte stripe processing, buffered tail, and state updates match the XXH64 streaming update algorithm.
- Helper `0x36C04` uses the same XXH64 prime constants, rotations, and avalanche sequence to finalize the state. This is high-confidence algorithm identification as XXH64.
- Parser `0x357F4` calls `0x36A54` at `0x35D54` and `0x36568` to update the state at context offset `+0x7538). It calls `0x36C04` at `0x35DE4` and `0x36364`, then compares the digest's low 32 bits with a 32-bit stream field; mismatch follows an error path.
- This makes the XXH64 checksum-validation role high confidence. The exact checksum scope (block, content, or other frame field) is not yet mapped completely.
- Block helper `0x3686C` is a separate path. It performs bounds/state checks and delegates to `0x39200`, `0x397CC`, and mode-dependent helpers `0x39BC4`, `0x3BBCC`, or `0x3CF54`. `0x39200` parses block header bits/size and checks source/output limits; `0x397CC` parses a variable-length field with input-bound checks. Exact codec/prototype remains unresolved.
- Combined with frame magic `0x184D2A5` from Finding 32, the evidence strongly supports LZ4-frame-compatible parsing with XXH64 checksum validation, but exact compatibility and checksum scope still require specification-level field mapping.
- Detailed local evidence: `PR21_decoder_static_findings_33.txt`, SHA-256 `c97c62515924eae01b97bf707386a6957944e4dbd0bab2c0547ff33264322df1`.
- Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT helper 0x3686C block parser and mode-dependent paths — Finding 34

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- `0x3686C` is called by the framed-stream parser at `0x35D2C` and `0x362DC); additional callers are present at `0x3D8BC` and `0x3D930`.
- Entry `0x3686C` uses context state rooted at `+0x7000), checks state flag `+0x75E0), enforces configured length at `+0x74F8), or a default 0x20000 (128 KiB) ceiling, and rejects an over-limit request with -72.
- It calls `0x39200`, which parses a structured header: low two bits select a mode/class, and further branches extract packed fields with explicit minimum-input checks and bounds/error returns. Exact field semantics remain unresolved.
- It also calls `0x397CC`, a bounded variable-length/packed-field parser. Its complete encoding semantics remain unresolved.
- The helper dispatches to substantial mode-dependent routines: `0x39BC4`, `0x3BBCC`, or `0x3CF54`. The latter routines maintain input/output cursors and context state and contain extensive bounds/error paths. Their exact algorithms and codec identity are not yet proven.
- This establishes `0x3686C` as a bounded structured-block parser/dispatcher, not a checksum helper. It does **not** yet establish that any selected routine implements the LZ4 block algorithm; literal/match/distance or entropy-table behavior still needs to be identified.
- Finding 32's frame-magic observation and Finding 33's XXH64 update/finalization evidence continue to support an LZ4-frame-compatible parsing hypothesis, but exact frame fields, checksum scope, and codec compatibility remain open.
- Detailed local evidence: `PR21_decoder_static_findings_34.txt`, SHA-256 `147d4abd140144a2e289dce7e8d12d7d1098ba8734f5fce548fa020173ccfc3b`.
- No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT shared table-driven bitstream setup — Finding 35

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Helper `0x397CC` reads a bounded signed/count field and a control byte, then extracts three two-bit selectors from that byte.
- It invokes shared helper `0x399EC` three times with distinct destination/context regions, table addresses, and parameter pairs (35/9, 31/8, and 52/9). The selectors are passed as mode values; each invocation is bounds/error checked before the input cursor advances.
- `0x399EC` has separate mode 0/1/2 paths. Its mode-1 path builds a compact record from an indexed table entry; mode 2 delegates to `0x36FC8` after validating the supplied table/input description. Invalid modes/parameters return errors.
- The large paths `0x39BC4`, `0x3BBCC`, and `0x3CF54` share bit-buffer/cursor setup and consume context/table state. This strengthens the interpretation that NXIMPORT contains table-driven bitstream decoding machinery.
- Exact table semantics and codec family remain unresolved. Do not call this Huffman, FSE/ANS, LZ4 block, or any other named codec until table construction, output writes, and literal/match/distance behavior are traced.
- Detailed local evidence: `PR21_decoder_static_findings_35.txt`, SHA-256 `e91503060ab12da4c1f7ea6baec86ea95b44e4ecf558862123d74ac5a48aceb4`.
- No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT helper 0x36FC8 code-length table construction — Finding 36

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Helper `0x36FC8`, called by the mode-2 path of `0x399EC`, receives a signed 16-bit per-entry array plus symbol/table inputs and table-width parameters.
- It iterates the signed 16-bit values, treats `-1` specially, maintains per-length counters, initializes lookup-table regions (including SIMD table initialization), and fills slots using length-dependent indexing.
- Its final construction loop uses `CLZ`-derived bit positions, increments per-length counters, and writes compact records containing code/bit-length-related values, byte-sized symbols, and 32-bit table values.
- High-confidence interpretation: `0x36FC8` builds a code-length-driven decode lookup table, strongly consistent with a Huffman-style table builder. This identifies a Huffman-style component inside NXIMPORT; it does **not** identify the outer block codec or prove LZ4 compatibility.
- The three tables passed through `0x399EC` are not yet mapped to literal/length, distance, or code-length alphabets. Their consumers and symbol semantics remain unresolved.
- Detailed local evidence: `PR21_decoder_static_findings_36.txt`, SHA-256 `fa0d0db796a9e8600d5dc1e66b7b0422f772a01d83e669bc283c3203b10975b0`.
- No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT decode lookup consumption and output-copy paths — Finding 37

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- In `0x39BC4`, the decode path initializes three table cursors from context fields `+0x75A8`, `+0x7690`, and `+0x7698`, then prepares bit-buffer state from the input stream.
- At `0x3A020–0x3A05C`, it indexes three distinct tables. Each record uses an 8-byte stride and fields at offsets `+0x00` (16-bit), `+0x02` (byte), `+0x03` (byte), and `+0x04` (32-bit), matching the record layout written by `0x36FC8` at `0x37200–0x37218`.
- At `0x3A068–0x3A100`, the routine consumes additional bit fields according to per-record byte values, updates the bit count, and combines extracted values with 32-bit table-derived values. This directly establishes that `0x39BC4` consumes the lookup records built by `0x36FC8` during bitstream decoding.
- The routine extracts fields from a buffered 64-bit input word, updates byte/bit cursors, checks input bounds, and branches to error paths when bit counts or source ranges are invalid.
- It writes decoded data into an output buffer and includes scalar/vector copy loops plus overlap-aware copy paths around `0x3B468–0x3B5F0`. This is compatible with history/reference copying, but the exact token grammar and whether the copy is a match/back-reference are not yet proven.
- High confidence: `0x39BC4` is a table-driven bitstream decoder consuming the records produced by `0x36FC8`, and it emits output bytes. The three tables are not yet assigned semantic roles.
- Do not label the tables literal/length, distance, or code-length tables, and do not name the block codec. The earlier LZ4-frame-compatible hypothesis remains unproven as an identification of the block codec.
- Detailed local evidence: `PR21_decoder_static_findings_37.txt`, SHA-256 `6db357c925bacab6aacdfe73c73c0c683b3d4d953a060bc6c83d3376677fa9aa`.
- No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` call edge established. Static only; no runtime decode/game/device test or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT comparison of decoder paths 0x39BC4, 0x3BBCC, and 0x3CF54 — Finding 38

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Dispatcher callsites at `0x369E4`, `0x36A0C`, and `0x36A14` select three distinct routines: `0x39BC4`, `0x3BBCC`, and `0x3CF54`. They are separate code paths, not aliases.
- `0x3BBCC` initializes state and loads context fields including `+0x75A8` and `+0x7698`; it performs bounded bit-buffer parsing. At `0x3D2DC–0x3D30C`, it computes three record addresses using 8-byte index scaling, then reads fields at `+0x00` (16-bit), `+0x02` (byte), `+0x03` (byte), and `+0x04` (32-bit). This matches the record layout previously observed in the `0x36FC8` builder and `0x39BC4` consumer.
- At `0x3D314–0x3D3BC`, `0x3BBCC` conditionally extracts additional bit fields using record byte fields, adjusts bit counts, and combines extracted values with 32-bit record values.
- `0x3CF54` is a distinct routine. Its initial input cursor depends on context state at `+0x683C/+0xE64`: when nonzero it loads `+0x7690`; otherwise it derives a cursor from the supplied input pointer and offset. It also loads `+0x75A8` and `+0x75C8` for bounded setup.
- In `0x39BC4`, output-copy paths around `0x3B1BC–0x3B248` and `0x3B468–0x3B5FC` derive a source position from a maintained source cursor plus decoded state, check it against a context boundary, and copy bytes/vectors into the advancing output pointer. Overlap-aware paths are present. This establishes history/reference-style copying at the memory-operation level, but not the exact distance/length grammar.
- High confidence: `0x39BC4` and `0x3BBCC` consume three 8-byte lookup-record streams with the same field layout. Medium confidence: the three routines are related decoder variants/modes within one structured bitstream subsystem. Their exact mode distinctions and symbol grammar remain unresolved.
- Do not assign table roles (literal/length/distance/code-length) or name a codec family yet. No NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` call edge is established.
- Detailed local evidence: `PR21_decoder_static_findings_38.txt`, SHA-256 `a8b95c0fc9a919df8b9d6ef883cd37bca12151d5303e8cf0796459205ed9fb3c`.
- Static only; no runtime decode, game/device test, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### Correction and complete table-consumer address map — Finding 39

- Correction to Finding 38: the three-record lookup sequence at `0x3D2DC–0x3D30C` belongs to `0x3CF54`, not `0x3BBCC`. The earlier routine attribution was incorrect; the record-layout observation remains valid.
- Reinspection found two three-record lookup sequences inside `0x3BBCC`: `0x3BF7C–0x3BFB4` and `0x3C84C–0x3C884`. Both scale indices by 8 and read record fields at `+0x00) (16-bit), `+0x02/+0x03` (bytes), and `+0x04` (32-bit).
- The corresponding sequence inside `0x3CF54` is at `0x3D2D0–0x3D30C`, with the same index scaling and field layout.
- Together with `0x39BC4` at `0x3A020–0x3A05C` (Finding 37), all three decoder paths now have direct evidence of consuming the same compact 8-byte lookup-record layout.
- High confidence: the three routines share a table representation or compatible table-driven decoding subsystem. This does not prove identical symbol grammar, table roles, or codec family. The two lookup phases inside `0x3BBCC` need separate tracing.
- Detailed local evidence: `PR21_decoder_static_findings_39.txt`, SHA-256 `7bc0ea3b6cda192f66b23912d6d12c6e80e53059c4839a8befd917cc6a07f254`.
- Static only; no runtime decode, game/device test, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT lookup phases and overlap-sensitive output copying — Finding 40

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- In `0x3BBCC`, the first three-table lookup phase is at `0x3BF70–0x3BF84), with record field reads at `0x3BF88–0x3BFB4`. It combines lookup-derived values with extracted bit fields at `0x3BFBC–0x3C040`.
- A second distinct three-table lookup phase occurs at `0x3C840–0x3C854), with the same 8-byte record field reads at `0x3C858–0x3C884`. It repeats bit extraction and updates table index/base pairs at `0x3C888–0x3C9B0`. The two phases must be traced separately.
- In `0x3CF54`, three index/base pairs are restored at `0x3D2C4–0x3D2D8`, scaled by 8, and consumed at `0x3D2DC–0x3D30C` using the same record layout.
- Output-copy logic in `0x3CF54) forms an output-relative address at `0x3D494` and a related source-relative address at `0x3D49C`, performs range checks at `0x3D4A0–0x3D4B8`, and includes vector-copy and overlap-sensitive handling. A bounded `memmove` path is visible at `0x3D504–0x3D50C`.
- High confidence: all three major paths consume the same compact 8-byte lookup-record representation; `0x3BBCC) has at least two distinct lookup/bit-extraction phases; and `0x3CF54) performs bounded output copying with overlap handling.
- The memory operations do not yet prove that particular fields encode match distance/length. Table roles, exact symbol grammar, and inner block codec remain unresolved. Frame-magic/XXH64 evidence supports only an LZ4-frame-compatible outer-framing hypothesis, not identification of the inner block grammar.
- Detailed local evidence: `PR21_decoder_static_findings_40.txt`, SHA-256 `dcc3063035461ad21c3ecfe14c7907e6cb574848492bd6efadab44996f530b32`.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT shared bit-mask lookup used by decoder paths — Finding 41

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Decoder code references VA `0x7f84` as a 32-bit indexed table (for example, `0x3c954–0x3c984` and `0x3d3d4–0x3d404`). ELF section mapping places this address inside `.rodata`.
- Direct little-endian inspection confirms entries 0–31 are `(1u << n) - 1`: `0x00000000, 0x00000001, 0x00000003, ... 0x3fffffff, 0x7fffffff`. This is a low-bit mask table.
- The decoder shifts a buffered 64-bit value by computed bit offsets, ANDs it with mask-table entries, and adds the extracted values to evolving lookup indices. Both `0x3BBCC` and `0x3CF54` reference the same mask table, supporting shared bit-extraction machinery.
- High confidence: the table is used to mask variable-width fields extracted from the bit buffer. This supports, but does not fully assign, the bit-width/bit-offset roles of fields in the shared 8-byte lookup records.
- Words following entry 31 are not included in the mask-table identification. Exact table-field semantics, symbol meanings, token grammar, and codec family remain unresolved.
- Detailed local evidence: `PR21_decoder_static_findings_41.txt`, SHA-256 `c290e0ea17df7259d5e873928f8c4007cb293162459399e54aa65137ec09f589`.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT 0x36FC8 lookup-record field provenance — Finding 42

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Reinspection of builder `0x36FC8` shows callers at `0x36E58`, `0x36EC4`, `0x36F2C`, and `0x39A90` pass a code/length-like input array in `x1`, a 32-bit value table in `x3`, a byte array in `x4`, and workspace/state in `x6`. The callers use distinct `x3/x4` tables and width parameters.
- In the final record-fill loop `0x371DC–0x37218`, the builder emits an 8-byte record. At `0x37200`, a byte derived from the CLZ/parameter calculation is written at record `+3). At `0x37204–0x37208`, a derived 16-bit value is written at `+0). At `0x3720C`, a byte loaded from caller array `x4[index]` is written at `+2). At `0x37210`, a 32-bit value loaded from `x3[index]` is written at `+4). The record cursor advances by 8 bytes at `0x37218`.
- Consumer `0x39BC4` reads halfword `+0), byte `+2), byte `+3), and word `+4) at `0x3A020–0x3A05C); Findings 39–40 establish the same layout in `0x3BBCC` and `0x3CF54`.
- High confidence: record `+2) is sourced from a caller-provided byte array; `+4) from a caller-provided 32-bit array; `+3) from the code-length/CLZ calculation; and `+0) is a derived 16-bit value. This directly strengthens the code/lookup-table interpretation and Finding 36's Huffman-style table-builder hypothesis.
- The semantic identities of the caller arrays and exact meanings of the 16-bit/32-bit fields remain unresolved. Do not label them literal/length, distance, canonical code, or base offset until caller data and consumer arithmetic are traced end-to-end.
- Detailed local evidence: `PR21_decoder_static_findings_42.txt`, SHA-256 `3654419a17ac911f94147cbc809a575a4472917a6a2c1e3e57c0ca77c9180dff`.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT 0x36FC8 caller-supplied table pairs and read-only data mapping — Finding 43

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The caller at `0x36E3C–0x36E58` passes fixed .rodata tables `x3=0x7800` and `x4=0x7880` to `0x36FC8`; the next caller at `0x36EA8–0x36EC4` passes `x3=0x78A0`, `x4=0x7974`; the third at `0x36F10–0x36F2C` passes `x3=0x79AC`, `x4=0x7A3C`. Each call uses a distinct destination/context offset while sharing the input/workspace pattern.
- Read-only bytes confirm `0x7800` is a 32-entry 32-bit sequence beginning `0,1,1,5,13,29,61,125`; `0x7880` is the byte identity sequence `0x00–0x1f`. `0x78A0` and `0x79AC` are distinct 32-bit sequences; `0x7974` and `0x7A3C` are distinct compact byte sequences with leading zero-filled regions.
- A separate caller at `0x39A90` supplies dynamic `x3/x4` arrays, so the three fixed .rodata pairs do not represent every builder invocation.
- High confidence: three concrete immutable table pairs feed the shared lookup-record builder, narrowing the provenance of some record fields and showing reuse of the builder with distinct table contents and destinations.
- The exact alphabet/table roles remain unproven. Do not assign literal/length, distance, code-length, canonical-code, or base-offset semantics without complete data-flow validation. The dynamic arrays at `0x39A90` remain a separate trace target.
- Detailed local evidence: `PR21_decoder_static_findings_43.txt`, SHA-256 `087a31b318b07aa146ed5d1054839ce8baad06e7cb484d161154f200f07d23a8`.
- Static disassembly and byte inspection only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT correction: 0x39A90 forwards caller tables, not proven runtime-generated arrays — Finding 44

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Correction to Finding 43 wording: the `x3/x4` inputs at builder callsite `0x39A90` are dynamic in the sense that they arrive through registers/stack arguments, but the inspected caller chain shows they are forwarded table pointers, not evidence of arrays generated at runtime.
- In `0x397CC), the third `0x399EC` invocation prepares `x7=0x79AC` at `0x39920–0x39924` and stores `x12=0x7974` plus `x11=0x7D7C` in the outgoing stack argument area at `0x39948`. The first invocation similarly supplies `x7=0x79AC` and stack table pointers `0x7A3C/0x7A6C) at `0x39850–0x3987C`; the second supplies `x7=0x7800` and `0x7880/0x7C74` at `0x398AC–0x398E0`.
- In `0x399EC`, the mode-2 branch saves incoming `x7` in `x20` at `0x39A58` and loads the first stack-passed pointer into `x19` at `0x39A08`. After bounded helper `0x2DF8C) succeeds and validates the returned count against the caller-supplied limit, `0x39A74–0x39A90` restores those values as `x3=x20` and `x4=x19` for `0x36FC8`.
- Thus `0x39A90` forwards the selected caller-provided table pair through `0x399EC` into the common lookup builder. The helper `0x2DF8C` prepares a bounded 16-bit length/input array used as the builder's `x1` input; it does not establish that the x3/x4 table arrays themselves are dynamically synthesized.
- High confidence: the third table-builder invocation in this path uses caller-selected table pointers forwarded through `0x399EC`; the earlier phrase “dynamic x3/x4 arrays” should be read as register/stack-sourced arguments, not proof of runtime table generation.
- Exact semantic roles of the tables and the mode-2 input representation remain unresolved. This correction does not identify the inner codec or prove an LZ4-compatible block grammar.
- Detailed evidence: disassembly of `0x397CC–0x39A90` and `0x2DF8C–0x2E234` in the protected NXIMPORT image; SHA-256 unchanged as above.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT correction: exact three selector/table-pair mappings and mode behavior — Finding 45

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- **Correction to Finding 44:** its third invocation mapping incorrectly stated `x7=0x79AC`. The direct instructions at `0x39910–0x39920` establish that the third invocation uses `x7=0x78A0), with first and second outgoing stack pointers `0x7974` and `0x7D7C`. This matches the second fixed pair listed in Finding 43, not the third pair.
- Exact calls prepared by `0x397CC`:
  - First call at `0x39884`: selector `(w24 >> 6) & 3`; `x7=0x79AC`; outgoing stack pointers `0x7A3C`, `0x7A6C`; parameters `w3=35, w4=9).
  - Second call at `0x398E8`: selector `(w24 >> 4) & 3`; `x7=0x7800`; outgoing stack pointers `0x7880`, `0x7C74`; parameters `w3=31, w4=8).
  - Third call at `0x3994C`: selector `(w24 >> 2) & 3`; `x7=0x78A0`; outgoing stack pointers `0x7974`, `0x7D7C`; parameters `w3=52, w4=9).
- At helper `0x399EC`, the first outgoing stack pointer is loaded into `x19` at `0x39A08). In mode 2, incoming `x7` is saved in `x20) and later passed as builder `x3`; `x19` is passed as builder `x4` at `0x39A88–0x39A90`. The second outgoing stack pointer is not passed as the builder's `x4` in this path.
- Mode dispatch is directly visible: selector 0 returns a zero/special result; selector 1 enters the compact-record path; selector 2 invokes bounded helper `0x2DF8C` and then common builder `0x36FC8`; selector 3 reaches the invalid-mode error path (`-20`).
- In selector 1, the helper bounds-checks the input byte against `w3`, reads a 32-bit value from `x7[index]` and a byte from `x19[index]), then writes a 16-byte record at offsets `+0), `+8), `+10), `+11), and `+12` (`0x39AA4–0x39ACC`). This is a separate compact-record path and must not be confused with the 8-byte records emitted by `0x36FC8`.
- High confidence: the control byte `w24` contains three independent two-bit selectors, and each selects one of three distinct table/input configurations. Modes 0/1/2 have distinct visible handling; mode 3 is rejected. The exact meaning of the three selector fields, table alphabets, and record semantics remains unresolved.
- Detailed evidence: direct AArch64 disassembly of `0x397F8–0x39B3C` in the protected NXIMPORT image; original SHA-256 unchanged as above.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT selector-byte provenance and input-boundary checks — Finding 46

- Rechecked protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At `0x397F4–0x39814`, the parser reads a signed first byte from the input cursor `x2), advances the cursor by one, normalizes the byte into `w21`, and stores the resulting count/value through `x1`. The negative-first-byte case branches to a separate extended-value path at `0x3996C); therefore the ordinary one-byte path and extended path must not be conflated.
- On the ordinary path, `0x39808` sets the next cursor to `x2+1); `0x39814` loads the selector/control byte `w24` from that address. The parser then sets the payload cursor to `x2+2) at `0x39808–0x3980C) and checks it against the end pointer `x2+x3) at `0x3980C–0x39810). Thus the control byte is the second byte of this parsed header, and the subsequent input begins after it.
- At `0x39818–0x3981C`, the parser tests `w24 & 3` and rejects a nonzero result. The three selector fields are then extracted independently: bits 7–6 at `0x39828`, bits 5–4 at `0x39898), and bits 3–2 at `0x398F4). This directly confirms that the low two bits are required to be zero on this path and that the three two-bit fields occupy the upper six bits of the same byte.
- The three calls consume input sequentially: after each successful `0x399EC` result, the parser advances `x19` by the returned consumed-byte count before preparing the next call (`0x39890–0x398A8), `0x398F4–0x3990C), and `0x39950–0x3995C`). Each call is checked against the parser's error threshold before continuing.
- High confidence: the selector byte is an in-band control field immediately following the leading count/value byte; its low two bits are validated as zero, and its upper six bits select three sequential table-description subrecords. The precise semantic names of the count, selector fields, and subrecords remain unresolved.
- Detailed evidence: direct AArch64 disassembly of `0x397F4–0x3995C` in the protected NXIMPORT image; original SHA-256 unchanged as above.
- Static only; no runtime decode, game launch/device test, or binary modification. No direct NXIMPORT → `zbic_decompress` or NXIMPORT → `libunoodle.so` edge established. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT extended leading-value encoding and truncation guards — Finding 47

- Rechecked the protected NXIMPORT image; SHA-256 remains `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At `0x397F4`, the parser reads the first input byte as **signed** (`ldrsb`) and separately retains its low eight bits in `w21`. A non-negative first byte is stored directly through `x1` and follows the ordinary one-byte path.
- A negative first byte branches to `0x3996C`. There are two distinct extended encodings:
  - If the retained first byte is not `0xFF`, the parser requires at least 2 input bytes (`x3 >= 2`, `0x39974–0x39978)). It reads the next byte at `[x2+1]`, forms `(first_byte << 8) | next_byte`, subtracts `0x8000`, stores the result through `x1`, and advances the cursor to `x2+2` (`0x3997C–0x3998C`).
  - If the first byte is `0xFF`, the parser requires at least 3 input bytes (`x3 >= 3`, `0x399AC–0x399B0`), reads a little-endian 16-bit value beginning at `x2+1`, adds `0x7F00`, stores the result through `x1`, and advances the cursor to `x2+3` (`0x399D4–0x399E8`).
- Both extended paths rejoin the common parser at `0x39808`. The selector/control byte is read from the cursor position reached by that encoding; the subsequent three table-description calls then consume bytes sequentially as documented in Finding 46. Therefore the selector's absolute byte offset depends on whether the leading value used the one-, two-, or three-byte form.
- Truncated extended forms return `-72` through the shared exit. The non-`0xFF` extended form also has a special zero-result check at `0x39990–0x399A0`; the `0xFF` form rejoins the common zero-result handling. This is a parser control-flow distinction, not enough evidence to assign semantic names to the encoded value.
- High confidence: the leading field has three observed byte-length forms (one-byte non-negative, two-byte negative/non-`0xFF`, and three-byte `0xFF`), with explicit minimum-input-length guards for the extended forms. The formulas and cursor advances above are directly visible; the field's semantic meaning and intended numeric range remain unresolved.
- Detailed evidence: direct AArch64 disassembly of `0x397CC–0x399E8` in the protected NXIMPORT image. No binary was modified.
- Static only: no runtime decode or game launch. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT mode-3 conditional prefetch path — correction and Finding 48

- Rechecked direct disassembly at `0x39A00–0x39B3C` in the protected NXIMPORT image; SHA-256 remains `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- **Correction to the simplified wording in Finding 45:** mode 3 is not unconditionally rejected. In `0x39A30–0x39A34`, any selector other than 2 branches to `0x39ADC`; that path contains conditional checks and a prefetch loop.
- Mode-3 path:
  - Loads a 32-bit value from stack-frame offset `[x29+0x50]`; zero branches to the `-20` return at `0x39AE0–0x39AE4` and `0x39B30`.
  - Loads another 32-bit value from `[x29+0x58]`; zero returns `0` at `0x39AE4–0x39AEC` and `0x39B3C`.
  - Loads a third 32-bit value from `[x29+0x60]`; values below decimal 25 return `0` at `0x39AF0–0x39AF8) and `0x39B3C`.
  - Otherwise, computes `(1 << w4) + 1`, scales that count by 8, then walks from the pointer loaded through `[x1]) in 64-byte increments, issuing `PRFM PLDL2KEEP` at each address (`0x39AFC–0x39B28`). It then returns `0`.
- This establishes a conditional memory-prefetch path for mode 3, not a table-builder call and not an unconditional invalid-mode error. The precise meanings and provenance of the three stack-frame values, the pointed-to memory region, and why the threshold is 25 remain unresolved.
- For comparison, mode 1 at `0x39AA0–0x39AD8` builds its separate compact record; mode 2 calls `0x2DF8C` then `0x36FC8`; mode 3 performs the checks/prefetch described above. Mode 0 follows its zero/special-result path.
- Detailed evidence: direct AArch64 disassembly of `0x39A00–0x39B3C`. No binary modification or runtime test.
- Static only; PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT helper 0x2DF8C: bounded packed-length extraction — Finding 49

- Reverified the protected NXIMPORT image SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At the mode-2 callsite in `0x399EC), caller `0x397CC` prepares:
  - `x0 = sp+0x1E`: destination buffer for the helper's 16-bit entries.
  - `x1 = sp+0x18) and `x2 = sp+0x14`: addresses of two scalar output slots.
  - `x3 = x5), `x4 = x6): input pointer and input-byte count forwarded from the selected subrecord.
  - After return, caller checks the returned value against error threshold `-120`, reads the scalar at `sp+0x14` and compares it with the selected limit in `w24`; then passes the generated 16-bit array at `sp+0x1E) to builder `0x36FC8` as `x1`. It passes the other scalar at `sp+0x18` as builder parameter `w2). See `0x39A44–0x39A90`.
- In `0x2DF8C), arguments are retained as destination `x0), scalar-output pointers `x1/x2), input pointer `x3), and input length `x4`. If `x4 <= 7), it copies that short input into a zero-initialized local 8-byte buffer and re-enters the same routine with length 8 (`0x2DFC4–0x2DFF8)). Otherwise it enters the packed-input path.
- The packed-input path reads 32-bit words from the input, uses leading-zero/bit-position calculations to extract variable-width fields, updates a running bit position, and writes 16-bit values into the destination array (`strh` at `0x2E19C)). It bounds the number of emitted entries against a count derived from the first input word (`w25)); malformed/truncated cases return negative errors including `-72), `-48), or `-20` depending on the failing condition.
- On its successful exit, it stores the emitted-entry count through `[x19]` and returns a consumed-input measure computed from the final bit position and input cursor (`0x2E260–0x2E278)). The caller then uses the returned measure to advance through the sequential subrecords. This confirms that the helper is both a bounded packed-field reader and a producer of a 16-bit value sequence.
- The routine also contains a separate nested path beginning at `0x2E284), which calls `0x2E2D4) and then `0x2E874). The latter checks a minimum size of `0x200), calls back into `0x2DF8C), validates count/size arithmetic, and continues into further bitstream/table processing. Its complete role and relationship to the short-input path are not yet established; do not collapse it into the simple packed-length path without further tracing.
- High confidence: in the mode-2 caller, `0x2DF8C` produces a bounded sequence of 16-bit entries, returns a consumed-input measure, and exposes an entry count through an output pointer; the caller uses those outputs to invoke `0x36FC8`. The precise semantic identity of the 16-bit entries and the packed format remains unresolved.
- Detailed evidence: direct AArch64 disassembly of `0x2DF8C–0x2E278`, caller `0x39A44–0x39A90), and nested path `0x2E284–0x2EA80`. No binary modification or runtime test.
- Static only; PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT nested routine 0x2E874: lookup-table construction and bitstream symbol path — Finding 50

- Rechecked the protected NXIMPORT image; SHA-256 remains `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- In `0x2E874–0x2F080`, the routine first requires `x6 >= 0x200` (`0x2E89C–0x2E8B0`). It calls `0x2DF8C` with the input pointer/length and two stack output slots (`0x2E8C8–0x2E8E4`), checks the helper return, and compares the reported count against the caller-supplied limit (`0x2E8E8–0x2E8FC`).
- It then derives a required workspace size from the returned count and the scalar produced by `0x2DF8C`; the computed size is aligned and checked against the supplied capacity before continuing (`0x2E900–0x2E92C`). Failure returns a negative error; no unchecked allocation is visible in this path.
- The routine calls `0x2E5D8` at `0x2E988` to construct lookup data in a workspace beginning at `x24+0x200`. The call arguments include the sequence prepared by `0x2DF8C`, its count/width parameters, and bounded workspace pointers. Inside `0x2E5D8`, the code reads signed 16-bit entries, treats `-1` specially, writes symbol/index bytes, initializes lookup regions, and fills entries using the supplied lengths and width parameters (`0x2E5D8–0x2E870`). This is direct evidence of a length-driven lookup-table builder.
- After the builder succeeds, `0x2E874` enters a bitstream path. It obtains bit-buffer state, uses the mask table at VA `0x7F84`, indexes lookup records using the same compact record fields observed in Findings 39–40, and advances the bit position according to per-record values (`0x2EA48–0x2ED68`, with related continuation paths through `0x2F080`). The selected records contribute byte values that are stored to the output cursor; the path also performs explicit input-end checks and returns `-70` on a truncated/invalid read path (`0x2ED7C–0x2EEE8`).
- The record layout and table-driven variable-bit extraction are consistent with a prefix-code/Huffman-style decoder. That is a structural interpretation, not a proven codec identity: the exact meaning of every table, symbol alphabet, output grammar, and relationship to an external codec remains unresolved.
- This nested path is distinct from the simpler mode-2 call to `0x2DF8C` followed by `0x36FC8`: here `0x2E874` performs additional workspace sizing, invokes the separate builder `0x2E5D8`, then continues into bitstream symbol lookup/output.
- Detailed evidence: direct AArch64 disassembly of `0x2E5D8–0x2E870` and `0x2E874–0x2F080`, plus caller argument setup at `0x2E8B4–0x2E988`. No binary modification, runtime decode, or game launch.
- Static only; PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT wrapper 0x2E2D4: compact length expansion and nested decoder handoff — Finding 51

- Reverified the protected NXIMPORT image SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Wrapper `0x2E2D4` receives an input pointer in `x5` and byte length in `x6`; zero length returns `-72` immediately (`0x2E2D4–0x2E2D8`). It reads the first input byte as signed and retains its unsigned byte value in `x19` (`0x2E2EC–0x2E2F4`).
- For a non-negative first byte, it checks that value against the supplied input length, then calls `0x2E874` with the remaining length, the byte after the leading value, the leading value as a count-like parameter, and mode/width parameter 6 (`0x2E2F8–0x2E330`). The result is checked against the helper's negative-error range.
- For a negative first byte, it derives a compact expansion count from the leading byte, checks source and destination bounds, then expands packed nibbles: each source byte contributes its high nibble and low nibble as separate output bytes (`0x2E350–0x2E3E0`). This is a direct nibble-expansion operation; the semantic meaning of each nibble is not yet proven.
- The expanded byte sequence is scanned and values above 12 are rejected (`0x2E410–0x2E418`). A 0x34-byte region addressed through `x21` is zero-initialized and indexed by each byte value to accumulate frequency/count entries (`0x2E3E8–0x2E42C`). The code then derives a normalization/bit-width value using leading-zero and power-of-two calculations, writes scalar outputs through caller-provided pointers, and rejects inconsistent conditions (`0x2E430–0x2E4BC`). For the non-compact path, the same frequency accumulation is performed directly from the supplied byte sequence.
- The helper's caller at `0x2E284–0x2E2AC` reserves a 0x390-byte local workspace, passes a stack output pointer, and protects the frame with a stack canary. This confirms `0x2E2D4` is an internal parsing/expansion helper, not an exported library boundary.
- Combined with Finding 50, the observed chain is: compact or direct length-like input → optional nibble expansion and bounded frequency accumulation in `0x2E2D4` → nested `0x2E874` processing → lookup construction via `0x2E5D8` → table-driven bitstream reads and byte output. The data appears length/code-table oriented, but the exact subformat and codec identity remain unresolved.
- Detailed evidence: direct AArch64 disassembly of `0x2E284–0x2E4F4`, `0x2E5D8–0x2E870`, and `0x2E874–0x2F080`. No binary modification, runtime decode, or game launch.
- Static only; PR20 and PR27 remain untouched; PR21 remains active/incomplete.


## Roadmap clarification — Stage 8 is the test phase

The user has clarified the sequence: **Stage 8 must be the testing phase, and it may begin only after all six original ARM64 libraries have been understood sufficiently through static investigation.** Do not start runtime experiments merely because one library or one code path has been partially decoded.

The intended order is:

1. Complete the evidence-based inventory of all six libraries: ELF identity, exports, imports, dependencies, strings, and relevant internal entry points.
2. Dissect each library's responsibilities and internal control/data flow, recording direct evidence separately from hypotheses.
3. Trace cross-library boundaries, module loading, callbacks, function pointers, and caller/callee relationships; mark unproven edges explicitly.
4. Establish the relevant data formats and contracts: inputs, outputs, lengths, offsets, codec selectors, ownership, buffer capacities, error paths, and bounds checks.
5. Reconcile the six-library evidence into a coherent component, call-graph, and data-flow model; resolve material contradictions and list remaining unknowns.
6. Freeze the static-analysis baseline and reverify the SHA-256 identities of all six original binaries.
7. Only after the preceding understanding gate is met, specify and implement the separate L.A. Noire decoder using the proven contracts. Keep it isolated from the protected PR20 and PR27 work.
8. **Testing phase:** validate the decoder against evidence-backed golden vectors, boundary cases, truncated/corrupt inputs, and malformed-input cases; then proceed to controlled runtime/device testing only when the test inputs, expected outputs, and safety checks are defined. Record pass/fail/skip results and preserve logs.

### Stage-8 entry gate

Stage 8 is **not started** until stages 1–7 have produced enough evidence to explain the six-library system and the decoder's tested interface. If a format, cross-library edge, expected output, or memory-safety condition is still materially unknown, return to static investigation instead of guessing or calling the test a pass.

This clarification changes the roadmap order only. It does not claim that the six-library analysis or decoder implementation is complete, and it authorizes no game launch or modification of PR20/PR27. The investigation remains read-only until a separately agreed test plan is ready.


### NXIMPORT NUP extraction callers for compact length wrapper — Finding 52

- Reverified the protected NXIMPORT image SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- A direct callsite sweep found two additional calls to internal wrapper `0x2E2D4`, at `0x2F140` and `0x2FE44`, in addition to the nested caller at `0x2E2AC). Both new callsites occur in the NXIMPORT NUP extraction code region; they are not exported library interfaces.
- At `0x2F0CC–0x2F140`, the caller first checks an input-size parameter against `0x5D4`, prepares a workspace at `x3+0x4D4), sets a separate workspace at `x3+0x68), and calls `0x2E2D4` with capacity `0x36C` (876), the original input pointer/length forwarded in `x5/x6), and two stack output slots. On successful return, it reads a byte from the caller's output object, reads the two scalar outputs, and performs range/consistency checks before continuing (`0x2F144–0x2F180`).
- At `0x2FD98–0x2FE44`, a second caller reads a leading 32-bit field from its input, rejects values above 12, zero-initializes a workspace region at `x3+0x270), prepares a destination region at `x3+0x3E0), sets the same capacity `0x36C`, and calls `0x2E2D4`. On success it compares the helper's scalar output against the leading field and then iterates over the generated count/frequency data to build additional index/offset structures (`0x2FE48–0x2FF08`).
- This provides direct caller-context evidence that `0x2E2D4` is reused by multiple NUP extraction subpaths to normalize/expand a bounded byte sequence and return scalar/count data consumed by later table/index construction. The callsites support the earlier observation that the helper is part of NXIMPORT's internal NUP extraction machinery.
- What remains unresolved: the exact semantic name of each input sequence, the meaning of capacity 876, the precise format represented by the returned frequency/count tables, and the final relationship of these subpaths to a specific game asset codec. These callsites do not prove a Zstd, LZ4, Oodle, or other codec identity.
- Evidence: direct AArch64 disassembly of `0x2E284–0x2E4F4`, `0x2F0CC–0x2F180`, and `0x2FD98–0x2FF08`; direct-call sweep for `0x2E2D4`. Protected binary SHA-256 unchanged.
- Static/read-only only. No runtime decode, game launch, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT NUP extraction: post-expansion frequency and index construction — Finding 53

- Reverified the protected NXIMPORT image SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Continued direct AArch64 disassembly from the return of helper `0x2E2D4` at `0x2F140` through the end of the enclosing `nximport_nup_extract` routine at `0x2FD94`.
- On the successful helper path, the caller reads a byte from the output object, derives a bounded count/class value, and checks that value against the caller's available count before proceeding (`0x2F144–0x2F184`).
- The routine initializes a 13-entry 32-bit counter region at workspace `x19+0x34`, then accumulates counts using byte values from the helper-produced sequence/workspace (`0x2F2F0–0x2F3C4`). A cumulative-offset pass writes per-entry starting positions into the adjacent region at `x19+0x34) plus `0x34` bytes (`0x2F2D0–0x2F2EC`); subsequent loops use those counters as insertion cursors and populate an index/list region beginning at `x19+0x3D4` (`0x2F304–0x2F3C4`).
- The following construction loop walks a bounded number of classes and handles class-width cases corresponding to shifts of 1, 2, 4, and 8 (`0x2F434–0x2F4E4`, `0x2F4E4–0x2F570`, `0x2F65C–0x2F6D4`). It writes derived records/values into caller workspaces using scalar and SIMD paths, with explicit overlap/range checks before the bulk operations (`0x2F480–0x2F4A8`, `0x2F510–0x2F534`, `0x2F67C–0x2F6A0`, and related vector loops through `0x2FD60`).
- Directly supported conclusion: after the compact/direct sequence normalization in `0x2E2D4`, this NUP extraction path constructs bounded frequency/count data, cumulative insertion offsets, an index/list representation, and further class-dependent lookup/record data. This is stronger evidence of a table/index-construction stage than Finding 52 alone.
- Interpretation limit: the shape is compatible with code-length/frequency-driven lookup construction, but this disassembly alone does not prove a specific Huffman variant, canonical-code convention, serialized NUP schema, or codec identity. It also does not yet prove that these generated structures feed the same block-decoder routines discussed in Findings 36–40; the consumer handoff remains to be traced.
- Evidence ranges: `0x2F140–0x2F184`, `0x2F2D0–0x2F3C4`, `0x2F434–0x2F570`, `0x2F65C–0x2F6D4`, and bounded/SIMD construction paths through `0x2FD60`. The original NXIMPORT SHA-256 is unchanged.
- Static/read-only only. No runtime decode, game launch, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


### NXIMPORT NUP wrapper: parser-to-bitstream-decoder handoff and shared record shape — Finding 54

- Reverified the protected NXIMPORT image SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Disassembly of wrapper `0x30340–0x303C4` shows a direct call to parser/table-preparation routine `0x2FD98` at `0x30378`. The wrapper checks the returned value against the negative-error range (`0x3037C–0x30380`), subtracts the consumed-byte count from the supplied input length (`0x30384–0x30388`), and advances the input pointer by that consumed count (`0x3038C`).
- On success, the wrapper forwards the remaining input to routine `0x303C8`, with the original output/table-related arguments preserved in registers (`0x30390–0x303AC`). This proves an ordered parser/preparation → remaining-bitstream processing handoff within the NUP extraction implementation.
- Routine `0x303C8` uses a table pointer supplied in `x4` and a bitstream pointer/length supplied in `x2/x3`. Its lookup path at `0x30564–0x305A8`, repeated through `0x30694–0x30728`, indexes records and reads a 16-bit field at record offset `+0`, then byte fields at `+2` and `+3`; those byte fields advance the bit-consumption and output-cursor state. A later lookup path at `0x307D0–0x30848` reads the same field offsets. Input and output bounds are checked along these paths; the routine returns an error on truncated/invalid conditions (`0x30850–0x308B8`).
- This record access shape matches the 8-byte lookup-record layout independently observed in Findings 37, 39, and 40 for NXIMPORT routines `0x39BC4`, `0x3BBCC`, and `0x3CF54`: halfword at `+0), byte at `+2), byte at `+3), and a word-sized field at `+4) in the table-builder/consumer representation. The `0x303C8` path directly reads the first three fields; the word at `+4) is not established as used by this particular routine from the inspected ranges.
- Routine `0x2FD98` itself prepares frequency/count and class-dependent table/index structures: it calls `0x2E2D4` at `0x2FE44`, builds cumulative offsets and insertion/index regions (`0x2FE5C–0x2FF18`), performs class-dependent shifts/record construction (`0x2FF1C–0x30044`), and calls helper `0x3DB18` repeatedly while filling those structures (`0x30098–0x300BC`, `0x30218–0x30240`). The helper `0x3DB18` has explicit cases for expansion widths 1, 2, 4, and 8 and writes repeated scalar/vector values with overlap-aware bounds checks (`0x3DB18–0x3DE3C`).
- High-confidence conclusion: the NUP path contains a direct wrapper-level sequence in which `0x2FD98` parses/prepares bounded structures and returns a consumed-input count, after which `0x303C8` processes the remaining bitstream using compact lookup records. Its record field offsets align with the record representation already documented for the other NXIMPORT table-driven decoder routines.
- Important limit: this establishes a shared record shape and an ordered handoff, but does not yet prove that `0x303C8` uses the exact same table allocation or all four fields as `0x39BC4`/`0x3BBCC`/`0x3CF54`. The precise aliasing/ownership of the table buffer, meaning of each record field, symbol/output grammar, and codec identity remain open. Do not yet merge these as one proven decoder implementation.
- Evidence ranges: `0x2FD98–0x3033C`, `0x30340–0x303C4`, `0x303C8–0x308B8`, `0x3DB18–0x3DE3C`; direct call at `0x30378` and helper calls at `0x300BC`/`0x30240`. Protected binary SHA-256 unchanged.
- Static/read-only only. No runtime decode, game launch, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


## Finding 55 — NXIMPORT NUP decoder table pointer and compact 4-byte entry layout

- Re-inspected the protected NXIMPORT binary and verified its SHA-256 remains `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At wrapper `0x30340`, incoming x0 is saved unchanged in x19 (`0x30374`). The wrapper calls `0x2FD98` with x0 still holding that pointer, then after the helper returns assigns x4=x19 and branches to `0x303C8` (`0x30390–0x303AC`). Thus the exact same base pointer supplied to the wrapper is forwarded as decoder argument x4; this is direct register-flow evidence, not an inferred alias.
- In `0x2FD98`, x21 is assigned from incoming x0 (`0x2FE1C`). The function writes a four-byte header at x21+0..3 near its exit: byte 0 from saved w25, byte 1 = 1, byte 2 = w22, byte 3 = high byte of w25 (`0x302E8–0x30308)). The wrapper then passes this same x21/x0-derived object as decoder x4. This proves shared object identity for the header and decoder argument.
- Decoder `0x303C8` reads a 32-bit header from [x4] and sets lookup base x16=x4+4 (`0x303E8–0x30410`). Lookup indices are scaled by 4, not 8: e.g. `add x13,x16,index,lsl #2` at `0x3056C`, followed by halfword read at +0 and byte reads at +2 and +3 (`0x30570–0x30580`). Repeated phases at `0x30590–0x30614`, `0x3069C–0x30724`, and `0x307D8–0x30844` use the same 4-byte stride and fields. The compact entries therefore have the directly observed shape: 16-bit field at +0, byte at +2, byte at +3.
- This corrects any possible conflation with the separate NXIMPORT builder/decoder family documented in Findings 37–40: those routines use 8-byte records and include a 32-bit field at +4. The NUP routine `0x303C8` instead uses a 4-byte lookup-entry stride and does not read a +4 word in the inspected path. Similar field offsets do not establish identical table representation or algorithm.
- Important ownership limit: `0x2FD98` demonstrably writes the four-byte header to the shared x4 object. Its frequency/count and expansion structures are built in separate workspace regions derived from its x3 argument (e.g. x3+0x270, x3+0x3E0, x3+0x4E0). The inspected code does not yet establish who populates the lookup entries at x4+4 onward, whether they are prebuilt by the caller, or their allocation/capacity contract. Do not claim full table ownership or initialization until the caller of this wrapper and its allocation path are traced.
- Evidence ranges: `0x2FD98–0x30308`, `0x30340–0x303C4`, `0x303C8–0x308B8). Static/read-only only; no runtime decode, game launch, or binary modification. PR20 and PR27 remain untouched.


## Finding 56 — NUP lookup-entry producer remains outside the preparation helper

- Reverified the original NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Re-read the complete preparation-helper tail `0x2FD98–0x3033C` and wrapper/decoder entry `0x30340–0x30418`. The helper preserves the incoming object pointer x0 in x21 and later writes the four-byte header through the saved pointer at `0x302E8–0x30308`. The wrapper preserves its incoming x0 as x19 and forwards it as decoder x4 at `0x30398`. Decoder `0x303C8` then reads the header and starts its compact lookup-entry base at x4+4 (`0x303E8–0x30410`).
- The inspected preparation helper's large working arrays are instead addressed relative to its x3 workspace argument: examples include x3+0x270, x3+0x3E0, x3+0x4E0, and later x3-derived workspace/table regions. Its visible output write to the x0-derived object is the four-byte header; the inspected body does not show stores populating lookup entries beginning at x4+4.
- Therefore the strongest supported conclusion is narrower than full table ownership: `0x2FD98` initializes the shared object's header and separately constructs working/index structures in the x3 workspace, while `0x303C8` consumes compact entries after the header. The producer, allocation size/capacity, and initialization of those entries remain unlocated and must be traced to the caller/earlier setup path.
- The wrapper is reached by control-flow branches at `0x303AC`, `0x30A38`, and `0x30B0C`; the inspected image does not show direct BL callsites to `0x30340` or `0x303C8`. This is consistent with an internal multi-path routine rather than a separately exported function. Exported symbol `nximport_nup_extract` begins at `0x2B5B8`, size 160 bytes; the following internal callback body begins at `0x2B658`.
- Evidence ranges: `0x2B5B8–0x2B6FC`, `0x2FD98–0x3033C`, `0x30340–0x30418`; direct branch sites `0x303AC`, `0x30A38`, `0x30B0C`. No codec identity or complete table contract inferred.
- Static/read-only only. PR20 and PR27 remain untouched; no runtime decode or game launch.


## Finding 57 — NUP decoder has a second compact-table path when header byte +1 is zero

- Reverified the protected NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Re-read the branch and decoder ranges `0x30380–0x308B8`, `0x30A04–0x30A70`, and `0x30B04–0x30DC8`. At `0x30B04–0x30B0C`, code loads byte `[x4+1]`; nonzero branches to `0x303C8`, while zero falls through to `0x30B14`.
- The `0x303C8` path uses lookup base `x4+4), scales lookup indices by 4, and reads entry fields at +0 (halfword), +2 (byte), +3 (byte), as recorded in Findings 55–56.
- The alternate `0x30B14` path also uses base `x4+4), but loads a 16-bit parameter from `[x4+2]` (`0x30B1C`) and scales lookup indices by 2 (`0x30CA4`, `0x30CC0`, `0x30CDC`, `0x30CF8`, `0x30D9C`). Each entry is read as two bytes at offsets +0 and +1; the second byte is written to output, while the first byte contributes to bit-count advancement (`0x30CA8–0x30CB8`, repeated through `0x30D08`). This is a distinct compact-entry representation from the 4-byte records in `0x303C8`.
- The alternate path performs explicit input/output bound checks and returns a consumed-count-like value or negative error, with visible -72 and -20 paths (`0x30B14–0x30DC8`). The exact semantic names of the header fields, entry bytes, and decoded output remain unresolved.
- Therefore the byte at object offset +1 is a direct branch discriminator between at least two decoder paths: nonzero selects the 4-byte-entry decoder at `0x303C8`; zero selects a 2-byte-entry decoder at `0x30B14`. Do not describe the NUP lookup table as having one universal entry size.
- This finding does not identify the producer/allocation of either entry array, nor prove codec identity or the higher-level NUP schema. Next trace must follow the object pointer and its +4 table region into the caller/setup path, including both discriminator cases.
- Evidence ranges: `0x303E8–0x308B8`, `0x30B04–0x30DC8`. Static/read-only only. No runtime decode, game launch, or binary modification. PR20 and PR27 remain untouched; PR21 remains active/incomplete.


## Finding 58 — NXIMPORT helper 0x2F0CC populates the 2-byte NUP lookup entries

- Reverified the protected NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Caller path `0x3091C–0x30A70` preserves incoming object pointer x0 in x21, calls `0x2FD98` when the first calculated condition is below threshold, and otherwise calls `0x2F0CC`. The `0x2F0CC` result is followed by the alternate decoder path at `0x30B14`; the `0x2FD98` result is followed by `0x303C8`.
- At `0x2F0CC`, original object pointer x0 is saved as x22 (`0x2F11C`). After preprocessing, helper writes header bytes at x22 offsets 0..3: source low byte at +0, literal zero at +1, derived class byte at +2, source high byte at +3 (`0x2F2C0–0x2F2CC`).
- The same helper establishes table base x13=x22+4 and x8=x22+5 (`0x2F3F8–0x2F410`). In the class-1 construction path, it writes one byte at `x22+4+2*i` and the paired byte at `x22+5+2*i`, advancing by two bytes per entry (`0x2F6A8–0x2F6CC)). Other class paths use packed/vectorized stores into the same x22+4 region; e.g. `0x2F720–0x2F748` replicates a 16-bit value across a 64-bit word and stores successive packed entries. This directly establishes that `0x2F0CC` populates the 2-byte-stride lookup area consumed by `0x30B14`, rather than merely writing the header.
- The input values for table construction are read from helper-produced sequence/index regions in the x3-derived workspace (e.g. x19+0x3D4 and x19+0x34), and table construction applies several class/width-specific paths. Exact semantic labels for the two bytes, class meanings, and code-generation convention remain unresolved.
- This closes the producer question for the zero-discriminator / 2-byte-entry path: `0x2F0CC` writes both its header and lookup entries at object offsets +4 onward. It does not close the producer question for the nonzero-discriminator / 4-byte-entry path prepared by `0x2FD98`; that producer remains unlocated.
- The object pointer itself is supplied to `0x2F0CC` by its caller and preserved; the inspected helper does not allocate the object. Allocation size/capacity and the earlier caller that supplies this object remain to be traced. No claim is made that the object has a particular allocation size.
- Evidence ranges: `0x2F0CC–0x2FD94`, especially `0x2F11C–0x2F140`, `0x2F2C0–0x2F2CC`, `0x2F3F8–0x2F410`, `0x2F6A8–0x2F6CC`, `0x2F720–0x2F748`; caller routing `0x3091C–0x30A70); alternate decoder reads `0x30B14–0x30DC8`. Static/read-only only. PR20 and PR27 remain untouched; no runtime decode or game launch.


## Finding 59 — NXIMPORT helper 0x3DB18 populates the NUP 4-byte lookup region

- Reverified protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Corrects the producer gap stated in Finding 56: helper `0x2FD98` does write lookup data after the four-byte header. The earlier inspection focused on direct stores through the saved object pointer and missed writes performed through helper `0x3DB18`.
- In `0x2FD98`, original object pointer is saved at entry, and pointer immediately after its four-byte leading word is retained at `[x29-0x28]` (`0x2FDD4–0x2FDE0`). At `0x30214–0x30240`, code derives destination `x0 = (object + 4) + index*4`, obtains source range pointers in x1/x2, sets parameters w3/w4/w5 and w6=2, then calls `0x3DB18`. The loop advances the table-record destination by four bytes at `0x30248` and repeats for additional ranges.
- Helper `0x3DB18` computes `1 << (w4-w3)` and dispatches according to the resulting expansion factor (`0x3DB18–0x3DBA8`). For the caller's w6=2 mode, each source byte contributes to a 32-bit value assembled from the mode in the high byte, w3 in the next byte, and a low portion derived from w5/source byte (`0x3DB44–0x3DB90`, with analogous code in other expansion branches). It writes 32-bit values at the destination; depending on expansion factor it emits repeated copies in 8-, 16-, or 32-byte groups, or scalar 4-byte stores (`0x3DB90`, `0x3DC04–0x3DC10`, `0x3DCB8–0x3DCC4`, `0x3DD0C–0x3DD2C`).
- This establishes a concrete producer-to-consumer relationship for the nonzero-discriminator path: `0x2FD98` builds 4-byte-stride lookup data at object+4 through `0x3DB18`; the decoder `0x303C8` reads entries at the same base with index scaling by four (Finding 55). The precise semantic interpretation of the 32-bit entry values and expansion classes remains unresolved; do not label them as a specific codec's canonical code, symbol, or offset without further evidence.
- This also corrects Finding 56's statement that the helper's visible object write was only the header. Header bytes are written at `0x302F8–0x30308`; table entries are written indirectly via `0x3DB18` at `0x30230–0x30240` and subsequent loop iterations.
- Allocation ownership and exact capacity of the object are still not established: `0x2FD98` receives the object pointer from its caller and does not allocate it in the inspected body. The caller at `0x34398–0x344C0` selects between `0x2FD98` and `0x2F0CC` based on computed bounds, then dispatches to different downstream decoder paths. Further work must trace where that caller's object pointer and backing capacity originate.
- Evidence ranges: `0x2FD98–0x30308`, especially `0x2FDD4–0x2FE20`, `0x30214–0x30248), `0x3DB18–0x3DD90`, and caller routing `0x34398–0x344A8`. Static/read-only only. PR20 and PR27 remain untouched; no runtime decode or game launch.


## Finding 60 — NXIMPORT direct caller and object/workspace pointer provenance for 0x34398

- Reverified the protected NXIMPORT binary SHA-256 before recording: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- A full disassembly branch-reference sweep found exactly one direct branch-and-link callsite to `0x34398`: `0x3970C`. No other direct `BL` or `B` reference to that address appeared in the disassembled image.
- At `0x396B4–0x3970C`, the enclosing routine prepares the call. It preserves the incoming context/base pointer in `x12`; computes `x0 = x12 + 0x2838` (`0x396E8–0x396EC`); computes `x5 = x12 + 0x6ABC` (`0x396F0–0x396F4`); sets `x1=x9`, `x2=x19`, `x3=x1_{initial}+x11` (the original x1 value is still in x1 when the add is performed), `x4=x8`, and `w6=0xA00`; then calls `0x34398` at `0x3970C`. The context/base pointer is retained in `x24` for subsequent processing.
- This establishes that the object pointer passed as x0 to `0x34398` is a subobject at offset `0x2838) within the enclosing context, while the workspace pointer passed as x5 is another region at offset `0x6ABC). The helper receives a fixed caller-supplied limit/capacity-like argument `w6=0xA00`; its exact role must be interpreted from the callee's use, not assumed to equal the capacity of the object at x0.
- The callsite is in the large internal body associated with exported symbol `nximport_nup_extract` (symbol begins `0x2B5B8)); the disassembly labels the region `0x39680+` under that symbol. This identifies the immediate caller and pointer offsets, but does not yet identify where the enclosing context itself was allocated, the total allocation size, or the proven writable extent of the subobject at +`0x2838`.
- Current evidence therefore narrows the ownership question: trace the construction/initialization and lifetime of the enclosing NXIMPORT context, then validate its size/layout against every write made through the +`0x2838` object and +`0x6ABC` workspace pointers. Do not infer a capacity from `0xA00` alone.
- Evidence: NXIMPORT SHA above; disassembly `0x39680–0x39740`, especially `0x396DC–0x3970C`; direct call-reference sweep for `0x34398`; prior Findings 55, 58 and 59 establish the two lookup-entry formats and their consumers/producers. Static/read-only only. No binary modifications, runtime decoding, or game launch; PR20 and PR27 remain untouched.


## Finding 61 — NXIMPORT allocation 0x6AD8 belongs to a separate allocator-managed child object, not the enclosing NUP context

- Reverified the protected NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Re-examined `0x3455C–0x34660` and `0x34664–0x34710`. The routine at `0x34580` allocates exactly `0x6AD8` bytes: it invokes the allocator callback from the descriptor at x22+0x10 with size `0x6AD8` (x8 nonzero), or calls `malloc(0x6AD8)` when no callback is supplied (`0x345A8–0x345C8`).
- On success it stores callback/userdata fields into that newly allocated pointer: the callback pair from the descriptor is copied to object offsets `+0x6AC0` and `+0x6AC8`, and userdata is stored at `+0x6AD0` (`0x345CC–0x345EC`). It then calls initializer `0x34664` with the new object pointer.
- Initializer `0x34664` uses that same pointer as x21. It reads/writes the allocator fields at `+0x6AC0` and `+0x6AD0`, stores state at offsets `+0`, `+8`, `+0x10`, and writes a fixed field at `+0x2830` (`0x34694–0x346E8`). The failure/cleanup path invokes the stored deallocator callback or `free` on this child object (`0x34604–0x3464C`).
- This proves that the `0x6AD8)-byte allocation is a self-contained allocator-managed child object with its own callback state and initialization/cleanup lifecycle. It is not evidence that the larger enclosing context passed as x12 to `0x34398` was allocated here. In particular, the `0x34398) callsite still derives its object and workspace as x12+`0x2838` and x12+`0x6ABC`, while the inspected child initializer uses its own base pointer and a field at +`0x2830`; the two bases must not be conflated.
- Therefore Finding 61 closes the identity of the `0x6AD8) allocation, but does not establish the owner/allocation extent of the x12 context, nor prove writable capacity for x12+`0x2838` or x12+`0x6ABC`. Those remain open.
- Evidence: NXIMPORT SHA above; disassembly `0x3455C–0x34660` and `0x34664–0x34710`. Static/read-only only; no binary changes, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 62 — NXIMPORT NUP context flow checkpoint; 0x344D4 is not yet linked to the x12 context

- Reverified the protected NXIMPORT binary SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Re-inspected the callsite `0x396DC–0x39740`. The `0x34398` path copies the current x0 base into x12 at `0x396E8`, passes x12+`0x2838` as x0 and x12+`0x6ABC` as x5, and preserves x12 in x24 at `0x39708`. The alternate branch at `0x3971C–0x39740` constructs the same two offset pointers and calls `0x30A7C`.
- The immediately preceding code `0x39480–0x3967C` uses the same x0 base as a context object: it writes pointer fields at offsets `+0x7690` and `+0x7698`, stores state through the object, and in several branches derives backing pointers from x0 plus `0x76A4`. This is evidence that x0 is an already-established enclosing context by this stage of the routine; it is not evidence of where that context was allocated or how large the allocation is.
- At the exported `nximport_nup_extract` entry (`0x2B5B8`), the function saves its incoming x0 as x20, but this is the outer wrapper. The later internal callback/body at `0x2B658` is entered through the verifier callback address; its arguments and the subsequent internal control flow must be tracked before assigning the `0x39680+` x0 context to the original exported-function argument.
- Corrected an earlier tentative interpretation of routine `0x344D4`: it writes fields through its x0 argument using descriptor data from x1, but a full direct branch-reference sweep found no direct `BL` or `B` reference to `0x344D4`. Its relationship to the `0x396E8` x12 context is therefore unproven. Do not call it the context initializer unless an indirect callback/table or address-taking reference is established.
- Open questions: provenance of the x0 context entering `0x39480+`; allocation/construction site and total size; exact writable extent for subobject `+0x2838` and workspace `+0x6ABC`; and whether `0x344D4` participates through an indirect call.
- Evidence: disassembly `0x2B5B8–0x2B780`, `0x344C0–0x34558`, `0x39480–0x39780`; full-image textual sweep for direct references to `0x344D4`; matching SHA-256 above. Static/read-only only. No runtime decode or game launch. PR20 and PR27 remain untouched.


## Finding 63 — NXIMPORT NUP context is supplied by an existing caller; allocation site remains outside the traced helper

- Reverified the protected NXIMPORT SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- A full direct-call sweep found three direct callsites to the NUP processing routine at `0x384B8`: `0x1B2AC`, `0x1B4B0`, and `0x391B4`.
- At the two `nximport_keys` callsites (`0x1B2A0–0x1B2AC` and `0x1B4A4–0x1B4B0`), x0 is loaded from x23. The helper receives x23 as an already-existing context pointer; neither callsite constructs or allocates that context in the inspected window.
- The `0x384B8` routine preserves the incoming x0 as x19 and derives numerous internal addresses from it, including `+0x2838`, `+0x74C0`, `+0x7518`, `+0x7650`, `+0x7678`, and a region rooted at `+0x17000). It therefore operates on a large enclosing state object, but those offsets alone do not prove the allocation extent.
- The parser path around `0x39480–0x3967C` writes buffer pointers at `+0x7690` and `+0x7698`; this is consistent with the larger context layout and is not itself an allocation.
- Size-calculation helpers at `0x383DC`, `0x383FC`, and `0x3841C` were inspected. The direct-call sweep found no direct callsites to the first two; `0x3841C` calls `0x34E8C` and computes a size-like result, but no evidence yet ties that result to allocation of the x23 context. Do not treat it as the context allocator without tracing its callers and returned value use.
- Open: where x23 is initialized in the `nximport_keys` worker setup; whether the context is caller-owned or allocated in an earlier setup routine; exact allocated extent; and proven writable capacity for the subobjects at `+0x2838` and `+0x6ABC`.
- Evidence: disassembly `0x1B240–0x1B2B0`, `0x1B43C–0x1B4B8`, `0x383DC–0x384B8`, `0x384B8–0x38640`, `0x39480–0x3967C`; full-image direct-call sweeps for `0x384B8`, `0x383DC`, `0x383FC`, and `0x3841C`; matching SHA-256 above. Static/read-only only. No runtime decode or game launch. PR20 and PR27 remain untouched.


## Finding 64 — NXIMPORT `nximport_keys` creates the NUP context before both calls to 0x384B8

- Reverified the protected NXIMPORT binary SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The earlier question about the origin of x23 is now resolved for the two `nximport_keys` callsites. In setup at `0x1ABCC–0x1ABE0`, the function first allocates a separate `0x100000)-byte buffer with `malloc` and retains it in x25, then calls `0x34BEC). The returned pointer is copied to x23 at `0x1ABE0`; this same x23 is passed as x0 to `0x384B8` at `0x1B2AC` and `0x1B4B0`.
- Direct inspection of `0x34BEC–0x34C6C` confirms that `0x34BEC` calls `malloc(0x176E0)` (`0x34BF4–0x34BFC`) and initializes fields within the returned allocation, including offsets around `+0x7598), `+0x75D8), `+0x7608), `+0x761C), `+0x7648), and `+0x76D8). This matches the previously recorded allocation-size evidence in Finding 31. Thus, for this caller path, x23 is not the earlier configuration-key string: it is overwritten with the newly allocated NUP context pointer before either `0x384B8` call.
- Immediately after storing x23, `nximport_keys` calls `0x38198` with x0 still holding the new context and arguments w1=`100`, w2=`27` (`0x1ABD8–0x1ABE4`). The helper begins by checking a state field at context+`0x761C` and dispatches based on the supplied selector values. This is initialization/configuration of the newly created context, but the complete semantic meaning of selectors 100 and 27 remains unassigned.
- The following `0x2F09C` check gates further setup. On the successful path, the function proceeds to worker-pool setup; the separate worker argument is a stack structure passed in x3 to `pthread_create` at `0x1AD00). The x23 context is retained by the parent routine and later used directly for NUP processing; do not conflate it with the worker argument.
- This corrects the open question in Finding 63: the two `nximport_keys` callsites pass a context allocated immediately beforehand by `0x34BEC`, with requested allocation size `0x176E0). It does not yet prove that every context reaching the third direct callsite at `0x391B4` has the same provenance, nor does the allocation size alone prove every subobject's writable extent or the semantic roles of the fields.
- Evidence: NXIMPORT disassembly `0x1AA64–0x1AD10`, `0x1B240–0x1B2B0), `0x1B43C–0x1B4B4), `0x34BEC–0x34C6C), and `0x38198–0x38230`; SHA-256 above. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 65 — NXIMPORT NUP selector 100/27 sets a 2^27 context field; worker argument is separate from x23

- Reverified the protected NXIMPORT SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At `nximport_keys` setup `0x1ABD0–0x1ABE4`, the result of `0x34BEC` is placed in x23, then `0x38198` is called with x0=context, w1=100, w2=27. In `0x38198`, the selector-100 branch chooses w2 unless it is zero (then defaults to 27), validates the shift range, computes `1 << w2`, and stores the result at context+`0x7638` (`0x3823C–0x3829C`). For this exact caller, the stored value is therefore `0x08000000` (2^27). This identifies the concrete effect of the 100/27 initialization pair; the semantic name/meaning of this field remains unknown.
- The paired getter at `0x382F4–0x38394` handles selector 100 by loading context+`0x7638`, applying `clz`, and returning `31 - clz(value)` through the output pointer. This is consistent with reporting the highest-set-bit index for the configured power-of-two value; it does not establish the higher-level meaning of the setting.
- The `pthread_create` call at `0x1AD00–0x1AD0C` passes x3 as a stack-allocated worker argument block (`sp-0xC0)); it does not pass x23 directly as the pthread argument. The worker entry at `0x1BCCC` treats x0 as its worker-state pointer, locks a mutex at worker+8, and later obtains the NUP context via a pointer loaded from worker state (for example `0x1BDE0` loads [worker+0]). This keeps the worker-argument structure distinct from the NUP context allocated by `0x34BEC` and held in x23.
- The third direct callsite to `0x384B8` remains at `0x391B4`, inside a separate wrapper beginning `0x3916C`. That wrapper forwards its incoming x0 unchanged as the context argument and marshals other arguments through stack slots; it contains no allocation of the context. The inspected full-image direct-call sweep found no direct `BL` to `0x3916C`; therefore the upstream origin of x0 for this path remains unresolved. Do not assume it shares the `nximport_keys` allocation provenance solely because it calls the same processing routine.
- The same sweep found no direct `BL` references to `0x3841C`; its size-like computation remains unconnected to a context allocation in the available direct-call evidence. No capacity inference is made from that helper.
- Evidence: disassembly `0x1ABD0–0x1ABE8`, `0x1ACFC–0x1AD0C`, worker entry `0x1BCCC–0x1BE24`, selector setter/getter `0x38198–0x38394`, wrapper `0x3916C–0x391E8), and full-image direct-call text sweep; matching SHA-256 above. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 66 — NXIMPORT NUP context constructor and destructor establish an outer allocation lifecycle

- Reverified the protected NXIMPORT binary SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Constructor `0x34BEC` requests exactly `0x176E0` bytes from `malloc` (`0x34BF4–0x34BFC)); if allocation fails, it returns null. On success it initializes fields within the returned block, including zeroing pointer/state locations at offsets `+0x75B0`, `+0x75B8`, `+0x75C0`, `+0x75D8`, `+0x7608`, and `+0x7648`, plus other state fields. It also writes a value `0x08000000` at `+0x7638` in this constructor path. These are observed offsets/values; their semantic names remain unknown.
- Cleanup routine `0x34C88` accepts the outer pointer in x0 and returns immediately for null. It inspects outer-context fields including `+0x75D8`, `+0x75E8`, `+0x75B8`, `+0x75C0`, `+0x7608`, and `+0x7620`. It releases a nested object referenced through `+0x75E8), including its embedded allocation/callback state at child offsets `+0x6AC8` and `+0x6AD0); it separately handles the object at `+0x7608), and finally releases the outer context. The outer release uses the callback at `+0x75B8` with userdata at `+0x75C0` when present, otherwise falls back to `free(outer)`. The cleanup also has an error return path (`-64`) when the state at `+0x75D8` is nonzero.
- This establishes a concrete constructor/cleanup lifecycle for the `0x176E0)-byte context and confirms that it owns or tracks additional nested resources. It does not establish the semantic purpose of each field, the full ownership contract for every nested pointer, or that the separate wrapper at `0x3916C` receives this exact allocation.
- Wrapper clarification: `0x3916C` itself directly calls `0x384B8` at `0x391B4`, forwarding its incoming x0 unchanged. A full-image disassembly search found no other direct textual branch/call reference to `0x3916C`; no address-taking or indirect-dispatch provenance has yet been proven. The origin and allocation extent of that wrapper's incoming x0 remain open.
- Evidence: disassembly `0x34BEC–0x34DC0` and `0x3916C–0x391E8`; full-image NXIMPORT disassembly reference sweep; matching SHA-256 above. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 67 — NXIMPORT wrapper 0x3916C argument marshalling is confirmed; its incoming context provenance remains unresolved

- Reverified the protected NXIMPORT SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Wrapper `0x3916C–0x391E8` receives its first argument in x0 and preserves it unchanged as x0 for the direct call to `0x384B8` at `0x391B4`. The wrapper does not construct or allocate a replacement context in this range.
- Before the call, it saves x3 and x6 in callee-saved registers, loads one 64-bit value from each pointed-to input (`[x3]` and `[x6]`), and stores those values in local stack slots at `sp+0x30` and `sp+0x18`. It builds two stack-backed argument blocks: `sp+0x20` contains incoming x1/x2, and `sp+0x08` contains incoming x4/x5. It passes pointers to those blocks in x1 and x2 to `0x384B8`. After the call, it writes the saved values from `sp+0x30` and `sp+0x18` back through the original x3 and x6 pointers. This establishes observable in/out marshalling around the processing call; the semantic names and exact contracts of those pointed-to values remain unknown.
- A full NXIMPORT disassembly search found no direct branch/call targeting `0x3916C`, no displayed instruction reference targeting the `0x391xx` region other than local control flow, and no `ADRP` instruction displayed as targeting the `0x39000` page. A raw byte scan also found no literal little-endian 64-bit pointer value `0x3916C` in the file. These negative searches do not rule out computed addresses, relocation-free relative tables, or indirect dispatch; they only mean no such provenance was established by these checks.
- Consequently, x0's origin and allocation extent for this wrapper path remain open. It is not valid to identify it with the `0x34BEC` allocation solely from the shared call to `0x384B8`.
- Evidence: full disassembly windows `0x3916C–0x391E8` and surrounding `0x390xx–0x392xx); full-image `llvm-objdump -d` text search; ELF section/program-header mapping; raw binary 64-bit pointer scan; matching SHA-256 above. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 68 — NXIMPORT 0x39030 performs a hash-table lookup and replaces the cached NUP object reference

- Reverified the protected NXIMPORT binary SHA-256 before and after the targeted disassembly review: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- Routine `0x39030` first checks the outer-context field at `+0x75F0`; if it is null, it returns without entering the lookup body. Otherwise it reads a 32-bit key/state value from context+`0x7504` (via x21 = x0+`0x7000`) and applies a sequence of 64-bit multiply, XOR, rotate, and shift operations using fixed constants to derive a hash value. The exact hash algorithm/name is not asserted.
- It obtains a table descriptor from context+`0x7608`. The descriptor supplies a bucket-array pointer and a bucket-count-like value; the routine derives a bucket index using `count - 1` as a mask, then probes bucket entries. Each candidate node is checked by comparing its 32-bit field at node+`0x6AB4` with the context key. The observed loop advances the bucket index and stops on a matching key or a null/empty candidate. This supports a hash-table lookup interpretation; exact table layout invariants and key semantics remain unverified.
- After the lookup, the routine releases the previously referenced object at context+`0x75E8` when present. The release path consults the child object's callback/userdata fields at `+0x6AC8` and `+0x6AD0`, with a `free` fallback for the relevant pointers. It then clears context+`0x75E8`, stores the lookup result (matching node or null) at context+`0x75F0`, writes the key to context+`0x75F8`, and writes `0xFFFFFFFF` to context+`0x7600`.
- Full direct-call inspection around this routine identifies callsites at `0x36780` and `0x38740`; the callsite contexts are preserved in x20 and x19 respectively before the call. This establishes two direct callers in the same NXIMPORT image, but does not establish the higher-level meaning of the key, node, or cached object.
- This is a distinct, more precise characterization of the routine immediately preceding wrapper `0x3916C`. Adjacency does not establish that `0x3916C` calls `0x39030` or that the wrapper participates in this cache lookup. The wrapper's incoming x0 provenance remains unresolved.
- Evidence: `llvm-objdump -d --start-address=0x38f00 --stop-address=0x39240`; exact instruction window `0x39030–0x39168`; direct caller instructions around `0x36780` and `0x38740`; SHA-256 before/after. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 69 — NXIMPORT 0x37C0C initializes and populates the 0x7608 hash table; both cache-lookup callers are confirmed

- Reverified the protected NXIMPORT SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The two direct callers identified in Finding 68 are now classified at their callsites. At `0x36774–0x36780`, the `nximport_nup_extract` context is preserved in x20, and the call to `0x39030` is gated by context state `+0x7610 == 1) and a non-null pointer at `+0x7608`. At `0x38730–0x38740`, the context is preserved in x19, and the call is gated by a nonzero caller-state field and a non-null `+0x7608` pointer. Thus both are real cache-refresh/lookup callsites, but their differing gates should not be collapsed into one semantic state without further tracing.
- The table setup/population path around `0x37C0C–0x38028` provides direct evidence for the descriptor layout and construction. The descriptor pointer is kept in the outer context at `+0x7608`; the descriptor's first qword is the bucket-array pointer, the qword at descriptor `+0x10` is used as the bucket-count/capacity value, and the qword at descriptor `+0x08` is a count-like field. In the fallback allocation path, code allocates a 24-byte descriptor and a zeroed 512-entry bucket array, stores the descriptor pointer at outer-context `+0x7608`, and initializes descriptor fields before insertion. The callback allocator path requests 24 bytes for the descriptor and allocates the bucket storage using the computed capacity.
- Population iterates an existing pointer array and reads each candidate's 32-bit value at node+ `0x6AB4`. It applies the same multiply/XOR/rotate/shift hash-mixing sequence seen in `0x39030`, masks by `bucket_count - 1`, and uses linear probing. Empty buckets receive the node pointer; occupied buckets are compared by the 32-bit `+0x6AB4` value and probing continues on mismatch. The descriptor count-like field is incremented as entries are inserted. This independently corroborates the hash-table interpretation in Finding 68 and establishes that `+0x6AB4` is the compared 32-bit node key for this table, without assigning a higher-level semantic name to it.
- A separate growth/refresh path at `0x37D38–0x37E14` allocates or resizes the bucket storage based on the descriptor's capacity/count fields, clears the new storage, and repopulates it. Failure paths clear the outer-context `+0x7608` field and return an error. Cleanup at `0x34D40–0x34D88` releases the descriptor and its bucket storage through the configured allocator callback or `free` fallback.
- Important distinction: the hash table is built from an existing array of node pointers. This pass does not identify where those nodes are created, what domain the 32-bit key represents, or the ownership/lifetime of the source pointer array. It also does not resolve the separate `0x3916C` wrapper's incoming context provenance.
- Evidence: targeted disassembly `0x366C0–0x36840`, `0x38680–0x38820`, `0x37C0C–0x38028`, and cleanup `0x34CD0–0x34DA8`; full-image reference sweep for context offset `+0x7608`; matching NXIMPORT SHA-256 before/after. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.

## Finding 70 — NXIMPORT child-object constructor assigns the hash-table key from a validated input header

- Reverified the protected NXIMPORT SHA-256 before and after inspection: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The allocator/constructor path at `0x34580–0x34660` requests a child object of exactly `0x6AD8` bytes through the supplied allocator callback or `malloc`. It stores allocator/deallocator state at child offsets `+0x6AC0`, `+0x6AC8`, and userdata at `+0x6AD0`, then invokes initializer `0x34664`.
- Initializer `0x34664` first clears the 64-bit region beginning at child `+0x6AB4` (`0x346E8`), so the 32-bit key field starts at zero. On the parsed-header path, it checks that the input starts with the 32-bit marker `0xEC30A437` (`0x34714–0x34724`), reads the following 32-bit word from input+4, and stores that value into child `+0x6AB4` (`0x34728–0x34738`). It then calls helper `0x36D84` with the child's internal data region and supplied input length; on success it sets a separate state field at child `+0x6AB8` to 1 (`0x3473C–0x3474C`).
- A small accessor at `0x349FC–0x34A08` returns the 32-bit value at object+`0x6AB4`, confirming that this offset is deliberately exposed as a key-like field. This ties the table's compared key from Findings 68–69 to a value copied from the second 32-bit word of a `0xEC30A437`-marked input header; the higher-level meaning of that word remains unknown.
- The constructor also supports a non-parsed initialization path: it leaves the key zero and does not set the parsed-state flag. Therefore not every allocated child object is proven to have a nonzero/parsed key.
- This materially narrows the previous open question: the hash-table key is populated by the child-object initializer from a validated input header in this path. It does not yet establish where the collection of child-object pointers is assembled, whether all table nodes use this constructor path, or what the header key identifies at the application level.
- Evidence: targeted disassembly `0x3455C–0x3478C`, accessor `0x349FC–0x34A08`, hash-table insertion/lookup `0x37E30–0x38004` and `0x39090–0x39154`; SHA-256 before/after. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 71 — NXIMPORT hash-table population consumes the parsed child object's embedded pointer array; constructor path and owner slot are linked

- Reverified the protected NXIMPORT SHA-256 before and after the targeted full-image disassembly review: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The constructor helper at `0x3455C–0x34660` has a confirmed direct caller at `0x37960`. The caller prepares x0/x1/x2/w2/w3 and a stack-backed allocator callback descriptor, calls `0x3455C`, then stores its returned child pointer at outer-context `+0x75E8` (`0x37960–0x37980`). A null return follows the error path `-64`. This identifies a concrete owner slot for this child-object creation path; it does not prove every child object is created through this callsite.
- In the hash-table builder `0x37C0C`, x19 is loaded from outer-context `+0x75E8`. The builder then reads the first two qwords of that child object: `[x19]` becomes the pointer iterated as the source pointer array, and `[x19+8]` is used as the iteration count/size input. Each non-null pointer in that array is read and inserted into the table using the candidate node's 32-bit field at `+0x6AB4` (`0x37E94–0x37F04`). This links the table's input collection to the parsed child object's embedded array rather than an unrelated outer-context array.
- Combined with Finding 70, the constructor's initializer `0x34664` receives the input pointer/length, stores the validated `0xEC30A437` header's second word into child `+0x6AB4`, and calls helper `0x36D84` with the child internal region. The present disassembly supports that the child object also exposes an array pointer/count at offsets `+0` and `+8`, which the hash builder later consumes. It does not yet prove that `0x36D84` is the producer of that array or identify the array's element layout/ownership; those remain the next tracing targets.
- Important correction to the earlier open question: the hash-table source pointer array is now tied to the child object stored at outer-context `+0x75E8`. The exact routine that allocates/fills the array and the provenance of the individual node pointers remain unresolved.
- Evidence: full-image NXIMPORT disassembly, caller window `0x37938–0x37988`, constructor `0x3455C–0x3478C`, hash-table builder `0x37C0C–0x37F08`; matching SHA-256 before/after. Static/read-only only. No binary modifications, runtime decoding, or game launch. PR20 and PR27 remain untouched.


## Finding 72 — NXIMPORT hash-table insertion path corrected: child +0x75E8 is not the source node-pointer array

- Reverified the protected NXIMPORT binary SHA-256 before and after the full targeted review: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- **Correction to Finding 71:** the interpretation that `[child+0]` and `[child+8]` form a node-pointer-array/count pair is incorrect for the constructor path inspected. Initializer `0x34664` allocates a copy of the supplied input buffer, stores the same returned pointer in the child object's first two qwords (`stp x0,x0,[x21]` at `0x346A8), with the alternate allocator path storing the same pointer at `0x34758`), stores the input byte length at child `+0x10`, and copies the input bytes into that allocation. Thus the first two qwords are duplicate buffer pointers in this path, not an array pointer and count. Finding 71's claim that `0x37C0C` iterates this child array must be withdrawn.
- The constructor caller is still directly confirmed: `0x37844` invokes `0x3455C` at `0x37960`, then stores the returned child pointer at outer-context `+0x75E8` (`0x37964)). The null path returns `-64`. The owner-slot relationship remains valid; the claimed array relationship does not.
- The complete `0x37C0C–0x38028` path instead shows that `0x37C0C` first releases the prior child object at outer-context `+0x75E8` (loads its first qword and deallocator/userdata at child `+0x6AC8/+0x6AD0`, then frees the child), clears the relevant cache/state slots, and stores its incoming x1 pointer at outer-context `+0x75F0`. It then obtains the hash-table descriptor from outer-context `+0x7608`.
- If the descriptor is absent, `0x37D38–0x37DE4` allocates a 24-byte descriptor and a zeroed 512-entry bucket array (callback allocator or malloc/calloc path), then stores the descriptor at outer-context `+0x7608`. The new descriptor is populated with the bucket-array pointer and initialized metadata before the incoming x1 node is inserted.
- The insertion block at `0x37F48–0x38004` hashes the 32-bit field at incoming node `x1+0x6AB4`, probes the descriptor's bucket array, compares candidate nodes' `+0x6AB4` fields, and stores the incoming x1 pointer in an empty bucket or replaces the matching-key bucket. The count-like field is updated. This is direct evidence that x1 is the node being inserted/replaced on this path; it is not evidence of iterating a child-owned pointer array.
- The resize/rebuild block at `0x37E18–0x37F34` reads existing entries from the old descriptor bucket array, rehashes non-null node pointers using their `+0x6AB4` key, and writes them into newly allocated bucket storage. This is the existing-table rehash path. The earlier description of this as iteration over the child object's embedded array is incorrect.
- Direct caller `0x38050` invokes `0x37C0C`; it resets state fields at context-relative `+0x761C), `+0x766C), and `+0x75E0` before the call. Other direct callers and the upstream provenance/ownership of x1 still require separate tracing. The table's higher-level key meaning remains unknown.
- **Impact on earlier findings:** Finding 69's statement that the initial table population iterates an existing child-owned pointer array is withdrawn. The verified portions of Finding 69 remain: descriptor is stored at outer-context `+0x7608`; it contains a bucket-array pointer and metadata; keys are read from node `+0x6AB4`; hash mixing and linear probing are visible; the table has lookup callers at `0x36780` and `0x38740`. The precise descriptor metadata semantics and all insertion call paths remain under investigation.
- Evidence: NXIMPORT disassembly windows `0x3455C–0x3478C`, `0x37844–0x37988`, `0x37C0C–0x38028`, `0x38030–0x38074), plus full-image reference sweep for `+0x75E8` and `+0x7608`. SHA-256 before/after matches. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 73 — NXIMPORT active-object slot +0x75F0 has multiple producers and downstream consumers

- Reverified protected NXIMPORT SHA-256 before/after the targeted read-only disassembly review: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The outer NUP context slot at `+0x75F0` has at least three distinct observed writers: constructor path `0x37974` stores the newly constructed child pointer (also stored at `+0x75E8`); hash-table update path `0x37CB4` stores incoming argument `x1`; cache-hit/selection path `0x3914C` stores selected node pointer `x22` after clearing `+0x75E8`. These are distinct state transitions; they do not prove all values have identical provenance or lifetime.
- Hash-table insertion routine `0x37C0C` stores incoming `x1` into `+0x75F0` at `0x37CB4`. The direct wrapper `0x38030` clears state fields then calls `0x37C0C` at `0x38050`, preserving its incoming argument registers. Full-image direct-branch sweep found this one direct BL to `0x37C0C`; it did not find a direct BL/B to `0x38030`. Indirect/computed dispatch and external entry remain possible and are not excluded.
- Downstream consumers include `0x35F34/0x35F40` and `0x36034/0x36040`, which load `+0x75F0` into argument registers for a later processing path; `0x38824`, which loads the pointer and reads two qwords at object offsets `+8` and `+0x10`; and lookup routine `0x39030`, which first checks `+0x75F0` for non-null before performing its key lookup. At `0x3914C`, selected table node is installed as the active pointer while `+0x75E8` is cleared.
- This establishes `+0x75F0` as a shared active/selected-object slot across constructor, table-update, lookup-selection and downstream processing paths. It does **not** yet establish a single C/C++ struct type, a universal ownership rule, or the upstream creator of the incoming `x1` node. The observed child at `+0x75E8` and active node at `+0x75F0` must not be conflated merely because one constructor path initially writes the same pointer to both.
- Evidence: full-image NXIMPORT disassembly and targeted windows `0x37844–0x37988`, `0x37C0C–0x38074`, `0x35F00–0x360C4`, `0x38800–0x38920`, `0x39030–0x39168`; SHA-256 before/after matches. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 74 — NXIMPORT has a second isolated input-header path that writes the same +0x6AB4 key field

- Reverified the protected NXIMPORT SHA-256 during this review: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- In addition to the initializer path already documented in Finding 70 (`0x34664)), a separate code path beginning at `0x348B0` writes the same 32-bit field at object-relative `+0x6AB4`. It computes the field address from the object base plus `0x6000 + 0xAB4` (`0x348EC–0x348F0), `0x34940`).
- In the `w4 == 0` branch, this path copies the supplied input bytes into an embedded buffer at object+`0x6AD8` using `memcpy` (`0x348F4–0x34920`). It then checks the first 32-bit word for marker `0xEC30A437` (`0x3495C–0x3496C`), reads the next 32-bit word from input+4, and stores it to object+`0x6AB4` (`0x34970–0x34988`). On successful helper processing via `0x36D84`, it sets the separate state field at object+`0x6AB8` to 1 (`0x3498C–0x3499C`).
- This is a second observed writer path for the table key field, independent in code location from `0x34664`. Both paths use the same 8-byte marker value followed by a 32-bit word copied into `+0x6AB4`; the semantic meaning of that word remains unknown.
- A full disassembly direct-branch search found no direct `BL/B` targeting `0x348B0` or `0x348D8`. This does not exclude indirect dispatch, computed control flow, or external entry. The caller/provenance of this second path therefore remains unresolved; it must not be merged with the `0x34664` constructor path without additional evidence.
- Evidence: NXIMPORT disassembly `0x348B0–0x349C0`, constructor path `0x34664–0x3474C`, hash-table key reads `0x37EA4–0x37EE4` and `0x37F48–0x37FD4`; full-image direct-branch search; matching SHA-256. Static/read-only only. No binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 75 — NXIMPORT 0x348B0 is a distinct bounded object-initialization routine; entry contract and call provenance remain partially open

- Reverified protected NXIMPORT SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- ELF unwind metadata contains an FDE with exact PC range `0x348B0..0x349C4`. This independently confirms that `0x348B0` is a distinct function entry, rather than merely an interior basic block of the preceding routine. Its prologue begins conditionally at `0x348D8`, after a register-only validation/early-return prefix.
- At entry, the routine rejects an x0 pointer that is not 8-byte aligned (`TST x0,#7`, `0x348B0–0x348B4)). It computes a minimum-size requirement of `0x6AD8`, or `x3 + 0x6AD8` when `w4 == 1`, and compares that requirement against x1 (`0x348B8–0x348CC`). Failure returns null at `0x348D0–0x348D4`.
- In the `w4 == 0` path, it copies x3 bytes from x2 to object+`0x6AD8` using `memcpy` (`0x348F4–0x34920`). In the alternate path it skips this copy and proceeds with x2/x3 as supplied. The common body initializes fields around object offsets 0, +8, +0x10 and the key region at +0x6AB4; when the relevant parse condition is met, it checks marker `0xEC30A437`, copies the following 32-bit word into +0x6AB4, invokes `0x36D84`, and on success sets +0x6AB8 to 1 (`0x34924–0x3499C`). This is consistent with the separate second writer path documented in Finding 74.
- A full-image direct-branch text search found no direct `BL/B` targeting `0x348B0` or `0x348D8`. The dynamic relocation table entries in `.rela.dyn` were also inspected; none of the listed relative relocations points to this function. These bounded checks do not exclude computed addresses, non-relocated relative dispatch tables, or external entry; the actual caller/dispatch provenance remains unresolved.
- The observed register usage supports only a provisional argument map (object pointer x0, available-size x1, input pointer x2, input-length x3, mode w4, parse/control flag w5). The code proves the checks and operations above, but not source-level parameter names or the semantic meaning of the 32-bit header word.
- Evidence: NXIMPORT disassembly `0x348B0–0x349C4`; ELF `.eh_frame` FDE covering `0x348B0..0x349C4`; full-image direct-branch search; `.rela.dyn` inspection; matching SHA-256. Static/read-only only. No binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 76 — NXIMPORT 0x36D84 parses a bounded post-header stream through three staged sub-parsers

- Reverified the protected NXIMPORT binary before and after disassembly: SHA-256 `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The two previously identified callers pass the same general shape to `0x36D84`: an object-relative destination at child/object+`0x18`, a pointer to the input header, and an input length. The caller at `0x34710–0x34738` passes `x1=[child+8]` and `x2=child length`; the caller at `0x34970–0x34988` passes `x1=input pointer` and `x2=input length`. The callee itself advances the input pointer by 8 and subtracts 8 from the supplied length, so its parsing body operates on the bytes following the 8-byte prefix.
- `0x36D84` rejects lengths below 9 (`0x36DA8–0x36DB0`). It first calls `0x2FD98` with destination `x0+0x2818`, input `x1+8`, remaining length `x2-8`, and the object base as an additional argument (`0x36DB4–0x36DDC`). It checks the helper's return for an error sentinel before continuing (`0x36DE0–0x36DE4`).
- It then runs three staged helper passes through `0x2DF8C`, with initial per-pass limits loaded as 31, 52, and 35 (`0x36DF4–0x36E0C`, `0x36E60–0x36E7C`, `0x36ED0–0x36EE8`). After each pass it validates the returned count against that pass's limit and validates a second returned field against maximum values 9, 10, and 10 respectively (`0x36E18–0x36E2C`, `0x36E88–0x36E9C`, `0x36EF4–0x36F08`). The pass outputs are consumed by `0x36FC8), which is called with destination offsets `+0x1008` and `+0x1810` for the first two passes; the final call uses the object base as destination. Each pass also supplies distinct constant-table address pairs and the shared auxiliary region at object+`0x6828`.
- After the third pass, `0x36D84` checks that a 12-byte final descriptor lies within the remaining input span (`0x36F30–0x36F3C`). It then requires each of the three 32-bit lengths in that descriptor to be nonzero and no larger than the remaining available byte count, storing them at object+`0x681C`, `+0x6820`, and `+0x6824` (`0x36F70–0x36FB8`). On success it returns the descriptor's offset relative to the original input plus 12 (`0x36FB4–0x36FC0)); parse/validation failures return `-30` (`0x36F40–0x36F44`).
- The helper `0x36FC8` itself constructs lookup/decoding tables from signed 16-bit values and auxiliary tables; its body includes table initialization, bounds/shape-dependent loops, and writes through the supplied destination and auxiliary pointers (`0x36FC8–0x37230`). This is direct evidence of table construction, but the semantic names of the tables, the format's codec identity, and the meaning of the three final lengths are not established.
- Both caller paths set the state field at object+`0x6AB8` to 1 only after `0x36D84` returns without the error sentinel (`0x3473C–0x3474C`; `0x3498C–0x3499C`). This links successful staged parsing to the previously observed initialized-state flag without proving what higher-level consumer uses it.
- **Evidence boundary:** this establishes a common 8-byte-prefix skip, three bounded parse/table-build stages, a final 12-byte descriptor with three checked lengths, and the success-state transition. It does not identify the file/container format, codec, meaning of the header word at +4, or whether the three lengths represent compressed, decoded, or otherwise distinct regions.
- Evidence: NXIMPORT disassembly windows `0x346D0–0x34770`, `0x34970–0x349AC`, `0x36D84–0x36FC8`, and `0x36FC8–0x37230`; SHA-256 before/after matches. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 77 — NXIMPORT helper 0x2DF8C is a bounded variable-bitstream symbol reader

- Reverified the protected NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- At entry, `0x2DF8C` preserves five input registers as working state: x0 output buffer, x1 output-count/capacity pointer, x2 auxiliary state pointer, x3 input byte pointer, and x4 available input byte count. This is a provisional register-role description based on observed loads/stores, not source-level parameter names.
- For input lengths `x4 <= 7`, the helper zero-initializes an 8-byte stack staging area, copies exactly x4 bytes from the input into it, then recursively calls itself with the staged pointer and an 8-byte available span (`0x2DFC4–0x2DFFC`). The outer call compares the recursive result with the original short length and converts an overrun-like result to `-20` (`0x2DFFC–0x2E010`). This establishes a zero-padded short-input path; it does not establish that arbitrary truncation is accepted.
- For longer input, it reads a 32-bit control word from the start of the input. The low four bits are validated to be no greater than 10 (`0x2E014–0x2E040`). A derived parameter is stored through x2, and the helper initializes the output buffer for `(*x1 + 1)` 16-bit entries (`0x2E014–0x2E068`).
- The main loop extracts variable-width fields from a moving 32-bit word window, tracks bit position, computes a symbol/value, and writes 16-bit results into x0 at an index bounded by the count loaded from *x1 (`0x2E084–0x2E1A8`). It has explicit input-window adjustment when the current read would cross the end of the available input (`0x2E09C–0x2E144`; `0x2E1CC–0x2E20C)).
- Terminal conditions distinguish an incomplete/invalid symbol state and return negative error values: `-48` at `0x2E220–0x2E224` and `-20` at `0x2E230`. On the successful path, it stores the updated output count through x1 and returns the number of input bytes consumed relative to the original input pointer (`0x2E260–0x2E278`).
- The helper is called three times by `0x36D84`, each time with a different initial output limit (31, 52, 35) and with the remaining input pointer/length. This connects the variable-bitstream reader to the three staged table-building passes. The exact symbol alphabet, coding convention, and format identity remain unknown.
- **Evidence boundary:** direct instructions establish bit-window reads, variable-width extraction, bounded 16-bit output writes, short-input zero-padding, consumed-byte return, and explicit negative error paths. Calling this Huffman, arithmetic, range, or any named codec is not supported by this evidence alone.
- Evidence: NXIMPORT disassembly `0x2DF8C–0x2E278` and call sites `0x36DF4–0x36E0C`, `0x36E60–0x36E7C`, `0x36ED0–0x36EE8`; SHA-256 matches the protected original. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 78 — NXIMPORT helper 0x2E2D4 expands bounded byte-coded length data and builds a lookup structure

- Reverified the protected NXIMPORT binary SHA-256 before analysis: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The helper at `0x2E2D4` rejects a negative signed control byte and rejects a decoded count that is not below the supplied bound (`0x2E2EC–0x2E300)). It then dispatches on the sign of that control byte.
- In the nonnegative-control path, it calls `0x2E874` with the control value as a count-like argument and a fixed mode value 6 (`0x2E304–0x2E330)). In the negative-control path, it derives a count from the control byte, checks it against the caller-supplied output bound, and expands packed bytes into two 4-bit values per byte (`0x2E350–0x2E3E0)). This is direct evidence of two distinct input representations; the semantic meaning of the control byte is not yet established.
- After expansion, the helper clears a 0x34-byte state/output region and counts entries by value. Every expanded value is checked to be no greater than 12 before it is used as an index into a 13-entry 32-bit counter array (`0x2E3E8–0x2E428)). It computes and stores a derived bit-width/state value through the supplied auxiliary pointer, and rejects inconsistent aggregate/count conditions (`0x2E448–0x2E484)).
- The subsequent construction path validates a requested symbol count no greater than 255, a parameter no greater than 12, and a computed input span against the supplied available length (`0x2E5D8–0x2E61C)). It walks signed 16-bit entries; negative-one entries trigger insertion of a byte-valued index into a generated table, while nonnegative entries are range-checked and written as 16-bit values (`0x2E650–0x2E69C)). Further loops populate packed table entries/lookup slots using the per-symbol values and generated offsets (`0x2E6A0–0x2E858)).
- Error returns observed in this helper include `-72`, `-46`, `-44`, and `-20`; successful construction returns zero (`0x2E348–0x2E4F4`, `0x2E5D8–0x2E870`). These are implementation-level return values, not named format errors.
- This helper is called from the `0x2FD98` initialization path with scratch regions inside its caller-provided workspace. Together with Finding 77, this links bounded variable-bitstream symbol extraction to subsequent length/value expansion and lookup-table construction. The exact code convention, symbol alphabet, table semantics, and codec/container identity remain unproven.
- **Evidence boundary:** direct instructions establish bounded count checks, dual-form byte expansion (including nibble unpacking), a maximum expanded value of 12, 16-bit entry processing, generated byte-index/lookup data, and explicit error returns. They do not prove Huffman or any other named coding scheme.
- Evidence: NXIMPORT disassembly windows `0x2E2D4–0x2E4F4`, `0x2E5D8–0x2E870`, and caller setup `0x2FE08–0x2FE48`; SHA-256 matches the protected original. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.


## Finding 79 — NXIMPORT helper 0x2E874 performs a bounded table-driven byte transformation

- Reverified the protected NXIMPORT binary SHA-256: `f5d4c5d056a89d21e97f05df777938d786ec9e9bae6919e17082b1a055c76003`.
- The nonnegative-control branch of `0x2E2D4` calls `0x2E874` with output destination, a decremented output bound, a pointer to the bytes after the control byte, the control value as a count-like argument, fixed mode value 6, and the caller-provided auxiliary/workspace argument (`0x2E304–0x2E330`). The seventh argument is loaded from the caller's stack frame into x6 by `0x2E874`.
- `0x2E874` rejects workspace/available-span values below `0x200` (`0x2E898–0x2E8B0)). It calls `0x2DF8C` to produce a bounded sequence and checks the returned count against the supplied count-like limit (`0x2E8C8–0x2E8FC)). It then computes a required workspace size from the returned count and checks it against the supplied span before continuing (`0x2E900–0x2E92C)).
- The helper next calls `0x2E5D8` with a workspace beginning at caller-workspace+`0x200`, a computed table/record span, and remaining workspace bounds (`0x2E964–0x2E988`). It subsequently reads 16-bit table metadata and uses table entries containing 16-bit and byte fields to produce output bytes. The main paths repeatedly perform bounded input/output comparisons and emit byte values through the output pointer (`0x2EA48–0x2EB80`, `0x2EC40–0x2ED7C`, `0x2ED88–0x2F00C`).
- Separate tail paths handle short remaining input lengths by selecting byte positions for lengths 1 through 7 and checking available input before reading (`0x2EB88–0x2EC3C)); this is not evidence that arbitrary truncated input is accepted.
- The helper returns negative errors on insufficient bounds or invalid intermediate results, including `-1` and `-44` in observed branches (`0x2E8A8–0x2E934), `0x2F00C` onward). Exact output semantics, transform alphabet, and relation to any named codec remain unproven.
- **Evidence boundary:** this establishes a bounded sequence-extraction stage followed by a workspace/table setup and table-driven byte emission, including explicit handling of short tails. It does not identify the algorithm or container format.
- Evidence: NXIMPORT disassembly `0x2E874–0x2F08C` and caller `0x2E2D4–0x2E330); SHA-256 matches the protected original. Static/read-only only; no binary modification, runtime decode, or game launch. PR20 and PR27 remain untouched.
