# L.A. Noire

RAGE on NVN. The shader splitter recognizes the game's `out.wad.nx` WAD v1 container, reads its `.vfp.nx` members, and extracts the separate GLSLC header, control and code arrays.

WAD member names are read from the end of the physical data region (rather than assuming the final directory record is also the last data member). VFP suffix matching is case-insensitive, and overlap checks no longer assume directory entries are physically ordered.

The profile retains the supplied base-game main/SDK IDs and adds the independently identified 1.2 module set (including GLSLC, NVN and `nn::sf` imports). The known update RomFS marker is `final/nx/populated.bd.big.nx`.

**Status:** WAD/VFP reader has a robustness fix for member ordering and name-table placement. The base build's exact module set, extracted shader map, and both versions' on-device shader compilation still need validation.
