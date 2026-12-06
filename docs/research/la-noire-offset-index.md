# L.A. Noire chunk offset index (unverified integration)

This document records the two offset listings supplied for investigation. It does not register the files with the Peanuts runtime and does not make L.A. Noire playable or add support for its asset format.

## Supplied inputs

- `props.big.nx.offsets.txt`: entries name `intermediate/chunks/props/...normal_lod.chunk.nx` assets.
- `props.high.big.nx.offsets.txt`: entries name `intermediate/chunks/props/...high_lod.chunk.nx` assets.

The uploaded listings have two apparent fields per row: a decimal byte offset and a path. Their source container, version, total byte size, compression, endianness, and whether offsets are absolute or relative to a subfile have not yet been established. The text listings alone do not contain the chunk payload bytes or a per-entry size.

## Required evidence before a reader can safely use the index

1. The exact source `.big` container(s), including file size and version/build.
2. A verified format description or independently validated parser identifying the index header, entry boundaries, offset base, and payload sizes.
3. At least a few known chunks whose extracted payloads match the named asset paths.
4. A defined consumer in the L.A. Noire game's rendering/asset-loading path. The existing Peanuts NX asset reader handles Nintendo SARC, BNTX, and BFFNT containers from RomFS; it is not evidence that it can parse this `.nx` chunk index.
5. Tests for malformed, duplicate, out-of-range, overlapping, and truncated entries.

## Safety requirements for a future parser

- Parse decimal offsets with checked integer conversion.
- Reject overflow and offsets outside the source file.
- Require a verified size for each entry before reading payload bytes.
- Keep normal and high LOD namespaces separate.
- Do not alter the generic SARC/BNTX/BFFNT parsing path.
- Do not claim the runtime consumes the index until an end-to-end load test passes.

## Current conclusion

The uploaded offsets are useful as a candidate path-to-offset inventory for L.A. Noire, but are not sufficient on their own to reconstruct or load assets. No runtime integration has been made from these listings.


## Android packaging status

The Android Gradle build is configured to copy these two original text inventories to `assets/la-noire/` during `preBuild`. This is metadata-only packaging: it does not bundle the source `.big` containers or the proprietary `.nx` payloads and does not imply that the runtime can decode or render them. The two source listings must be committed at the input paths documented in the build task before the APK build can pass.
