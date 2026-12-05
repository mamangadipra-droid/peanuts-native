# Dragon's Dogma: Dark Arisen — profile research notes

Status: research only; not yet a supported or launch-tested Peanuts Native profile.

## Identity from supplied ExeFS

- ACI0 program ID: `010032C00AC58000`
- User-reported game version: `1.0.1` (not independently confirmed from application metadata)
- ExeFS files supplied: `main`, `main.npdm`, `rtld`, `sdk`, `subsdk0`
- `main` format: NSO0
- Main NSO build ID: `2cdb9b9d70010e887bc8eab8ce61b025` (remaining bytes in the 32-byte field are zero)

## Still required before a real profile can be authored

- Confirm base-game version and intended update version from installed content metadata.
- RomFS inventory, to identify the correct marker, archive formats, shader data and required package assets.
- Runtime/build testing on device to determine memory settings, module list, shader behavior and launch stability.
- Generate and validate the profile package using the repository's normal profile tooling.

ExeFS alone identifies the executable build and modules; it does not establish RomFS paths, shader coverage, memory requirements, or successful runtime compatibility. Do not add this title to `peanuts/release-titles.txt` or the public supported-games catalog until a complete profile is available and tested.
