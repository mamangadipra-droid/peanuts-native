# L.A. Noire — source backup manifest

Created: 2026-12-10

## Backup scope
This is a source/research backup only. It deliberately excludes APKs and other generated install packages.

- Repository: mamangadipra-droid/peanuts-native
- Branch: `research/la-noire-android-hook-validation`
- Immutable source commit: `9a2757f4f3b440e4971af3b5e4d336c610f67165`
- Git tree SHA: `9a2757f4f3b440e4971af3b5e4d336c610f67165`
- Full repository tree entries at snapshot: 6822
- L.A. Noire scripts: 49
- L.A. Noire tests: 45
- L.A. Noire profile files: 12
- L.A. Noire workflow files: 2
- Android runtime shader source files: 1
- Count of matching source/research files: 109

## Restoration
The complete source state is retained by Git itself at the immutable commit above. Restore it with:

```bash
git clone https://github.com/mamangadipra-droid/peanuts-native.git
cd peanuts-native
git fetch origin research/la-noire-android-hook-validation
git checkout --detach 9a2757f4f3b440e4971af3b5e4d336c610f67165
```

For continued development, use the branch `research/la-noire-android-hook-validation` rather than the detached checkout.

## Preservation rules
- Keep PR #20 open and draft until the L.A. Noire evidence gates pass.
- Do not merge this research into `main`.
- Do not touch Persona 5 Strikers or the known-good main APK.
- Keep the title out of the release catalogue until Prepare, launch, menu, and gameplay are demonstrated.
- Treat the BIG.NX decoder, provenance checks, runtime GLSLC capture, and on-device gameplay validation as unresolved unless new evidence is committed.

## External source inputs not present in Git
The user's original BIG.NX archive, sidecar, six uploaded pieces, ROMFS/ExeFS dumps, and local Termux survey/checkpoint files remain external device data. This repository manifest records the known checksums and findings, but does not contain those multi-gigabyte source dumps.
