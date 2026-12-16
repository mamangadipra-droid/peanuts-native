# Custom UI Boundary and Adapter Contract

Date: 2026-12-17
Upstream audited: `igawa6/peanuts-native` at `b208b0cc8ca47ddb38acfe956aa6e7a6a07847d2`

## Purpose

This document extends `CUSTOM_UI_ARCHITECTURE_AUDIT.md` with the concrete runtime
contracts found in the upstream Android launcher. It is an audit/design record only:
no Java, Kotlin, native, manifest, resource, or build files are changed.

## Verified runtime ownership

### 1. MainActivity owns application navigation and lifecycle

`dev.nxnative.android.MainActivity` is not just a view host. It owns:

- Activity creation, saved state, rotation/window-size recreation and resume.
- Home, Settings, Advanced and per-game settings navigation.
- Android picker intents/results and game import hand-off.
- Game list refresh and actions, including launch/manage.
- Page rebuilds and restoration of scroll/focus.

It creates the root frame/background and rebuilds the active page. A replacement
screen must not bypass these responsibilities or take ownership of Activity lifecycle
without a deliberate migration.

### 2. Library is a stateful application feature, not a simple view

`dev.peanuts.ui.Library` contains the library's scan/list/build-facing state,
filtering, cards, progress, queue updates, restoration and lifecycle observers.
`MainActivity.refresh()` passes game data and callbacks to `Library.fill(...)`.
The callback contract includes the game-card factory, manage action and refresh
callback. Do not replace Library with a decorative grid or duplicate its scan/build
state in a new UI.

### 3. GamePage currently uses a bridge, but the bridge is not a clean DTO boundary

`dev.nxnative.android.GamePagePort` is the concrete bridge into
`dev.peanuts.ui.GamePage`. It constructs mutable `GamePage.Facts`, transfers
callbacks and game metadata, harvests upstream tab rows, then calls
`GamePage.lay(...)`.

Important details:

- `Facts` contains title/game/pack paths, state flags, callbacks and upstream
  `LinearLayout` instances for performance, saves and storage.
- The bridge temporarily sets a static `harvesting` flag while it builds upstream
  tabs so the UI hooks stand aside.
- `GamePage` retains area/focus state and interprets Back, L1/R1, Play and
  second-screen/controller behavior.
- The harvested rows retain their own listeners, dialogs and values.

This is a useful migration seam, but it couples presentation to Android Views and
upstream tab construction. It is not yet a platform-neutral or version-stable API.

### 4. SettingsPage transforms existing upstream views

`MainActivity.buildSettings()` constructs the settings rows and
`SettingsPage.lay(...)` reorganizes those actual View instances into sections.
The rows retain their original listeners and the fields that update their values.
This preserves behavior, but means a custom Settings renderer cannot simply discard
or recreate rows without preserving their actions, update paths, picker results,
and focus semantics.

### 5. UI toolkit duplication creates upstream drift risk

Upstream's `PUi` is documented as a verbatim copy of package-private `Ui`, with
shared resource IDs and an explicit diff-based drift check. Some upstream UI
components also depend on `ThemeParts`, `Feel`, `PadFocus`, `Motion`, and
`BottomScreen`.

If we replace this toolkit wholesale, we inherit responsibility for every call
site and for parity with upstream changes. The first custom layer should therefore
wrap stable semantic operations rather than clone all of `Ui` or `PUi`.

## Proposed target boundary (design proposal; not implemented)

Keep upstream feature behavior behind narrow app-owned interfaces. A first pass can
be expressed as the following responsibilities:

- `LibraryFeature`: read-only library snapshots + commands (refresh, add/import,
  open/manage, prepare/build, cancel/queue); no View types in the contract.
- `GameFeature`: game identity/metadata/status + commands (play, prepare, open
  area, back); stable Title ID is the identity, not a display name or list index.
- `SettingsFeature`: section/row descriptors + typed values and commands; preserve
  validation, persistence, picker and asynchronous update semantics.
- `NavigationHost`: delegates Activity lifecycle, intents/results, Back, deep links,
  configuration changes and state restoration to the existing launcher until a
  tested migration is justified.
- `DesignSystem`: tokens, typography, spacing, colors, surfaces, icons and
  reusable components; no game scanning, build state, profile interpretation or
  storage mutation.

The first adapter implementation should be additive and read-only: translate current
upstream state into immutable presentation models while sending user actions back
through existing upstream callbacks. Do not move ownership of build queues, file
access, game records, or preferences into the UI.

## Migration order and acceptance gates

1. Add a contract inventory and tests around existing Home actions before replacing
   any Home components.
2. Build an adapter for Home/library snapshots and actions; compare its output to
   the current Library state for the same fixtures.
3. Render a custom Home shell while retaining existing scanner, queue, launch,
   import and manage implementations.
4. Migrate game details only after proving GamePagePort actions, harvested settings,
   saves/storage, build preparation, Back, shoulder navigation, focus restoration,
   and second-screen behavior remain intact.
5. Migrate Settings only after row action/value update behavior, pickers, Advanced,
   accessibility, controller focus and rotation/window-size behavior are covered.
6. Run Android unit/instrumentation tests, lint, native tests, and APK build/install
   checks for each migration slice. Keep upstream baseline and custom branch builds
   distinguishable.

## Explicit non-goals for this phase

- No merge or cherry-pick of upstream's 459-commit range.
- No rewrite of MainActivity or Library.
- No direct edits to GameSettings, build services, scanner, profile engine or native
  code for visual-only reasons.
- No removal of accessibility, D-pad/controller, second-screen, save, import or
  file-picker behavior.
- No claim of runtime validation: this is source-level architecture analysis only.

## Conclusion

The safest first customization target is the visual shell and reusable design
components around Home, not the library's state machine. The existing
`GamePagePort` is a promising bridge for a later game-screen migration, but its
View-bearing mutable facts need an app-owned immutable adapter before it becomes
our long-term boundary. Settings should be migrated last because it currently
reuses live upstream View instances and update behavior.
