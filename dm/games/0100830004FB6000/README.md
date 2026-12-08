# L.A. Noire — profile research notes

## Experimental shader table source (2026-12-08)

The full native shader table supplied for experimental testing is stored as:
- `shader_map.tsv.gz` — compressed copy of the original 483,260-byte TSV.
- Decompressed SHA-256: `d2e73f95adb26dfe7e9457ddb39c4b22937d94fb44e32ae07bccf049954ce299`.
- Decompressed line count: 4,489 including the 3-line header; 4,486 shader entries.
- Stages: 920 vertex and 3,566 pixel.
- The original table and four package BINs were byte-level checked: every package/index key matches its native package record. This is internal consistency, not proof of exact RomFS build provenance.

The compressed table is retained as an intake artifact to avoid a truncated text-blob commit. It is **not yet wired into the Android application build or runtime loader**. The existing `shader_map.tsv` placeholder remains insufficient for Prepare. The next implementation must expand the compressed table into the canonical profile path before profile validation and packaging, and include the four corresponding package BINs if that path requires them.

## Identity and runtime limitations

This profile remains experimental and not release-ready. Keep title `0100830004FB6000` excluded from `peanuts/release-titles.txt` and public supported-game claims. The six supplied v0 ExeFS Build IDs are recorded in `game.tsv`, but the exact RomFS provenance of the native shader inputs is not independently proven. Device Prepare, game launch, menu, gameplay, and real runtime GLSLC capture have not yet been demonstrated by this integration.

The two padding-pair rows and comment-only facts file are retained exactly as supplied; no shader facts or pipeline pairings are inferred.


## Android inventory finding — 2026-12-08

A review of the PR branch confirms the full supplied shader map is present (4,486 rows: 920 vertex and 3,566 pixel; 483,260 bytes; SHA-256 recorded above) and the experimental APK workflow validates that file before building. However, the four referenced package BINs (`vs_final.bin`, `ps_final.bin`, `vs_main.bin`, `ps_main.bin`) are not present in the PR branch tree. The table's source paths also reference the user's RomFS and main executable; a map alone is not a self-contained, decodable package. The APK's tools ZIP currently includes the profile files, not user dump binaries.

Do not change the profile to treat this table as a built-in shader cache or claim it fixes BIG.NX Prepare. First recover/package the four validated package BINs as tracked profile assets (with their supplied hashes and matching map), then add a regression check that every map row resolves to the correct package record. This is separate from implementing the unknown BIG.NX/chunkpack member codec.

The current dedicated experimental APK workflow checks only TSV row count and SHA before compiling. Passing this workflow does not prove that profile package BINs exist, Prepare succeeds, runtime shader library is complete, or the game reaches gameplay.
