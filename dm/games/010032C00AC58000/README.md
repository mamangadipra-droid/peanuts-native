# Dragon's Dogma: Dark Arisen

Switch update 1.0.1, Capcom MT Framework 2.0, NVN. The supplied module Build IDs are registered in `game.tsv`.

The RomFS marker is intentionally omitted until a stable path is confirmed; the shader splitter scans the RomFS and recognizes MT Framework ARC v7 archives, then SPK shader packages inside them. This removes the old placeholder marker that could reject a valid dump.

**Status:** profile and archive-recognition path are prepared; shader extraction and on-device Vulkan compilation still require a successful build against the installed game data.
