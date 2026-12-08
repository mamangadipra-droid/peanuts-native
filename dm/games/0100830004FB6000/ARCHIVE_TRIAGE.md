# L.A. Noire archive triage notes (read-only)

The current standard shader splitter only reports large BIG.NX files as raw mmap signature scans. The supplied Termux split found six GLSLC outputs in ExeFS main, not the final archive package sources.

## Next safe diagnostic pass

Run the repository's read-only RomFS inventory against the existing extracted tree and retain stdout:
```sh
cd ~/peanuts-native
ROMFS="$HOME/storage/downloads/L.A. Noire [0100830004FB6000]/romfs/final/nx"
python scripts/la_noire_romfs_inventory.py "$ROMFS" --top 60 | tee "$HOME/la-noire-romfs-inventory.txt"
```

Then locate exact archive and sidecar paths without changing files:
```sh
find "$ROMFS" -type f \( \
  -iname 'out.wad.nx' -o \
  -iname 'out.wad.nx.offsets.txt' -o \
  -iname 'out.wad.nx.marker' -o \
  -iname '*.wad.nx' -o \
  -iname '*.wad.nx.offsets.txt' \
\) -print
```

For each exact archive path returned, inspect only metadata and its sidecar (read-only):
```sh
python scripts/la_noire_archive_metadata.py "$ROMFS" --archive out.wad.nx
```

Finally inspect the specific file that the checked-in map names as a source. First resolve its exact path:
```sh
find "$ROMFS" -type f -path '*out.wad.nx*' -o -type f -name 'programs.vfp.nx'
```

Do not assume .wad.nx is itself a conventional archive or reuse the BIG.NX trailer formula. No decoder has been established yet for the nested BIG.NX chunkpack/PVScell payloads. The inventory and byte-context tools are observation-only. No extracted BIN should be treated as validated until its record layout, map indices, and control keys match.

## Known constraints
- Profile shader_map.tsv has 4,486 entries, SHA-256 d2e73f95adb26dfe7e9457ddb39c4b22937d94fb44e32ae07bccf049954ce299.
- The Termux generator has so far found 5 pixel and 1 vertex shaders in main only.
- It warned no runtime GLSLC capture exists at final/glslc_capture.
- The large BIG.NX archive members are not decoded by current scan path.
- Preserve the original ROMFS, EXEFS, and shader recovery resume/checkpoint data.
