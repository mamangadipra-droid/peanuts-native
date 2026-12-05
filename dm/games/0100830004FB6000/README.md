# L.A. Noire — profile research notes

Status: research only; not yet a supported or launch-tested Peanuts Native profile.

## Identity from supplied ExeFS

- ACI0 program ID: `0100830004FB6000`
- ExeFS files supplied: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`, `subsdk1`, `subsdk2`
- `main` format: NSO0
- Main NSO build ID: `ea92897a5be7ae42838b00eeb7a63415` (remaining bytes in the 32-byte field are zero)

## Still required before a real profile can be authored

- Confirm base-game version and any intended update version from the user's own installed content metadata (for example Control NCA / application metadata).
- RomFS inventory, to identify the correct marker, archive formats, shader data and required package assets.
- Runtime/build testing on device to determine memory settings, module list, shader behavior and launch stability.
- Generate and validate the profile package using the repository's normal profile tooling.

ExeFS alone identifies the executable build and modules; it does not establish RomFS paths, shader coverage, memory requirements, or successful runtime compatibility. Do not add this title to `peanuts/release-titles.txt` or the public supported-games catalog until a complete profile is available and tested.
