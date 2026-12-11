# ProjectXV branding concept

This directory contains an independent visual identity concept for the community build.

## Asset

- `projectxv-logo-animated.svg` — animated SVG concept with an XV monogram, cyan/violet light sweep, and the **ProjectXV** wordmark.

## Motion direction

1. The XV mark fades into view.
2. A cyan-to-violet light sweep crosses the monogram.
3. The **ProjectXV** wordmark and community-build descriptor fade in.

## Future rebrand plan

The long-term goal is to make **ProjectXV** the consistent product identity of the community build:

- Replace user-facing Peanuts/kacang product branding in the app UI, launcher icon, splash screen, and About presentation with the approved ProjectXV identity.
- Use the exact spelling **ProjectXV** (capital P, X, and V) consistently.
- Produce static Android adaptive launcher icons from the XV monogram; use the animated mark only on surfaces that support animation.
- Audit every branding reference before changing it, separating user-facing product branding from upstream/legal notices.

## Compatibility and attribution guardrails

- Do not change the Android application ID/package name or signing key as part of the rebrand; preserve upgrade compatibility.
- Preserve required upstream attribution, copyright notices, license files, and legal acknowledgements. Remove only product-facing branding where legally and technically appropriate.
- Do not disturb proven game profiles, Persona 5 Strikers support, or experimental L.A. Noire work.
- Keep this branding work isolated from PR #27 until PR #27 validation is complete.
- This is a future plan; no existing Peanuts/kacang assets have been deleted or replaced by this document.

## Integration notes

- Treat the current SVG as a branding/splash-screen concept, not an Android launcher icon. Android launcher icons should remain static adaptive-icon assets.
- This branch is intentionally separate from PR #27 and does not alter its CI or source code.
