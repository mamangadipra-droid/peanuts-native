# LEGO Horizon Adventures

Switch update v262144, Unreal Engine 5. The shader splitter reads the base `Glow-Switch.utoc` and update patch `Glow-Switch_0_P.utoc`, resolves shared shader-group chunks across both containers, and decodes the two IoStore shader libraries with the game's Oodle decoder. The profile points its RomFS marker at the update container.

IoStore discovery now reports unreadable `.utoc` files and, when containers exist but no known shader-library chunk type is found, reports each TOC version and chunk-type histogram instead of silently treating the container set as shader-free.

**Status:** IoStore diagnostic changes are committed. The previous build found zero shader inputs; the actual TOC type layout and Oodle decoding still need validation against this game's containers before a usable shader map can be claimed.
