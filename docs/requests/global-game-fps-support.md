# Global FPS support request

## Goal
Improve FPS unlocking and frame pacing across **all supported games**, not just one title.

## Scope
- Provide a consistent global FPS configuration (for example 30/60 FPS, and higher targets only where device, game, and display support them).
- Detect whether each game supports a safe frame-step or engine-owned frame limit before applying a target.
- Support per-game reviewed profiles and build-specific patches where required.
- Keep host-side present limiting separate from game-speed/frame-step control; do not force a limiter on games where it would slow gameplay or break timing.
- Validate gameplay, in-engine cutscenes, menus, and transitions separately.
- Handle prerendered video cutscenes separately: preserve source cadence; do not claim 60 unique FPS from 30 FPS source video.
- Add fallback behavior and clear diagnostics when a game/build cannot safely use a requested target.
- Add regression tests for game speed, physics, animation, audio/video sync, thermal behavior, and stability.

## Current motivating test case
Persona 5 Strikers (title ID `0100801011C3E000`) demonstrates the current gap:
- `DM_FPS_TARGET=60` is passed and the UI reports a 60 FPS cap.
- Runtime diagnostics say the host cannot apply the target because the executable has neither a supported frame-step patch nor an engine frame limit written by the host.
- The observed runtime is about 29.9 FPS with one game frame per two 60 Hz refreshes.
This is an example used to validate the global solution, not the only game in scope.

## Acceptance criteria
1. The global option works automatically only for games with a validated compatible mechanism.
2. Unsupported or unknown builds are reported clearly and remain on safe native pacing.
3. A database/profile mechanism can add and update support for individual games without hardcoding one game's behavior globally.
4. Gameplay and engine-rendered cutscenes are tested separately from prerendered movie playback.
5. No game is marked as 60 FPS supported until a compatible build has passed validation.

## Important
This request describes desired behavior; it does not assert that every game can safely run at 60 FPS. Some games require build-specific patches, and some are inherently limited by their engine or source media.
