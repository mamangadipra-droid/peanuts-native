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

## Verified findings added — 2026-12-17

### libzbicdec.so

- Exports `zbic_decompress` at VA `0x191b8` and `zbic_error_name` at VA `0x19200`.
- Contains Zstandard 1.5.7 version text and Zstandard error messages.
- Its dynamic undefined imports are libc allocation/memory routines; no dynamic `ZSTD_*` imports were found.
- `zbic_decompress` clamps its second register argument to `INT64_MAX`, calls internal routine `0x16634`, and converts an error-like result to a negative return through helpers `0x8fb4` and `0x8fcc`.
- Internal routine `0x16634` allocates a `0x176e0)-byte context/workspace, initializes it, calls `0x15e64` with the four saved register arguments, then cleans up.
- `zbic_error_name` returns `"no error"` for non-negative input; negative values are mapped through internal lookup `0x8fd8`.
- The exact exported prototype, argument order, and full return contract are not yet proven. A one-shot Zstandard decode wrapper is a strong interpretation, not a fully validated ABI contract.
- No runtime frame decode was performed.

Detailed evidence: `PR21_decoder_static_findings_16.txt` (local analysis artifact; hash `2db544894fc94188c0bfe7ab7f808220a394a224e8d1bb2785225926533446b1`).

### Earlier verified findings retained

- `libnxlaunch` directly imports/calls `nxhost_main`.
- `libnxpack` embeds Python 3.14 and runs Python tools through an isolated embedded-Python bridge; no evidence yet that the library itself is a game decoder.
- `libunoodle` contains a stream parser and dispatch paths associated with Kraken, Mermaid, and Leviathan IDs; visible LZNA and BitKnit dispatch targets are failure stubs in this binary.
- `libnxhost` contains an Oodle-related module/symbol-resolution path and Oodle job/serve diagnostics; a direct NXHOST-to-LIBUNOODLE call edge has not been established.
- `libnximport` contains NCZ/Zstd/LZ4-related diagnostics, but its observed zlib inflate call sites so far are in key and firmware-font contexts; an NCZ-to-`zbic_decompress` call edge remains unproven.

## Next investigation steps

1. Trace all references/callers of `zbic_decompress` across the available binaries and identify the actual NXIMPORT NCZ/Zstd decode path.
2. Reconstruct the NXHOST Oodle job/serve state flow and separately trace Zstd diagnostic call sites.
3. Map each library's caller/callee edges and argument contracts before designing a decoder API.
4. Preserve evidence/hypothesis separation and recheck original SHA-256 values after any further inspection.

## Guardrails

- Static/read-only investigation only; no binary modification or runtime decode claim.
- PR20 rendering investigation and PR27 community integration remain untouched.
- PR21 is the six-library investigation; PR22 is the universal decoder; PR23 is EXE game support.
- Do not mark PR21 complete until call relationships, contracts, and test evidence are sufficient.
