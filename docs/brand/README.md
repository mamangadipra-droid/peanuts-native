# NATIVE visual identity

## Reference direction

The supplied reference image is the source of truth for this identity: a pale ice-blue rounded-square circuit-board badge, a bold interlocking angular **N** in electric cyan and deep navy, a small dark navy Play triangle, and a large navy **Native** wordmark. Preserve this distinctive layered silhouette; do not simplify it into a plain single-stroke N.

## Palette

- Electric cyan: `#00BFE8`
- Bright blue: `#0879D8`
- Deep navy: `#06234A`
- Ice blue: `#DDF4FC`
- White: `#FFFFFF`

## Assets

- `native-mark.svg`: square emblem with pale circuit-board background, layered angular N and Play triangle.
- `native-wordmark.svg`: horizontal emblem + Native wordmark lockup.
- `native-intro.svg`: self-contained animated reveal following the same silhouette and palette.

## Motion direction

The circuit traces softly illuminate first, the cyan and navy N facets slide into their interlocking positions, the Play triangle pops into view, and the Native wordmark fades upward into place. Keep the loop calm and short. Honor reduced-motion preferences in app integration and use the static mark when motion is disabled.

## Usage

Use the square mark for launcher/icon contexts and the horizontal lockup where a wordmark is appropriate. Keep the N and Play mark recognizable at small sizes. Do not substitute a different monogram, add unrelated symbols, or change the reference palette.

These are vector brand assets. This PR does not yet wire them into Android launcher icons, splash screens, or APK resources; that integration should be a separately validated change.
