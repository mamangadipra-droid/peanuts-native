# Unravel Two (`0100E5D00CC0C000`) — PR #40 Investigation Notes (Draft)

- **Status:** Draft / Blocked on container & shader pipeline gaps (decision: **a** — document gaps only before any parser/runtime work).
- **Isolation:** Branch `experiment/pr41-unravel-two` (`~/peanuts-pr41-unravel-two`). `main`, PR #20, PR #27, PR #39, and `recovery/pr27-six-commits` are untouched.
- **Dump source (read-only):** `Download/Unravel TWO [0100E5D00CC0C000] + update` (`exefs`, `romfs/NVN`, `romfs/NVNKits`).

## Confirmed Findings
- **Archive set (`NVNKits`):** `Data.kit` (`1,509,189` B, SHA-256 `43d0bae1cca9c43774750071760b9fc0a9e28cf54c33366b7259ba8e878b7f54`, magic `kit!`) + `Data.kit.0`..`Data.kit.11` = `2,364,435,053` B total.
- **Engine / media:** PhyreEngine (`Pike.fspro.NVN.phyre` -> `RYHPP` / `!NVN`), FMOD `.bank` (`Master Bank`, `Music Bank`), 4x `.mp4`.
- **Chunk layout (`Data.kit.0`..`11`):** `Data.kit.0` carries JSON-like config/variables; `Data.kit.1`..`11` contain `RYHPP` + `!NVN` payloads.
- **`Data.kit.1` probe:** `1,045` `RYHPP` occurrences (`8,351`–`490,703` B deltas across first 30 intervals), `NVN=2,267`, `Shader`/`shader`/`SPIR`/`GLSL`/`PHRY=0`; early prefixes show 4-byte + `f12c` (`11505`) or `f22b` (`11250`).

## Confirmed Gaps
- **No `kit!` / `NVNKits` container parser:** `Kits.java` / `KitsJvmTest.java` (`android/`) handle internal APK/kit packaging, not Switch `NVNKits` archives.
- **No PhyreEngine / `RYHPP` -> NVN/SPIR-V pipeline in `dm/`:** Cannot reuse the `.big.nx` / `BTCDBTCD` shader translation path.

## Next Gate
- Keep PR #40 as **Draft**. Re-open parser/extractor prototyping in `.tmp-unravel2/` only if a future milestone explicitly approves `kit!` / `RYHPP` decoding.
