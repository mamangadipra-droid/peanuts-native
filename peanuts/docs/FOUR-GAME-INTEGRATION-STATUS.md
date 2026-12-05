# Four-game profile integration audit

Audit basis: files previously uploaded to the ChatGPT Library and the profile archive
`PeanutsNV-four-game-profiles.zip`. NSO Build IDs were read from the NSO0 header
at offset `0x40`; title IDs were read from the NPDM ACI0 program ID.

## Module identity matches

| Game | Title ID | NPDM program ID | NSO module identity |
|---|---|---|---|
| Persona 5 Strikers | `0100801011C3E000` | `main.npdm` matches | `main=c4df04f647bdc727926348bd9a9918c8`, `subsdk0=721b196b95fde7248f270bdbcad7ac53`, `sdk=0444aea83c4abc8f12a7ac7ba5c0dd3a` |
| Dragon's Dogma: Dark Arisen | `010032C00AC58000` | `main(1).npdm` matches | `main=2cdb9b9d70010e887bc8eab8ce61b025`, `subsdk0=b2bfdeddd143de2d821031fe668d097b`, `sdk=e29be8ad6778527aa248310d0c71a8a5` |
| L.A. Noire | `0100830004FB6000` | `main(2).npdm` and `main(3).npdm` match | `main=ea92897a5be7ae42838b00eeb7a63415`, `sdk=69eb4c1f08de11d8f4e9bbfb596b8472` |
| LEGO Horizon Adventures | `010073C01AF34000` | No matching NPDM found in the uploaded module set | Expected `main=c6f56735e3837278923ce2bde4ce275a`, `subsdk0=ff0149d0b5e882b87c2f06a981302b13`, `sdk=3053b22935e32ddf15ef81997603e5c2`; no matching uploaded NSO headers found |

Repeated copies of the same module Build ID are treated as duplicates, not separate
game versions. Unmatched files are not assigned to a game by filename or size.

## Readiness blockers

- Persona 5 Strikers, Dragon's Dogma, and L.A. Noire have matching uploaded NPDM/NSO
  module identities, but their current profile RomFS marker is still
  `UNVERIFIED_ROMFS_MARKER`. The Library does not contain a complete matching game
  dump from which to verify RomFS paths, engine metadata, or shader data.
- LEGO Horizon Adventures has a provisional profile and a supplied marker
  `Glow/Content/Paks/Glow-Switch.pak`, but the matching NSO modules and NPDM are
  not among the uploaded files. Its shader tables remain provisional.
- None of these four profiles should be described as confirmed playable until the
  missing inputs are verified and the game is tested on-device.

## Inputs needed to finish

- Persona 5 Strikers, Dragon's Dogma, and L.A. Noire: the matching base-game dump
  containing ExeFS and RomFS (NSP/XCI/NUP or equivalent extracted dump), including
  the update version used for the uploaded modules.
- LEGO Horizon Adventures: matching `main`, `main.npdm`, `sdk`, and `subsdk0`
  from the same version, plus the matching base-game dump with RomFS.
