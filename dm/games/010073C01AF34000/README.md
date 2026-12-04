# LEGO Horizon Adventures

Switch update v262144, Unreal Engine 5. The shader splitter reads the base `Glow-Switch.utoc` and update patch `Glow-Switch_0_P.utoc`, resolves shared shader-group chunks across both containers, and decodes the two IoStore shader libraries through the game's Oodle decoder. The profile points its RomFS marker at the update container.

The current splitter already contains the cross-container patch lookup needed by this title; the profile now selects the update container explicitly.

**Status:** IoStore extraction path and profile are configured. A complete on-device build is still required to verify the game's Oodle streams and final Vulkan library.
