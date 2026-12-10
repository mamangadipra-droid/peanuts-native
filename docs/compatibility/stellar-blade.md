# Stellar Blade compatibility investigation

## Requested target device

- iQOO 15R
- 12 GB RAM (reported by the device owner)

## Current status

**Not implemented; compatibility is unverified.** The current Peanuts Native codebase targets original Nintendo Switch software. A profile entry or `profile.bin` cannot by itself add support for a title that targets a different console generation or requires unsupported system services, GPU features, firmware, or executable formats.

## Required investigation before adding a game profile

1. Verify the game's actual platform/release and whether it is within this emulator's supported scope.
2. Confirm the exact title ID and executable/module build IDs from a legitimate copy and its matching update, if applicable.
3. Inspect the emulator's existing profile format and determine whether a `profile.bin` is actually required. Do not invent a binary or use guessed IDs.
4. Identify missing CPU, GPU, OS, firmware, and system-service functionality.
5. Only add a profile after the title is confirmed to be in scope; add runtime tests and record boot/gameplay results separately.

## Acceptance criteria

- A verified profile is added only when the title is supported by the emulator architecture.
- Any required profile binary matches the repository's documented format and verified game metadata.
- Build success is not treated as proof of runtime compatibility.
- Device testing records whether the game boots, reaches gameplay, and remains stable on the iQOO 15R (12 GB).

## Important note

The iQOO 15R's 12 GB RAM is useful test context, but RAM alone cannot establish compatibility. Do not claim Stellar Blade runs until there is a successful runtime test on the target device.
