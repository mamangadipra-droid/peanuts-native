# Dragon's Dogma: Dark Arisen

Switch update 1.0.1, Capcom MT Framework 2.0, NVN. The supplied module Build IDs are registered in `game.tsv`.

The RomFS marker is intentionally omitted until a stable path is confirmed; the shader splitter scans the RomFS and recognizes MT Framework ARC v7 archives, then SPK shader packages inside them. The ARC member reader accepts stored members, zlib-wrapped DEFLATE, raw DEFLATE, LZ4 frame/block, and the game's Oodle decoder only when the decoded size exactly matches the ARC table.

**Status:** additional ARC compression readers are implemented with output-length checks. ARC layout validation caches successfully decoded wide-table members so Oodle/LZ4 streams are not decoded twice. The failing on-device archive set still needs a rerun; if a member uses another codec, the diagnostic now includes its path and leading bytes. Shader extraction and Vulkan compilation are not yet confirmed.
