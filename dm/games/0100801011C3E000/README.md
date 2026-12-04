# Persona 5 Strikers

Switch base version 1.0.0, Koei Tecmo KTGL on NVN, SDK 8.3.2. The profile uses the verified RomFS marker `data/motor_rsc/FieldEditor4.rdb.bin_0`, the registered module Build IDs, and the `/data/=data` shader group mapping.

KTGL shader sources are discovered during the full split from the game's RDB/G2S data; the placeholder shader tables are not prebuilt shader data and are populated by the on-device split.

The NSO rewriter now also recognizes the ARM64 jump-table pattern where a signed table offset is loaded using one base register and that base is copied with a 64-bit `mov` before forming the branch target. The match is restricted to a straight-line path with no intervening conditional or unconditional branches, calls, or writes to either base.

**Status:** jump-table recognition patch committed; the reported `main+0x496f20` failure still needs a rewrite against the original game module. Shader extraction and Vulkan compilation also need a successful on-device build.
