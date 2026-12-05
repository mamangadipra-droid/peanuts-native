# Persona 5 Strikers — experimental Android profile

Target: US base release 1.0.0 (v0), title ID `0100801011C3E000`. The main, SDK and subsdk0 NSO build identifiers match the supplied ExeFS; the supplied rtld was also inspected. The RomFS marker `data/motor_rsc/system.rdb.bin` was confirmed in the supplied data.

## Shader survey

The complete 522,123,431-byte system archive contains 11,692 IDRK records, including 11,556 G2S-type records. The local candidate table contains 22,976 distinct shader keys (20,188 pixel, 2,650 vertex, 138 compute); 100 evenly spaced keys were recomputed against the archive and all matched. These are structural results, not Vulkan translation or complete RomFS coverage. Existing IDRK/GLSLC readers should be used for full on-device discovery. Empty tables are intentionally provisional so the known partial inventory is not mistaken for a complete targeted map.

## Remaining validation

- Generate Android runtime profile during the normal packaging build; check generated profile and title recognition.
- Run full shader discovery and translation against the user's own complete game dump. Inspect any missing sources and regenerate map/pairs/facts using the repository tools.
- Verify runtime memory and depth assumptions, ARM64 rewriting (including the previously reported jump-table failure), launch, rendering, and gameplay on Android. Do not mark playable before device tests.

Only metadata is committed; no game executable, shader binary, or ROM contents are included.

## ARM64 scheduled dispatch

The reported branch at main+0x496f20 was inspected in the supplied NSO. It uses a signed table entry, a 64-bit copy of the table base and a delayed indirect branch; the read-only table contains ten entries. The scheduled offset recognizer now follows that copy only when its reaching definition and original base are proven. Synthetic regression cases cover valid copies and clobbers. Full NSO rewrite and device execution have not been verified.
