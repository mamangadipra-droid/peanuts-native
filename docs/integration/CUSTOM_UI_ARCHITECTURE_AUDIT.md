# Custom UI Architecture Audit

Date: 2026-12-17

## Scope and safety

This is a documentation-only audit on `integration/community-main-custom-ui`.
It does not modify PR #27, `main`, PR #20, native engine code, game profiles,
build outputs, signing material, or private game data.

## Verified upstream checkpoint

- Repository: `igawa6/peanuts-native`
- Branch: `main`
- Commit: `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`
- Commit date: 2026-12-15 22:11:59 UTC
- Earlier release baseline: `v0.2.0-1`
- Baseline commit: `24f42e1b109dde7fd6c86c4fa5b66fec12379739`
- Compare result: upstream main is 459 commits ahead of that release tag, 0 behind.

The compare endpoint returned a capped file listing (300 entries); it must not be
treated as a complete changed-file inventory. The returned sample already spans
Android app sources/tests, native `dm` code, game profiles, docs, and release
metadata. A complete local Git diff is required before code integration.

## Android presentation structure observed

Upstream Android presentation is primarily built programmatically in Java,
rather than being a simple collection of XML layouts.

Relevant entry points and presentation packages:

- `dev.nxnative.android.MainActivity`: launcher lifecycle, Home/Settings routing,
  game list lifecycle, intents, picker results, and page construction.
- `dev.nxnative.android.Ui`: shared low-level widgets and layout primitives.
- `dev.peanuts.ui`: presentation modules, including `Library`, `HomeViews`,
  `GamePage`, `SettingsPage`, `SettingsSections`, `Themes`,
  `ThemeParts`, `Backdrop`, and related components.
- `dev.peanuts.CatalogActivity`: companion catalog activity using the presentation
  helpers.
- Resources under `android/app/src/main/res`: colors, themes, drawables, and
  platform resources.

The upstream `dev.peanuts.ui/HOOKS.md` explicitly documents integration points
inside `MainActivity`, `GameSettings`, `PadFocus`, `InGamePanel`, and
Android manifests. It also documents a drift check between `Ui.java` and
`PUi.java`. Therefore the presentation layer is modular in places, but it is
not yet a clean plug-in boundary independent of the launcher and game/settings
flows.

## Design-system surface that can be customized

The existing presentation code has explicit design-system concepts:

- Theme selection and palette application: `Themes`, `ThemeStart`,
  `CustomTheme`.
- Component materials, corner radii, focus and press behavior: `ThemeParts`.
- Background rendering: `Backdrop`, `BackgroundFlow`.
- Shared component builders: `Ui` and `PUi`.
- Home presentation: `Library`, `HomeViews`, `HomeShelf`, `HomeDock`.
- Game and settings presentation: `GamePage`, `SettingsPage`,
  `SettingsSections`.

These are likely customization seams, but changing them requires preserving their
call contracts, accessibility behavior, controller focus, second-screen behavior,
and lifecycle assumptions.

## Contracts that must remain intact

Do not treat these as purely visual details:

1. `MainActivity` lifecycle, rotation/window recreation, saved page and scroll state.
2. Intent routing, Android document-picker requests/results, and build notifications.
3. Game discovery, stable Title IDs, profile checks, Play/Manage behavior.
4. Build queue, build progress, pack selection, kit/signature validation.
5. Game settings rows, advanced settings, save management, and controller/D-pad focus.
6. Companion installation and catalog behavior.
7. Accessibility labels/live regions, screen-reader state, and narrow/foldable/tablet layouts.
8. Theme initialization before view creation and consistency across activities.

## Recommended integration strategy

1. Keep upstream engine, native code, build pipeline, profiles, and compatibility
   fixes on a separately audited upstream-tracking line.
2. Establish an explicit app/presentation boundary before designing a new visual
   identity. Start by documenting the inputs/outputs of Home, Game, Settings,
   Build, and picker-result flows.
3. Introduce a project-owned design system behind stable component interfaces;
   do not fork engine behavior to obtain a visual difference.
4. Migrate one screen at a time (Home first), retaining existing actions and
   accessibility/controller behavior. Keep a compatibility adapter where the
   upstream launcher still owns behavior.
5. For every screen migration, add/retain tests for navigation, state restoration,
   pickers, build progress, controller focus, and accessibility; then run Android
   JVM tests, native tests, lint, and APK build/signature checks.
6. Rebase/merge upstream changes only after a complete local Git comparison and
   conflict review. Never replace the local tree wholesale.

## Current status

- The branch `integration/community-main-custom-ui` is a safety checkpoint
  based on PR #27 head `a203797e5da2e0611588de49f4009a1671c871a0`.
- This audit adds documentation only.
- No upstream code has been merged or cherry-picked.
- PR #27 remains Draft and unmerged.
