# Peanuts Native — 22-feature and priority-game integration

This file tracks the requested integration on `feature/22-features-lego`.
A roadmap entry is not an implementation claim. Mark an item complete only after its code is integrated and relevant tests pass.

## Feature scope

1. Performance mode — use supported emulator settings; show a 45°C warning only when a real temperature reading is available.
2. Balance mode — default profile, using supported settings.
3. Compatibility mode — conservative supported settings for stability.
4. Per-game graphics profiles.
5. Automatic chipset and hardware detection.
6. GPU driver recommendations, including Turnip only on compatible Adreno devices.
7. Adreno and Mali shader support, according to backend capability.
8. Smart shader cache.
9. Automatic game library.
10. Game, DLC, and update installation.
11. Compatibility database.
12. Universal 60 FPS unlock — compatibility-dependent; never force unsupported patches.
13. 60 FPS cutscene support — compatibility-dependent.
14. Xbox controller support.
15. Android on-screen keyboard / IME, including correct OK, Done, and Enter handling.
16. Swipe control.
17. Per-game Mod Manager: install, enable, disable, remove, and validate supported mods.
18. PC MOD/Cheat import only when compatible or safely convertible to the Switch format.
19. Save backup manager.
20. Real-time performance overlay.
21. Custom controller mapping.
22. Custom touchscreen layout.

Additional previously requested scope: Screenshot and Gameplay Recorder. Preserve it alongside the 22 items above.

## Priority game requests

| Game | Title ID | Integration status |
|---|---|---|
| Persona 5 Strikers | `0100801011C3E000` | Profile/build metadata required; not yet verified |
| Dragon's Dogma: Dark Arisen | `010032C00AC58000` | User dump pending; profile/build metadata required |
| L.A. Noire | `0100830004FB6000` | Profile/build metadata required; not yet verified |
| LEGO Horizon Adventures | `010073C01AF34000` | Profile/build metadata required; not yet verified |

## Integration rules

- Do not add a title to the playable catalog until `dm/games/<title ID>/game.tsv` and its Android-compatible build/package metadata are valid.
- Do not fabricate build numbers, package identifiers, compatibility claims, FPS patches, or graphics options.
- Audit existing implementations before adding duplicate controls. Reuse existing settings, overlay, shader, touch, mod, save, and IME foundations where they already meet the requirement.
- Keep Balance as the default mode. Online multiplayer remains deferred; Ninja Gaiden 3: Razor's Edge remains postponed.
- A green APK build proves compilation only; it does not prove every requested feature or game works at runtime.

## Code audit on `fix/peanutsnv-integration` (2026-12-05)

This is a source-tree audit, not a runtime certification. “Present” means a relevant implementation exists; it does not mean the feature was tested on a phone or works for every game.

| # | Feature | Source evidence | Audit |
|---:|---|---|---|
| 1 | Performance mode | `GraphicsMode.java`, `DevicePerformance.java` | Present; Android sustained-performance request is best-effort, no CPU/GPU overclock |
| 2 | Balance mode | `GraphicsMode.java`, `DevicePerformance.java` | Present; default remains Balance |
| 3 | Compatibility mode | `GraphicsMode.java` | Present; conservative global defaults |
| 4 | Per-game graphics profiles | `GameSettings.java`, `Prefs.java`, `Profile.java` | Present; verify each profile at runtime |
| 5 | Hardware detection | `ReadinessActivity.java`, `GpuGl.java`, `Readiness.java` | Present; reports Android/device/GPU facts where available |
| 6 | GPU driver recommendations | `GpuDriver.java`, `Recommend.java`, `KnownDrivers.java` | Present; Turnip choice must remain Adreno-compatible |
| 7 | Adreno/Mali shader support | shader build/runtime modules and `ShaderLibs.java` | Partial; backend and driver capability dependent |
| 8 | Smart shader cache | shader preparation/upgrade pipeline | Partial; cache correctness and invalidation need validation |
| 9 | Automatic game library | `GameList.java`, `StorageScan.java` | Present; storage permission/provider behavior needs device test |
| 10 | Game/DLC/update installation | `GameCopy.java`, `Nsp.java`, `Nup.java` | Present; package compatibility needs test |
| 11 | Compatibility database | profile/readiness metadata | Partial; no complete verified user-facing database confirmed by this audit |
| 12 | Universal 60 FPS unlock | `FrameRateCaps.java`, profile FPS metadata | Partial; per-game support only, not universal force-unlock |
| 13 | 60 FPS cutscenes | per-game FPS/profile metadata | Partial; requires title-specific verified patches |
| 14 | Xbox controller | controller input/mapping stack | Partial; confirm Xbox layout and button mapping on hardware |
| 15 | Android keyboard / IME | `TextInput.java` and text-entry flows | Present in code; IME action handling needs device test |
| 16 | Swipe control | `TouchControls.java`, touch input stack | Partial; swipe gesture behavior needs explicit validation |
| 17 | Per-game Mod Manager | `ModsPanel.java`, `ModCheats.java` | Present; supported mod formats only |
| 18 | PC MOD/Cheat import | `ModCheats.java` and mod import pipeline | Partial; only compatible/convertible formats can work |
| 19 | Save backup manager | `SaveStore.java`, `SaveUi.java`, `SaveZip.java` | Present; backup/restore safety needs device test |
| 20 | Real-time performance overlay | `Overlay.java` and overlay HUD modules | Present; readings depend on Android/vendor access |
| 21 | Custom controller mapping | `PadMap.java`, `PadMapUi.java` | Present; verify physical controller mappings |
| 22 | Custom touchscreen layout | `TouchControls.java`, touch layout modules | Partial; confirm edit/save/restore behavior |
| + | Screenshot and gameplay recorder | No user-facing recorder implementation found in this source-tree scan | Not found; separate implementation required |

Do not mark “Present” as complete until the relevant automated tests and on-device checks pass. The next implementation work should target the partial/not-found items without duplicating existing controls.

## Completion checklist

- [ ] Audit all 22 features against existing code and tests.
- [ ] Implement missing feature behavior in small, reviewable commits.
- [ ] Validate the three graphics modes against actual supported emulator settings.
- [ ] Verify game profiles and Android-compatible builds for all four priority titles.
- [ ] Run repository tests and Android APK build.
- [ ] Smoke-test the resulting APK and report any runtime limitations.
