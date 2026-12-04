# L.A. Noire

RAGE on NVN. The shader splitter now recognizes the game's `out.wad.nx` WAD v1 container, reads its `.vfp.nx` members, and extracts the separate GLSLC header, control and code arrays.

The profile retains the supplied base-game main/SDK IDs and adds the independently identified 1.2 module set (including GLSLC, NVN and `nn::sf` imports). The known update RomFS marker is `final/nx/populated.bd.big.nx`.

**Status:** WAD/VFP extraction support and profile metadata are in place. The base build's exact module set and both versions' on-device shader compilation still need validation.
