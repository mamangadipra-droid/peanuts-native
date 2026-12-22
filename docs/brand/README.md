# NATIVE visual identity

## Reference direction

The supplied reference image is the source of truth for this identity: a pale ice-blue rounded-square circuit-board badge, a bold interlocking angular **N** in electric cyan and deep navy, a small dark navy Play triangle, and a large navy **NATIVE** wordmark. Preserve this distinctive layered silhouette; do not simplify it into a plain single-stroke N.

## Product principles

The NATIVE identity should represent the project's product priorities:

1. **Game compatibility:** expand supported-game coverage while keeping profiles and compatibility claims accurate.
2. **Stability and root-cause fixes:** prioritize reliable builds and gameplay; investigate crashes, graphics, memory, input, and other defects to their underlying causes, with regression tests where applicable.
3. **Play comfort:** make supported games comfortable to play through responsive controls, stable performance, sensible display settings, and protected saves.

These principles describe the direction the product is working toward; the visual identity must not imply that every game is already fully supported or that every quality target has been achieved.

## Palette

- Electric cyan: `#00BFE8`
- Bright blue: `#0879D8`
- Deep navy: `#06234A`
- Ice blue: `#EAF8FD`
- White: `#FFFFFF`

Android resource palette mapping retains existing resource identifiers to avoid breaking UI call sites: light surfaces use ice-blue/white, while night surfaces use deep navy with cyan highlights.

## Assets

- `native-mark.svg`: square emblem with pale circuit-board background, layered angular N and Play triangle.
- `native-wordmark.svg`: horizontal emblem + NATIVE wordmark lockup.
- `native-intro.svg`: self-contained smooth reveal with a soft 2-second reveal, a slow eased cyan-white light sweep, barely perceptible breathing, and subtle circuit-trace motion.
- Android launcher foreground and monochrome resources now use the NATIVE Geometric N / Play mark.
- `native_splash_animated.xml`, `native_splash_vector.xml`, and `native_emblem_reveal.xml`: native Android animated-vector resource set for a short emblem reveal. The launcher activity uses `Theme.Banana`, whose Android 12+ splash attributes point to the animated-vector emblem and its 720 ms reveal. The theme/resource wiring is present; on-device playback and release APK behavior still require validation.

## Alternate N/V monogram candidate

The following user-requested iteration is included separately for review and does not replace the reference-based N/Play assets above:

- `native-nv-logo.svg`: static pale circuit badge, gray left stem, blue V-shaped monogram, and white uppercase NATIVE wordmark.
- `native-nv-logo-animated.svg`: the same mark with a roughly 2-second reveal and a 2.5-second circuit-light cycle.

This candidate intentionally uses the V shape in place of a separate Play triangle. Review the alternate mark before deciding whether it should replace the reference-based identity.

## Motion direction

Keep the emblem fully assembled and recognizable throughout. Use a soft 2-second opacity reveal, then a slow eased light sweep across the N, near-imperceptible scale breathing, and subtle circuit-trace motion. Keep the emblem assembled throughout. Avoid abrupt part-by-part slides, noticeable bouncing, sharp flashes, and excessive glow. The SVG intro settles in about 2 seconds and includes a prefers-reduced-motion rule. Android uses a short animated-vector splash reveal; shared background motion continues to respect system animator settings and the app reduced-motion preference.

## Usage

Use the square mark for launcher/icon contexts and the horizontal lockup where a wordmark is appropriate. Keep the N and Play mark recognizable at small sizes. Do not substitute a different monogram, add unrelated symbols, or change the reference palette.

These are vector brand assets. The NATIVE Geometric N / Play mark is wired into Android launcher foreground and monochrome resources, the app splash vector, and the NATIVE APK resource overlay. The overlay must remain in sync with the main resource set; device-level rendering and release APK validation are tracked separately.
