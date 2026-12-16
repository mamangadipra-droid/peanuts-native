# Project roadmap record: PR21–PR23

**Status:** Scope/reference record. This document does not claim that implementation, testing, or any PR is complete.

This roadmap records the project owner's clarified intent. Existing pull-request titles or historical metadata must not silently redefine these scopes.

## PR21 — Android ARM64 native-library investigation

Inspect the six Android ARM64 native libraries:

- `libnxhost` (the exact filename may include a game title ID)
- `libnximport.so`
- `libnxlaunch` (the exact filename may include a game title ID)
- `libnxpack.so`
- `libunoodle.so`
- `libzbicdec.so`

Investigate each library's responsibility, dependencies, call relationships, and relevant compression/decoding mechanisms. Clearly separate verified evidence from hypotheses. Preserve the exact filenames and title ID associated with each binary in the evidence inventory; do not assume game-specific variants are interchangeable.

## PR22 — Universal Game Decoder

Build a universal decoder intended to support all games, using the findings from the six-library investigation as a foundation. The intended scope is not limited to a single game.

## PR23 — EXE-format game support

Develop support for Windows `.exe` games in Peanuts Native, including:

- NSP and EXE games in one Game Library.
- EXE game detection and import.
- Execution through Wine + Box64.
- DXVK/VKD3D integration.
- Per-game profiles and RAM/CPU/GPU/compatibility management.
- Initial Android testing on devices with more than 8 GB RAM.

## Dependency order

**PR21 investigation → PR22 universal decoder → PR23 EXE support**

The sequence is intentional: PR21 establishes evidence about the native libraries; PR22 uses that foundation for a universal decoder; PR23 builds EXE-game support into the wider platform.

## Engineering guardrails

- Do not infer project scope solely from existing PR titles.
- Do not present hypotheses as verified facts.
- Do not claim a milestone is complete without implementation and test evidence.
- Preserve source binaries, logs, hashes, and investigation artifacts.
- Keep this roadmap separate from PR20's L.A. Noire rendering investigation and PR27's community integration.
- This record is on a dedicated documentation branch. It does not modify `main`, PR20, or PR27.
